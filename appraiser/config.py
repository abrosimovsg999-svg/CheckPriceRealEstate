"""Paths and settings. Stdlib only; reads `.env` from the repo root."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
UNITS_DIR = ROOT / "units"
LOG_DIR = ROOT / "log"
INBOX_DIR = ROOT / "inbox"
CALIBRATION_PATH = DATA_DIR / "calibration.json"


def load_env(path: Path | None = None) -> dict[str, str]:
    """Parse a simple KEY=VALUE file into os.environ (existing env wins)."""
    path = path or (ROOT / ".env")
    loaded: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return loaded
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        loaded[key] = value
        os.environ.setdefault(key, value)
    return loaded


load_env()


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def _ids(raw: str) -> set[int]:
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.add(int(part))
    return out


TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED_CHAT_IDS = _ids(os.environ.get("ALLOWED_CHAT_IDS", ""))
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "sonnet")
EXTRACT_TIMEOUT_S = _int("EXTRACT_TIMEOUT_S", 150)
LISTINGS_TIMEOUT_S = _int("LISTINGS_TIMEOUT_S", 90)
LISTINGS_ENABLED = os.environ.get("LISTINGS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "")
MAX_FILE_MB = _int("MAX_FILE_MB", 20)
WORKERS = _int("WORKERS", 3)
