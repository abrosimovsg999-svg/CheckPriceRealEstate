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


def _id_list(raw: str) -> list[int]:
    out: list[int] = []
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit() and int(part) not in out:
            out.append(int(part))
    return out


def _ids(raw: str) -> set[int]:
    return set(_id_list(raw))


TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED_CHAT_IDS = _ids(os.environ.get("ALLOWED_CHAT_IDS", ""))
_ALLOWED_ORDERED = _id_list(os.environ.get("ALLOWED_CHAT_IDS", ""))
# administrators: service commands (/status, /logs, /update) and service notices. Default: the first allowed id.
ADMIN_CHAT_IDS = _ids(os.environ.get("ADMIN_CHAT_IDS", "")) or set(_ALLOWED_ORDERED[:1])
# branch the unattended updater follows; empty = the branch checked out on the server
AUTOUPDATE_BRANCH = os.environ.get("AUTOUPDATE_BRANCH", "").strip()
CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "sonnet")
EXTRACT_TIMEOUT_S = _int("EXTRACT_TIMEOUT_S", 150)
LISTINGS_TIMEOUT_S = _int("LISTINGS_TIMEOUT_S", 90)
LISTINGS_ENABLED = os.environ.get("LISTINGS_ENABLED", "1").strip().lower() not in ("0", "false", "no", "")
def _flag(raw: str) -> bool:
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _int_from(env, name: str, default: int) -> int:
    try:
        v = int(str(env.get(name, "")).strip() or default)
    except (TypeError, ValueError):
        return default
    return v if v > 0 else default


def load_limits(env) -> dict:
    """Size limits from an env mapping. Defaults scale with the Bot API mode: the cloud API hands a bot at
    most 20 MB per file; a self-hosted server in --local mode up to 2 GB."""
    local = _flag(str(env.get("TELEGRAM_LOCAL_MODE", "0")))
    d = (dict(max_file_mb=2000, intake_max_file_mb=1024, intake_max_total_mb=4096, intake_max_members=300)
         if local else dict(max_file_mb=20, intake_max_file_mb=25, intake_max_total_mb=150, intake_max_members=60))
    return {
        "local": local,
        "max_file_mb": _int_from(env, "MAX_FILE_MB", d["max_file_mb"]),
        "intake_max_file_mb": _int_from(env, "INTAKE_MAX_FILE_MB", d["intake_max_file_mb"]),
        "intake_max_total_mb": _int_from(env, "INTAKE_MAX_TOTAL_MB", d["intake_max_total_mb"]),
        "intake_max_members": _int_from(env, "INTAKE_MAX_MEMBERS", d["intake_max_members"]),
    }


TELEGRAM_API_BASE = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org").strip().rstrip("/") \
    or "https://api.telegram.org"
TELEGRAM_LOCAL_MODE = _flag(os.environ.get("TELEGRAM_LOCAL_MODE", "0"))
# where the local Bot API server keeps downloaded files (getFile returns absolute paths below it)
TELEGRAM_LOCAL_FILES_DIR = os.environ.get("TELEGRAM_LOCAL_FILES_DIR", "").strip()
_LIMITS = load_limits(os.environ)
MAX_FILE_MB = _LIMITS["max_file_mb"]
INTAKE_MAX_FILE_MB = _LIMITS["intake_max_file_mb"]
INTAKE_MAX_TOTAL_MB = _LIMITS["intake_max_total_mb"]
INTAKE_MAX_MEMBERS = _LIMITS["intake_max_members"]
WORKERS = _int("WORKERS", 3)
