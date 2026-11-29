import json
import logging
import logging.handlers
from datetime import datetime, timedelta, timezone

import pytest

from appraiser import admin, autoupdate, bot as botmod, config, notify
from appraiser.redact import redact
from tests.test_bot import FakeAPI, SyncPool, msg

TOKEN = "123456789:" + "AbCdEfGhIjKlMnOpQrStUvWxYz012345678"


@pytest.fixture
def env(tmp_path, monkeypatch):
    log_dir = tmp_path / "log"
    log_dir.mkdir()
    monkeypatch.setattr(config, "LOG_DIR", log_dir)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(config, "ROOT", tmp_path)               # not a git repo: version must degrade
    monkeypatch.setattr(config, "CLAUDE_BIN", "definitely-not-installed-claude")
    monkeypatch.setattr(admin, "request_update", lambda *a, **k: "UPDATE-RESULT")
    return log_dir


def make(tmp_path, admins=(1,), allowed=(1, 2)):
    api = FakeAPI()
    b = botmod.Bot(api, allowed_ids=set(allowed), inbox=tmp_path / "inbox", admin_ids=set(admins))
    b.pool = SyncPool()
    b._spawn = lambda fn: fn()
    return b, api


@pytest.mark.parametrize("cmd", ["/status", "/logs", "/logs 5", "/update"])
def test_admin_only(env, tmp_path, cmd):
    b, api = make(tmp_path)
    b.handle_update(msg(2, text=cmd))                    # allowed broker, not admin: existing behaviour
    assert len(api.sent) == 1 and "Пришлите Oqood" in api.sent[0][1]
    assert "UPDATE-RESULT" not in api.sent[0][1] and "Версия" not in api.sent[0][1]
    api.sent.clear()
    b.handle_update(msg(99, text=cmd))                   # stranger: access denied only
    assert len(api.sent) == 1 and "Доступ закрыт" in api.sent[0][1]
    api.sent.clear()
    b.handle_update(msg(1, text=cmd))                    # admin
    assert api.sent and all("Пришлите Oqood" not in s[1] for s in api.sent)


def test_admin_help_only_for_admin(env, tmp_path):
    b, api = make(tmp_path)
    b.handle_update(msg(2, text="/help"))
    b.handle_update(msg(1, text="/help"))
    assert "/status" not in api.sent[0][1] and "/status" in api.sent[1][1]


def test_admin_is_always_allowed(env, tmp_path):
    b, api = make(tmp_path, admins=(7,), allowed=(1,))
    b.handle_update(msg(7, text="/status"))
    assert "Версия" in api.sent[0][1]


def test_status_degrades_when_everything_is_missing(env, tmp_path):
    b, api = make(tmp_path)
    b.handle_update(msg(1, text="/status"))
    t = api.sent[0][1]
    for key in ("Версия", "systemd", "Диск", "Claude CLI", "Задачи", "Оценки за 24 ч", "Данные DLD", "Локальный Bot API"):
        assert key in t
    assert "Claude CLI: н/д" in t and "Версия: н/д" in t


def test_status_with_data(env, tmp_path):
    (tmp_path / "data" / "dld").mkdir(parents=True)
    (tmp_path / "data" / "dld" / "burj_khalifa.meta.json").write_text(json.dumps(
        {"row_count": 88, "fetched_at": "2026-11-29T12:35:45+00:00", "max_date": "2026-11-16"}))
    now = datetime.now(timezone.utc)
    lines = [{"ts": (now - timedelta(hours=h)).isoformat(), "status": st} for h, st in
             [(1, "ok"), (2, "ok"), (3, "insufficient"), (30, "ok")]]
    (env / "estimates.jsonl").write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
    (env / "autoupdate.last").write_text("2026-11-29T10:00:00+00:00 ok\nОбновлено abc -> def")
    (env / "verify.last").write_text("2026-11-29T09:00:00+00:00 rc=0 расхождений: 0 из 9 проверок")
    b, api = make(tmp_path)
    b.busy.add(5)
    t = admin.status_text(b, started=0, now=90000)
    assert "88 сделок" in t and "2026-11-16" in t
    assert "ok: 2" in t and "insufficient: 1" in t and "(всего 3)" in t
    assert "Обновлено abc" in t and "расхождений: 0" in t
    assert "в работе 1" in t and "1 д 1 ч" in t


def test_status_survives_broken_files(env, tmp_path):
    (env / "estimates.jsonl").write_bytes(b"\xff\xfe garbage")
    (env / "autoupdate.last").write_bytes(b"\xff")
    (tmp_path / "data" / "dld").mkdir(parents=True)
    (tmp_path / "data" / "dld" / "burj_khalifa.meta.json").write_text("{bad")
    assert "Версия" in admin.status_text(None)


def test_logs_redacts_and_limits(env):
    (env / "bot.log").write_text("\n".join(
        [f"line {i}" for i in range(300)]
        + [f"GET https://api.telegram.org/bot{TOKEN}/getUpdates failed", "api_hash=0123456789abcdef0123456789abcdef",
           "TELEGRAM_BOT_TOKEN=" + TOKEN]) + "\n")
    out = admin.logs_text(admin.parse_n([]))
    assert len(out.splitlines()) == 40
    assert TOKEN not in out and "0123456789abcdef0123456789abcdef" not in out and "AbCdEfGh" not in out
    assert "line 299" in out and "getUpdates failed" in out
    assert len(admin.logs_text(admin.parse_n(["1000"])).splitlines()) == 150
    assert admin.parse_n(["0"]) == 1 and admin.parse_n(["x"]) == 40


