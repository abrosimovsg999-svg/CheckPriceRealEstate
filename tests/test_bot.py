from concurrent.futures import ThreadPoolExecutor

import pytest

from appraiser import bot as botmod, config, journal, pipeline
from appraiser.telegram_api import TelegramError
from tests.test_render import card


class FakeAPI:
    def __init__(self):
        self.sent, self.answered, self.actions = [], [], []

    def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append((chat_id, text, reply_markup))

    def answer_callback_query(self, cb_id, text=""):
        self.answered.append(cb_id)

    def send_chat_action(self, chat_id, action="typing"):
        self.actions.append((chat_id, action))

    def download_file(self, file_id, dest, max_bytes):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"pdf")
        return dest


class SyncPool:
    def submit(self, fn, *a):
        fn(*a)


def make(tmp_path, allowed=(1,)):
    api = FakeAPI()
    b = botmod.Bot(api, allowed_ids=set(allowed), inbox=tmp_path / "inbox")
    b.pool = SyncPool()
    return b, api


def msg(chat, **kw):
    return {"update_id": 1, "message": {"chat": {"id": chat, "type": "private"}, **kw}}


def test_whitelist_denied_shows_chat_id(tmp_path):
    b, api = make(tmp_path, allowed=())
    b.handle_update(msg(55, text="/start"))
    assert "55" in api.sent[0][1] and "Доступ закрыт" in api.sent[0][1]
    b.handle_update(msg(55, document={"file_id": "f", "file_name": "a.pdf"}))
    assert all("Доступ закрыт" in s[1] for s in api.sent)


def test_help(tmp_path):
    b, api = make(tmp_path)
    b.handle_update(msg(1, text="/help"))
    assert "Oqood" in api.sent[0][1]


def test_document_flow(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    monkeypatch.setattr(pipeline, "process_document",
                        lambda p, c, **kw: pipeline.PipelineResult("answer", "ГОТОВО", card()))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.PDF", "file_size": 10}))
    assert "Документ получен" in api.sent[0][1] and api.sent[1][1] == "ГОТОВО"
    assert 1 not in b.busy


def test_any_extension_goes_to_intake_and_big_file_is_refused(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    seen = []
    monkeypatch.setattr(pipeline, "process_document",
                        lambda p, c, **kw: seen.append((p.suffix, kw["names"])) or pipeline.PipelineResult("answer", "OK", card()))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "1_Terraces_Marasi_Drive_708.zip", "file_size": 9_000_000}))
    assert seen == [(".zip", ["1_Terraces_Marasi_Drive_708.zip"])] and api.sent[-1][1] == "OK"
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf", "file_size": 99 * 1024 * 1024}))
    assert "слишком большой" in api.sent[-1][1] and "20 МБ" in api.sent[-1][1] and "отдельным файлом" in api.sent[-1][1]
    assert "ZIP" in botmod.HELP and "Word" in botmod.HELP


