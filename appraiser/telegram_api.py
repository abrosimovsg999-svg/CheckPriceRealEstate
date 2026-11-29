"""Minimal Telegram Bot API client over urllib (stdlib only)."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional


class TelegramError(Exception):
    pass


class FileTooBig(TelegramError):
    """The file exceeds what this Bot API server hands to bots (20 MB on the cloud API)."""


CHUNK = 1 << 20


class TelegramAPI:
    def __init__(self, token: str, opener=None, base: Optional[str] = None, local: Optional[bool] = None,
                 files_dir: Optional[str] = None):
        from . import config
        self.token = token
        self.base = (base or config.TELEGRAM_API_BASE).rstrip("/")
        self.local = config.TELEGRAM_LOCAL_MODE if local is None else local
        self.files_dir = config.TELEGRAM_LOCAL_FILES_DIR if files_dir is None else files_dir
        self._open = opener or urllib.request.urlopen

    def call(self, method: str, params: Optional[dict] = None, timeout: int = 30) -> dict:
        req = urllib.request.Request(f"{self.base}/bot{self.token}/{method}",
                                     data=json.dumps(params or {}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with self._open(req, timeout=timeout) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 400 and "too big" in _http_error_text(e):
                raise FileTooBig(f"{method}: file is too big") from None
            raise TelegramError(f"{method}: HTTP {e.code}") from None
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            raise TelegramError(f"{method}: {type(e).__name__}") from None  # never leak token in URLs
        if isinstance(data, dict) and "too big" in str(data.get("description", "")).lower():
            raise FileTooBig(f"{method}: file is too big")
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

    def send_chat_action(self, chat_id, action: str = "typing") -> None:
        """Shows «печатает…» under the bot's name for ~5 s (Telegram clears it on the next message)."""
        self.call("sendChatAction", {"chat_id": chat_id, "action": action}, timeout=10)

    def answer_callback_query(self, cb_id: str, text: str = "") -> None:
        self.call("answerCallbackQuery", {"callback_query_id": cb_id, "text": text})

    def _local_source(self, file_path: str) -> str:
        """Local mode: getFile returns an absolute path on this machine. Never trust it blindly:
        it must resolve (symlinks included) to a regular file inside the configured Bot API data dir."""
        root = os.path.realpath(self.files_dir) if self.files_dir else ""
        real = os.path.realpath(file_path)
        if not root or not os.path.isabs(file_path) or os.path.commonpath([root, real]) != root or real == root:
            raise TelegramError("getFile: path outside the Bot API data dir")
        if not os.path.isfile(real):
            raise TelegramError("getFile: not a regular file")
        return real

    def download_file(self, file_id: str, dest: Path, max_bytes: int) -> Path:
        info = self.call("getFile", {"file_id": file_id})
        if not isinstance(info, dict) or not isinstance(info.get("file_path"), str):
            raise TelegramError("getFile: no file_path")
        if (info.get("file_size") or 0) > max_bytes:
            raise FileTooBig("file too large")
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if self.local and os.path.isabs(info["file_path"]):
                src = self._local_source(info["file_path"])
                if os.path.getsize(src) > max_bytes:
                    raise FileTooBig("file too large")
                with open(src, "rb") as r, open(dest, "wb") as w:
                    self._stream(r, w, max_bytes)
                try:
                    os.unlink(src)          # the Bot API server keeps every file it fetched: owner data must go
                except OSError:
                    pass
                return dest
            url = f"{self.base}/file/bot{self.token}/{info['file_path']}"
            with self._open(urllib.request.Request(url), timeout=60) as r, open(dest, "wb") as w:
                self._stream(r, w, max_bytes)
        except FileTooBig:
            dest.unlink(missing_ok=True)
            raise
        except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException) as e:
            dest.unlink(missing_ok=True)
            raise TelegramError(f"download: {type(e).__name__}") from None
        except TelegramError:
            dest.unlink(missing_ok=True)
            raise
        return dest

    @staticmethod
    def _stream(r, w, max_bytes: int) -> None:
        """Chunked copy; a file is never held in memory and never grows past max_bytes."""
        n = 0
        while True:
            chunk = r.read(CHUNK)
            if not chunk:
                return
            n += len(chunk)
            if n > max_bytes:
                raise FileTooBig("file too large")
            w.write(chunk)


def _http_error_text(e) -> str:
    try:
        return e.read(500).decode("utf-8", "replace").lower()
    except Exception:  # noqa: BLE001
        return ""
