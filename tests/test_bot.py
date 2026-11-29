from concurrent.futures import ThreadPoolExecutor

import pytest

from appraiser import bot as botmod, config, journal, pipeline
from appraiser.telegram_api import TelegramError
from tests.test_render import card


class FakeAPI:
    def __init__(self):
        self.sent, self.answered = [], []

    def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append((chat_id, text, reply_markup))

    def answer_callback_query(self, cb_id, text=""):
        self.answered.append(cb_id)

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
                        lambda p, c: pipeline.PipelineResult("answer", "ГОТОВО", card()))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.PDF", "file_size": 10}))
    assert "Документ получен" in api.sent[0][1] and api.sent[1][1] == "ГОТОВО"
    assert 1 not in b.busy


def test_rejects_bad_extension_and_size(tmp_path):
    b, api = make(tmp_path)
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.exe"}))
    b.handle_update(msg(1, document={"file_id": "f", "file_name": "a.pdf", "file_size": 99 * 1024 * 1024}))
    assert "PDF" in api.sent[0][1] and "слишком большой" in api.sent[1][1]


def test_bedrooms_callback_flow(tmp_path, monkeypatch):
    b, api = make(tmp_path)
    monkeypatch.setattr(pipeline, "process_document",
                        lambda p, c: pipeline.PipelineResult("ask_bedrooms", "Сколько спален?", card(bedrooms=None)))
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