def test_bedrooms_callback_flow(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    monkeypatch.setattr(pipeline, "process_document",
                        lambda p, c, **kw: pipeline.PipelineResult("ask_bedrooms", "Сколько спален?", card(bedrooms=None)))
    got = {}

    def fake_card(c, chat):
        got["beds"] = c.bedrooms
        return pipeline.PipelineResult("answer", "ОЦЕНКА", c)
    monkeypatch.setattr(pipeline, "process_card", fake_card)
    b.handle_update(msg(1, photo=[{"file_id": "s", "file_size": 1}, {"file_id": "l", "file_size": 9}]))
    kb = api.sent[-1][2]
    assert "Студия" in str(kb) and 1 in b.pending
    b.handle_update({"update_id": 2, "callback_query": {"id": "c1", "data": "bd:2", "message": {"chat": {"id": 1}}}})
    assert got["beds"] == 2 and api.sent[-1][1] == "ОЦЕНКА" and api.answered == ["c1"]
    # stale callback
    b.handle_update({"update_id": 3, "callback_query": {"id": "c2", "data": "bd:2", "message": {"chat": {"id": 1}}}})
    assert "неактуален" in api.sent[-1][1]


def test_callback_from_stranger_ignored(tmp_path):
    b, api = make(tmp_path)
    b.pending[9] = card(bedrooms=None)
    b.handle_update({"update_id": 2, "callback_query": {"id": "c", "data": "bd:1", "message": {"chat": {"id": 9}}}})
    assert api.sent == [] and 9 in b.pending


def test_one_job_per_chat(tmp_path):
    b, api = make(tmp_path)
    b.busy.add(1)
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf"}))
    assert "ещё в обработке" in api.sent[0][1]


def test_sold_and_accuracy(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "UNITS_DIR", tmp_path / "units")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "log")
    from tests.test_render import ok
    journal.record_estimate(card(), ok(low_aed=3_000_000, mid_aed=3_300_000, high_aed=3_500_000), 1)
    b, api = make(tmp_path)
    b.handle_update(msg(1, text="/sold 4506 3 100 000".replace(" 100 000", "100000")))
    assert "Записано" in api.sent[-1][1] and "6.45" in api.sent[-1][1]
    b.handle_update(msg(1, text="/sold"))
    assert "Формат" in api.sent[-1][1]
    b.handle_update(msg(1, text="/sold 1111 5"))
    assert "нет" in api.sent[-1][1]
    b.handle_update(msg(1, text="/accuracy"))
    assert "Сверка" in api.sent[-1][1]


def test_bad_update_does_not_crash(tmp_path):
    b, api = make(tmp_path)
    b.handle_update({"update_id": 1, "message": {}})
    b.handle_update({"update_id": 2, "message": {"chat": {"id": 1, "type": "private"}, "document": {}}})


def test_split_message():
    parts = botmod.split_message("\n".join(["x" * 100] * 100))
    assert len(parts) > 1 and all(len(p) <= 4096 for p in parts)
    assert len(botmod.split_message("y" * 9000)) == 3


def test_send_failure_swallowed(tmp_path):
    b, api = make(tmp_path)

    def bad(*a, **k):
        raise TelegramError("x")
    api.send_message = bad
    b.handle_update(msg(1, text="/help"))


# ---------------------------------------------------------------- robustness

def test_download_crash_frees_chat_and_leaves_no_file(tmp_path, monkeypatch):
    b, api = make(tmp_path)

    def half_written(file_id, dest, max_bytes):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"partial")
        raise RuntimeError("disk / protocol error that is not a TelegramError")
    api.download_file = half_written
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf"}))
    assert 1 not in b.busy                                    # was: chat stuck in "ещё в обработке" until restart
    assert not list((tmp_path / "inbox").glob("*"))
    assert "Не удалось" in api.sent[-1][1] and not any(ch.isdigit() for ch in api.sent[-1][1])
    api.download_file = lambda f, dest, m: (_ for _ in ()).throw(TelegramError("x"))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf"}))
    assert 1 not in b.busy and "скачать" in api.sent[-1][1]


