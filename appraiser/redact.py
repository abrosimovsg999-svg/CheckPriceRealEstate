"""Removes secrets (bot token, api_hash) from text that leaves the server: Telegram messages, log tails."""
from __future__ import annotations

import logging
import os
import re

_PLACEHOLDER = "[скрыто]"
_TOKEN = re.compile(r"(?<!\d)\d{6,12}:[A-Za-z0-9_-]{30,}")
_HEX32 = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{32}(?![0-9A-Za-z])")
_KV = re.compile(r"(?i)\b(api[_-]?hash|bot[_-]?token|token|secret|password)(\s*[=:]\s*)\S+")
_SECRET_ENV = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_API_HASH")


def redact(text: str) -> str:
    text = str(text)
    for name in _SECRET_ENV:                 # the exact configured values, whatever their shape
        val = os.environ.get(name, "").strip()
        if len(val) >= 8:
            text = text.replace(val, _PLACEHOLDER)
    text = _TOKEN.sub(_PLACEHOLDER, text)
    text = _KV.sub(lambda m: f"{m.group(1)}{m.group(2)}{_PLACEHOLDER}", text)
    return _HEX32.sub(_PLACEHOLDER, text)


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))
