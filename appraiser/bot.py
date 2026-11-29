"""Telegram bot: long polling. Run: python -m appraiser.bot"""
from __future__ import annotations

import logging
import re
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Optional

from . import config, journal, pipeline
from .telegram_api import TelegramAPI, TelegramError

log = logging.getLogger("appraiser.bot")

ALLOWED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}
MAX_LEN = 4096
HELP = ("Пришлите Oqood или Title Deed (PDF или фото) — через 1–2 минуты пришлю предварительный "
        "диапазон цены и список того, что дослать для более точной оценки.\n\n"
        "Команды:\n/sold <юнит> <цена> [ГГГГ-ММ-ДД] — записать реальную цену сделки\n"
        "/accuracy — точность прошлых оценок\n/help — эта справка")
BEDROOM_KEYBOARD = {"inline_keyboard": [[
    {"text": "Студия", "callback_data": "bd:0"}, {"text": "1", "callback_data": "bd:1"},
    {"text": "2", "callback_data": "bd:2"}, {"text": "3", "callback_data": "bd:3"},
    {"text": "4+", "callback_data": "bd:4"}]]}


def split_message(text: str, limit: int = MAX_LEN) -> list[str]:
    parts, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:limit])
            line = line[limit:]
        if len(cur) + len(line) + 1 > limit:
            parts.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        parts.append(cur)
    return parts or [""]