def test_file_removed_even_if_pipeline_crashes_or_forgets(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    monkeypatch.setattr(pipeline, "process_document", lambda p, c, **kw: (_ for _ in ()).throw(RuntimeError("boom")))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf"}))
    assert not list((tmp_path / "inbox").glob("*")) and 1 not in b.busy
    assert "Не удалось сформировать" in api.sent[-1][1]
    monkeypatch.setattr(pipeline, "process_document", lambda p, c, **kw: pipeline.PipelineResult("answer", "OK", card()))
    b.handle_update(msg(1, photo=[{"file_id": "s", "file_size": 1}]))
    assert not list((tmp_path / "inbox").glob("*")) and api.sent[-1][1] == "OK"


def test_leftover_inbox_files_purged_on_start(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "1_deadbeef.pdf").write_bytes(b"owner passport scan")
    (inbox / ".gitkeep").write_text("")
    make(tmp_path)
    assert [p.name for p in inbox.iterdir()] == [".gitkeep"]


def test_stranger_gets_one_reply_not_one_per_message(tmp_path):
    b, api = make(tmp_path, allowed=())
    for _ in range(5):
        b.handle_update(msg(55, text="hi"))
        b.handle_update(msg(55, document={"file_id": "f", "file_name": "a.pdf"}))
    assert len(api.sent) == 1 and not list((tmp_path / "inbox").glob("*")) if (tmp_path / "inbox").exists() else len(api.sent) == 1
    b.handle_update({"update_id": 1, "message": {"chat": {"id": -100, "type": "group"}, "text": "/start"}})
    assert len(api.sent) == 1                                 # groups are ignored silently


def test_polling_loop_survives_anything(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    monkeypatch.setattr(botmod.time, "sleep", lambda s: None)
    seq = [RuntimeError("not a TelegramError"), TelegramError("net"), "garbage",
           [None, {"no_id": 1}, {"update_id": 7, "callback_query": {"id": "c"}},
            {"update_id": 8, "message": {"chat": {"id": 1, "type": "private"}, "text": "/help"}}]]
    offsets = []

    def get_updates(offset):
        offsets.append(offset)
        item = seq.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    api.get_updates = get_updates
    b.run(once=True)          # garbage -> returns after the first non-failing poll
    b.run(once=True)
    assert "Oqood" in api.sent[-1][1] and not seq
    api.get_updates = lambda offset: offsets.append(offset) or []
    b.run(once=True)


def test_concurrent_jobs_bounded_by_worker_pool(tmp_path, monkeypatch):
    import threading, time
    api = FakeAPI()
    b = botmod.Bot(api, allowed_ids=set(range(1, 9)), inbox=tmp_path / "inbox", workers=2)
    state = {"now": 0, "max": 0}
    lock = threading.Lock()

    def slow(p, c, **kw):
        with lock:
            state["now"] += 1
            state["max"] = max(state["max"], state["now"])
        time.sleep(0.05)
        with lock:
            state["now"] -= 1
        return pipeline.PipelineResult("answer", "OK", card())
    monkeypatch.setattr(pipeline, "process_document", slow)
    for chat in range(1, 9):
        b.handle_update(msg(chat, document={"file_id": "f", "file_name": "a.pdf"}))
        b.handle_update(msg(chat, document={"file_id": "f", "file_name": "b.pdf"}))   # second one refused while busy
    b.pool.shutdown(wait=True)
    assert state["max"] <= 2 and sum(1 for s in api.sent if s[1] == "OK") == 8
    assert sum(1 for s in api.sent if "ещё в обработке" in s[1]) == 8
    assert not b.busy and not list((tmp_path / "inbox").glob("*"))


def test_typing_indicator_shown_while_job_runs(tmp_path, monkeypatch):
    import time as _t
    monkeypatch.setattr(botmod, "TYPING_EVERY_S", 0.01)
    b, api = make(tmp_path)
    b.busy.add(1)

    def slow():
        deadline = _t.monotonic() + 2
        while len(api.actions) < 2 and _t.monotonic() < deadline:
            _t.sleep(0.01)
        return pipeline.PipelineResult("answer", "ГОТОВО")

    b._job(1, slow)
    assert len(api.actions) >= 2 and all(a == (1, "typing") for a in api.actions)
    assert api.sent[-1][1] == "ГОТОВО"


def test_typing_failure_does_not_break_job(tmp_path):
    b, api = make(tmp_path)
    b.busy.add(1)

    def boom(chat_id, action="typing"):
        raise RuntimeError("telegram down")

    api.send_chat_action = boom
    b._job(1, lambda: pipeline.PipelineResult("answer", "ГОТОВО"))
    assert api.sent[-1][1] == "ГОТОВО" and 1 not in b.busy
