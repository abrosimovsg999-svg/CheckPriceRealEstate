"""Minimal Telegram Bot API client over urllib (stdlib only)."""
from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional


class TelegramError(Exception):
    pass


class TelegramAPI:
    def __init__(self, token: str, opener=None, base="https://api.telegram.org"):
        self.token = token
        self.base = base
        self._open = opener or urllib.request.urlopen

    def call(self, method: str, params: Optional[dict] = None, timeout: int = 30) -> dict:
        req = urllib.request.Request(f"{self.base}/bot{self.token}/{method}",
                                     data=json.dumps(params or {}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with self._open(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            raise TelegramError(f"{method}: HTTP {e.code}") from None
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            raise TelegramError(f"{method}: {type(e).__name__}") from None  # never leak token in URLs
        if not isinstance(data, dict) or not data.get("ok") or "result" not in data:
            raise TelegramError(f"{method}: {data.get('description') if isinstance(data, dict) else 'bad response'}")
        return data["result"]

    def get_updates(self, offset: Optional[int], timeout: int = 30) -> list:
        p = {"timeout": timeout, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            p["offset"] = offset
        return self.call("getUpdates", p, timeout=timeout + 15)

    def send_message(self, chat_id, text: str, reply_markup: Optional[dict] = None) -> dict:
        p = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        if reply_markup:
            p["reply_markup"] = reply_markup
        return self.call("sendMessage", p)

    def answer_callback_query(self, cb_id: str, text: str = "") -> None:
        self.call("answerCallbackQuery", {"callback_query_id": cb_id, "text": text})

    def download_file(self, file_id: str, dest: Path, max_bytes: int) -> Path:
        info = self.call("getFile", {"file_id": file_id})
        if not isinstance(info, dict) or not isinstance(info.get("file_path"), str):
            raise TelegramError("getFile: no file_path")
        if (info.get("file_size") or 0) > max_bytes:
            raise TelegramError("file too large")
        url = f"{self.base}/file/bot{self.token}/{info['file_path']}"
        try:
            with self._open(urllib.request.Request(url), timeout=60) as r:
                body = r.read(max_bytes + 1)
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            raise TelegramError(f"download: {type(e).__name__}") from None
        if len(body) > max_bytes:
            raise TelegramError("file too large")
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        except OSError as e:
            dest.unlink(missing_ok=True)
            raise TelegramError(f"download: cannot store file ({type(e).__name__})") from None
        return dest
