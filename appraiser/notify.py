"""Service notices to the bot's administrators (and only them).

    python -m appraiser.notify [--kind KIND] [--unit UNIT] ["text"]

Used by the bot (start), by appraiser.autoupdate and by the systemd `OnFailure=` hook
(deploy/appraiser-notify@.service). At most one notice per kind per hour (state: log/notify.json).
Text is redacted (bot token, api_hash) before it is sent. Never raises: a failed notice must not break the caller.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from . import config
from .redact import redact

RATE_LIMIT_S = 3600
MAX_TEXT = 3800


def _state_path(path: Optional[Path]) -> Path:
    return Path(path) if path else Path(config.LOG_DIR) / "notify.json"


def send_notice(kind: str, text: str, api=None, admins=None, now: Optional[float] = None,
                path: Optional[Path] = None, rate_limit_s: float = RATE_LIMIT_S) -> bool:
    """True if the notice was sent to at least one admin. False: rate-limited, no admins, or send failed."""
    admins = sorted(config.ADMIN_CHAT_IDS if admins is None else admins)
    if not admins:
        return False
    now = time.time() if now is None else now
    state_file = _state_path(path)
    try:
        state_file.parent.mkdir(parents=True, exist_ok=True)
        lock = open(str(state_file) + ".lock", "a")
    except OSError:
        return False
    with lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX)
            try:
                state = json.loads(state_file.read_text(encoding="utf-8"))
                if not isinstance(state, dict):
                    state = {}
            except (OSError, ValueError):
                state = {}
            last = state.get(kind)
            if isinstance(last, (int, float)) and 0 <= now - last < rate_limit_s:
                return False
            if api is None:
                if not config.TELEGRAM_BOT_TOKEN:
                    return False
                from .telegram_api import TelegramAPI
                api = TelegramAPI(config.TELEGRAM_BOT_TOKEN)
            body = redact(text)[:MAX_TEXT]
            sent = False
            for chat_id in admins:
                try:
                    api.send_message(chat_id, body)
                    sent = True
                except Exception as e:  # noqa: BLE001
                    print(f"notice to {chat_id} failed: {redact(repr(e))}", file=sys.stderr)
            if sent:
                state[kind] = now
                # keep the file small: forget kinds older than a day
                state = {k: v for k, v in state.items() if isinstance(v, (int, float)) and now - v < 86400}
                tmp = state_file.with_suffix(".tmp")
                tmp.write_text(json.dumps(state), encoding="utf-8")
                os.replace(tmp, state_file)
            return sent
        except Exception as e:  # noqa: BLE001
            print(f"notice failed: {redact(repr(e))}", file=sys.stderr)
            return False


def _journal_tail(unit: str, lines: int = 15) -> str:
    try:
        r = subprocess.run(["journalctl", "-u", unit, "-n", str(lines), "--no-pager", "-o", "cat"],
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kind", default="manual")
    ap.add_argument("--unit", default=None, help="systemd unit that failed: its journal tail is attached")
    ap.add_argument("text", nargs="*")
    a = ap.parse_args(argv)
    text = " ".join(a.text)
    if a.unit:
        tail = _journal_tail(a.unit)
        text = (text or f"Сбой systemd-юнита {a.unit}.") + (f"\n\nПоследние строки журнала:\n{tail}" if tail else
                                                            "\n(журнал недоступен этому пользователю)")
    if not text:
        print("нужен текст или --unit", file=sys.stderr)
        return 2
    send_notice(a.kind, text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