def test_logs_message_split_and_plain(env, tmp_path):
    (env / "bot.log").write_text(("x" * 300 + "\n") * 150)
    b, api = make(tmp_path)
    b.handle_update(msg(1, text="/logs 150"))
    assert len(api.sent) > 1 and all(len(s[1]) <= 4096 for s in api.sent)
    assert all(s[2] is None for s in api.sent)


def test_logs_missing_file(env):
    assert "не создан" in admin.logs_text(40)


def test_redact_configured_secret(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "some-odd-shaped-secret-value")
    assert "odd-shaped" not in redact("err some-odd-shaped-secret-value end")
    assert "bot" in redact(f"/bot{TOKEN}/x") and TOKEN not in redact(f"/bot{TOKEN}/x")


def test_log_rotation_config(tmp_path):
    root = logging.getLogger()
    saved = root.handlers[:], root.level
    try:
        fh = botmod.setup_logging(tmp_path / "log")
        assert isinstance(fh, logging.handlers.RotatingFileHandler)
        assert fh.maxBytes == 1_000_000 and fh.backupCount == 3
        logging.getLogger("appraiser.x").error("boom %s", TOKEN)
        fh.flush()
        text = (tmp_path / "log" / "bot.log").read_text()
        assert "boom" in text and TOKEN not in text
    finally:
        for h in root.handlers[:]:
            h.close()
        root.handlers[:], root.level = saved[0], saved[1]


def test_log_dir_unwritable_does_not_crash(tmp_path):
    f = tmp_path / "file"
    f.write_text("x")
    root = logging.getLogger()
    saved = root.handlers[:], root.level
    try:
        assert botmod.setup_logging(f / "sub") is None
    finally:
        root.handlers[:], root.level = saved[0], saved[1]


def test_notice_rate_limit_per_kind(tmp_path):
    api, path = FakeAPI(), tmp_path / "n.json"
    kw = dict(api=api, admins={1, 2}, path=path)
    assert notify.send_notice("a", "one", now=1000, **kw)
    assert len(api.sent) == 2 and {s[0] for s in api.sent} == {1, 2}
    assert not notify.send_notice("a", "again", now=1000 + 3599, **kw)
    assert notify.send_notice("b", "other kind", now=1000 + 10, **kw)
    assert notify.send_notice("a", "after an hour", now=1000 + 3600, **kw)
    assert len(api.sent) == 6


def test_notice_only_to_admins_and_redacted(tmp_path):
    api = FakeAPI()
    assert not notify.send_notice("k", "x", api=api, admins=set(), path=tmp_path / "n.json")
    assert api.sent == []
    notify.send_notice("k2", f"token {TOKEN}", api=api, admins={5}, path=tmp_path / "n.json")
    assert api.sent[0][0] == 5 and TOKEN not in api.sent[0][1]


def test_failed_send_does_not_consume_the_rate_limit(tmp_path):
    class Broken(FakeAPI):
        def send_message(self, *a, **k):
            raise RuntimeError("net down")
    path = tmp_path / "n.json"
    assert not notify.send_notice("k", "x", api=Broken(), admins={1}, now=5, path=path)
    api = FakeAPI()
    assert notify.send_notice("k", "x", api=api, admins={1}, now=6, path=path)


def test_notify_cli_unit_text(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(notify, "send_notice", lambda kind, text: seen.append((kind, text)))
    monkeypatch.setattr(notify, "_journal_tail", lambda u: "boom line")
    assert notify.main(["--kind", "appraiser-dld.service", "--unit", "appraiser-dld.service"]) == 0
    assert seen[0][0] == "appraiser-dld.service" and "boom line" in seen[0][1]
    assert notify.main([]) == 2


def test_bot_announces_start_with_version(env, tmp_path, monkeypatch):
    b, api = make(tmp_path, admins=(1,))
    monkeypatch.setattr(admin, "_version", lambda root: "abc1234 subject")
    monkeypatch.setattr(config, "TELEGRAM_BOT_TOKEN", "")
    b.announce_start()
    assert api.sent and api.sent[0][0] == 1 and "abc1234" in api.sent[0][1]
    api.sent.clear()
    b.announce_start()                                  # crash loop on the same version: silent
    assert api.sent == []


def test_request_update_waits_for_result(env):
    import importlib
    importlib.reload(admin)                              # undo the env fixture's stub
    t = {"now": 0.0}

    def sleep(s):
        t["now"] += s
        if t["now"] >= 9:
            (env / "autoupdate.last").write_text("2026-11-29T10:00:00+00:00 tests-failed\nboom")

    out = admin.request_update(env, wait_s=180, poll_s=3, sleep=sleep, clock=lambda: t["now"])
    assert "tests-failed" in out
    assert (env / "autoupdate.request").exists()


def test_request_update_timeout_message(env):
    import importlib
    importlib.reload(admin)
    t = {"now": 0.0}
    out = admin.request_update(env, wait_s=30, poll_s=3, sleep=lambda s: t.__setitem__("now", t["now"] + s),
                               clock=lambda: t["now"])
    assert "не пришёл" in out


def test_request_update_clears_failed_mark(env):
    import importlib
    importlib.reload(admin)
    (env / "autoupdate.state").write_text(json.dumps({"failed_sha": "abc"}))
    admin.request_update(env, wait_s=1, poll_s=1, sleep=lambda s: None, clock=iter([0, 0, 5]).__next__)
    assert "failed_sha" not in json.loads((env / "autoupdate.state").read_text())
