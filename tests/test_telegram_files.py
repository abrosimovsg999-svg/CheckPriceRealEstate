import io
import json
import os

import pytest

from appraiser import bot as botmod, config, pipeline
from appraiser.telegram_api import FileTooBig, TelegramAPI, TelegramError
from tests.test_bot import FakeAPI, SyncPool, msg
from tests.test_render import card


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Opener:
    def __init__(self, file_path, body=b"data", file_size=None):
        self.urls, self.read_sizes = [], []
        self.file_path, self.body, self.file_size = file_path, body, file_size

    def __call__(self, req, timeout=None):
        self.urls.append(req.full_url)
        if req.full_url.endswith("/getFile"):
            res = {"file_path": self.file_path}
            if self.file_size is not None:
                res["file_size"] = self.file_size
            return Resp(json.dumps({"ok": True, "result": res}).encode())
        opener = self
        r = Resp(self.body)
        orig = r.read
        r.read = lambda n=-1: (opener.read_sizes.append(n), orig(n))[1]
        return r


def test_base_url_honoured_for_calls_and_download(tmp_path):
    op = Opener("documents/file_1.pdf")
    api = TelegramAPI("TOKEN", opener=op, base="http://127.0.0.1:8081/", local=False)
    api.download_file("f", tmp_path / "d.pdf", 1000)
    assert op.urls == ["http://127.0.0.1:8081/botTOKEN/getFile", "http://127.0.0.1:8081/file/botTOKEN/documents/file_1.pdf"]
    assert (tmp_path / "d.pdf").read_bytes() == b"data"


def test_config_default_base_is_cloud():
    assert config.TELEGRAM_API_BASE.startswith("http")
    assert TelegramAPI("T", opener=lambda *a, **k: None, local=False).base == config.TELEGRAM_API_BASE


def test_local_mode_path_outside_data_dir_refused(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("x")
    (data / "link").symlink_to(outside)
    for bad in (str(outside), str(data / ".." / "secret.txt"), str(data / "link"), str(data)):
        api = TelegramAPI("T", opener=Opener(bad), local=True, files_dir=str(data))
        with pytest.raises(TelegramError):
            api.download_file("f", tmp_path / "d.pdf", 1000)
        assert outside.exists() and not (tmp_path / "d.pdf").exists()
    api = TelegramAPI("T", opener=Opener(str(data / "x")), local=True, files_dir="")      # no dir configured
    with pytest.raises(TelegramError):
        api.download_file("f", tmp_path / "d.pdf", 1000)


def test_local_mode_copies_then_removes_source(tmp_path):
    data = tmp_path / "data" / "TOKEN" / "documents"
    data.mkdir(parents=True)
    src = data / "file_7.pdf"
    src.write_bytes(b"%PDF" * 1000)
    op = Opener(str(src))
    api = TelegramAPI("T", opener=op, base="http://127.0.0.1:8081", local=True, files_dir=str(tmp_path / "data"))
    api.download_file("f", tmp_path / "out.pdf", 10_000)
    assert (tmp_path / "out.pdf").read_bytes() == b"%PDF" * 1000 and not src.exists()
    assert op.urls == ["http://127.0.0.1:8081/botT/getFile"]                 # no HTTP download in local mode


def test_streaming_download_enforces_limit_in_chunks(tmp_path):
    op = Opener("documents/f.bin", body=b"a" * 5000)
    api = TelegramAPI("T", opener=op, local=False)
    with pytest.raises(FileTooBig):
        api.download_file("f", tmp_path / "d.bin", 3000)
    assert not (tmp_path / "d.bin").exists()
    assert op.read_sizes and all(n > 0 and n <= (1 << 20) for n in op.read_sizes)    # never read(): chunked
    with pytest.raises(FileTooBig):                                                  # declared size too
        TelegramAPI("T", opener=Opener("x", file_size=99), local=False).download_file("f", tmp_path / "e", 10)


def test_cloud_too_big_error_from_getfile():
    def opener(req, timeout=None):
        return Resp(json.dumps({"ok": False, "description": "Bad Request: file is too big"}).encode())
    with pytest.raises(FileTooBig):
        TelegramAPI("T", opener=opener, local=False).call("getFile", {})


def bot(tmp_path, api=None, **kw):
    api = api or FakeAPI()
    b = botmod.Bot(api, allowed_ids={1}, inbox=tmp_path / "inbox", **kw)
    b.pool = SyncPool()
    return b, api


def test_cloud_too_big_reply_and_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(config, "TELEGRAM_LOCAL_MODE", False)
    b, api = bot(tmp_path)
    api.download_file = lambda *a: (_ for _ in ()).throw(FileTooBig("x"))
    with caplog.at_level("WARNING"):
        b.handle_update(msg(1, document={"file_id": "f", "file_name": "big.zip"}))
    texts = [s[1] for s in api.sent]
    assert any("20 МБ" in t and "Title Deed" in t and "отдельным файлом" in t for t in texts)
    assert "local-bot-api" in caplog.text and 1 not in b.busy


def test_media_group_aggregated_into_one_job(tmp_path, monkeypatch):
    b, api = bot(tmp_path, group_wait=60)
    jobs = []
    monkeypatch.setattr(pipeline, "process_document",
                        lambda p, c, **kw: jobs.append((p, kw["names"])) or pipeline.PipelineResult("answer", "ОТВЕТ", card()))
    for i in range(3):
        b.handle_update(msg(1, photo=[{"file_id": f"p{i}", "file_size": 5}], media_group_id="G1"))
    b.handle_update(msg(1, document={"file_id": "d", "file_name": "deed.pdf"}, media_group_id="G1"))
    assert jobs == [] and 1 in b.busy and len(b.groups) == 1
    b._flush_group((1, "G1"))
    assert len(jobs) == 1 and len(jobs[0][0]) == 4 and jobs[0][1][-1] == "deed.pdf"
    assert [s[1] for s in api.sent].count("ОТВЕТ") == 1 and 1 not in b.busy
    assert any("Получено файлов: 4" in s[1] for s in api.sent)
    assert not list((tmp_path / "inbox").glob("*"))


def test_media_group_while_busy_is_refused_once(tmp_path):
    b, api = bot(tmp_path, group_wait=60)
    b.busy.add(1)
    for i in range(3):
        b.handle_update(msg(1, photo=[{"file_id": f"p{i}"}], media_group_id="G2"))
    assert [s[1] for s in api.sent].count("Предыдущий документ ещё в обработке, подождите.") == 1
    b._flush_group((1, "G2"))
    assert 1 in b.busy                                    # the running job is untouched


def test_leftover_job_dirs_purged_on_start(tmp_path):
    (tmp_path / "inbox" / "job_abc").mkdir(parents=True)
    (tmp_path / "inbox" / "job_abc" / "deed.pdf").write_bytes(b"owner data")
    bot(tmp_path)
    assert not list((tmp_path / "inbox").iterdir())