class Bot:
    def __init__(self, api, allowed_ids=None, inbox: Optional[Path] = None, workers: Optional[int] = None,
                 max_mb: Optional[int] = None):
        self.api = api
        self.allowed = set(config.ALLOWED_CHAT_IDS if allowed_ids is None else allowed_ids)
        self.inbox = Path(inbox or config.INBOX_DIR)
        self.max_bytes = (max_mb or config.MAX_FILE_MB) * 1024 * 1024
        self.pool = ThreadPoolExecutor(max_workers=workers or config.WORKERS)
        self.busy: set = set()
        self.pending: dict = {}      # chat_id -> UnitCard awaiting bedrooms
        self.lock = threading.Lock()

    # --- sending
    def say(self, chat_id, text: str, markup=None) -> None:
        parts = split_message(text)
        for i, p in enumerate(parts):
            try:
                self.api.send_message(chat_id, p, markup if i == len(parts) - 1 else None)
            except TelegramError:
                log.exception("send failed")

    # --- updates
    def handle_update(self, upd: dict) -> None:
        try:
            if "callback_query" in upd:
                self._callback(upd["callback_query"])
            elif "message" in upd:
                self._message(upd["message"])
        except Exception:  # noqa: BLE001
            log.exception("bad update")

    def _allowed(self, chat_id) -> bool:
        if chat_id in self.allowed:
            return True
        self.say(chat_id, f"Доступ закрыт. Ваш chat id: {chat_id}. Передайте его владельцу бота, чтобы вас добавили.")
        return False

    def _message(self, m: dict) -> None:
        chat_id = m["chat"]["id"]
        if m["chat"].get("type") != "private" or not self._allowed(chat_id):
            return
        text = (m.get("text") or "").strip()
        if "document" in m:
            return self._file(chat_id, m["document"]["file_id"], m["document"].get("file_name") or "",
                              m["document"].get("file_size", 0))
        if "photo" in m:
            ph = max(m["photo"], key=lambda p: p.get("file_size", 0) or p.get("width", 0))
            return self._file(chat_id, ph["file_id"], "photo.jpg", ph.get("file_size", 0))
        cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        if cmd in ("/start", "/help"):
            self.say(chat_id, HELP)
        elif cmd == "/sold":
            self._sold(chat_id, text.split()[1:])
        elif cmd == "/accuracy":
            self.say(chat_id, journal.format_accuracy(journal.accuracy_report()))
        else:
            self.say(chat_id, "Пришлите Oqood или Title Deed (PDF или фото). Справка: /help")

    def _sold(self, chat_id, args: list) -> None:
        try:
            unit = args[0]
            price = float(re.sub(r"[ ,_]", "", args[1]))
            d = date.fromisoformat(args[2]) if len(args) > 2 else None
        except (IndexError, ValueError):
            return self.say(chat_id, "Формат: /sold <юнит> <цена в AED> [ГГГГ-ММ-ДД], например /sold 4506 3100000")
        try:
            s = journal.record_sale(unit, price, d)
        except journal.JournalError as e:
            return self.say(chat_id, str(e))
        extra = (f" Середина оценки отличалась от факта на {s['error_pct']}%, цена "
                 f"{'попала в диапазон' if s['in_range'] else 'вне диапазона'}.") if "error_pct" in s else ""
        self.say(chat_id, "Записано." + extra)

    def _file(self, chat_id, file_id: str, name: str, size: int) -> None:
        ext = Path(name).suffix.lower()
        if ext not in ALLOWED_EXT:
            return self.say(chat_id, "Нужен файл PDF, JPG, PNG или WEBP.")
        if size and size > self.max_bytes:
            return self.say(chat_id, f"Файл слишком большой (максимум {self.max_bytes // 1024 // 1024} МБ).")
        with self.lock:
            if chat_id in self.busy:
                return self.say(chat_id, "Предыдущий документ ещё в обработке, подождите.")
            self.busy.add(chat_id)
        try:
            dest = self.api.download_file(file_id, self.inbox / f"{chat_id}_{uuid.uuid4().hex}{ext}", self.max_bytes)
        except TelegramError:
            log.exception("download failed")
            with self.lock:
                self.busy.discard(chat_id)
            return self.say(chat_id, "Не удалось скачать файл, пришлите ещё раз.")
        self.pending.pop(chat_id, None)
        self.say(chat_id, "Документ получен, читаю… обычно 1–2 минуты")
        self.pool.submit(self._job, chat_id, lambda: pipeline.process_document(dest, chat_id))

    def _callback(self, cb: dict) -> None:
        chat_id = cb["message"]["chat"]["id"]
        if chat_id not in self.allowed:
            return
        try:
            self.api.answer_callback_query(cb["id"])
        except TelegramError:
            pass
        data = cb.get("data", "")
        m = re.fullmatch(r"bd:([0-4])", data)
        card = self.pending.get(chat_id)
        if not m or card is None:
            return self.say(chat_id, "Этот вопрос уже неактуален. Пришлите документ заново.")
        with self.lock:
            if chat_id in self.busy:
                return
            self.busy.add(chat_id)
        self.pending.pop(chat_id, None)
        card.bedrooms = int(m.group(1))
        self.say(chat_id, "Принято, считаю…")
        self.pool.submit(self._job, chat_id, lambda: pipeline.process_card(card, chat_id))

    def _job(self, chat_id, fn) -> None:
        try:
            res = fn()
        except Exception:  # noqa: BLE001
            log.exception("job crashed")
            res = pipeline.PipelineResult("error", "Не удалось сформировать оценку, попробуйте позже.")
        finally:
            with self.lock:
                self.busy.discard(chat_id)
        if res.kind == "ask_bedrooms":
            self.pending[chat_id] = res.card
            self.say(chat_id, res.text, BEDROOM_KEYBOARD)
        else:
            self.say(chat_id, res.text)

    # --- loop
    def run(self) -> None:
        offset, delay = None, 1
        log.info("bot started; whitelisted chats: %d", len(self.allowed))
        while True:
            try:
                updates = self.api.get_updates(offset)
                delay = 1
            except TelegramError as e:
                log.warning("getUpdates failed: %s; retry in %ss", e, delay)
                time.sleep(delay)
                delay = min(delay * 2, 60)
                continue
            for u in updates:
                offset = u["update_id"] + 1
                self.handle_update(u)


def main() -> int:
    logging.basicConfig(stream=sys.stdout, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not config.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN не задан в .env", file=sys.stderr)
        return 1
    Bot(TelegramAPI(config.TELEGRAM_BOT_TOKEN)).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
