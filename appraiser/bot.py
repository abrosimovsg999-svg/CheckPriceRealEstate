"""Telegram bot: long polling. Run: python -m appraiser.bot"""
from __future__ import annotations

import logging
import logging.handlers
import re
import shutil
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Optional

from . import admin, config, journal, notify, pipeline
from .redact import RedactingFormatter
from .telegram_api import FileTooBig, TelegramAPI, TelegramError

log = logging.getLogger("appraiser.bot")

MAX_LEN = 4096
GROUP_WAIT_S = 2.0          # an album arrives as separate updates: wait this long for the rest
MAX_GROUP_FILES = 10        # Telegram albums hold at most 10 items
DENY_REPLY_EVERY_S = 3600
TYPING_EVERY_S = 4.0
TYPING_MAX_S = 900.0

HELP = ("Пришлите Oqood или Title Deed — PDF, фото, Word или архив ZIP Через 1–2 минуты "
        "пришлю предварительный диапазон цены и список того, что дослать для более точной оценки.\n\n"
        "Команды:\n/sold <юнит> <цена> [ГГГГ-ММ-ДД] — записать реальную цену сделки\n"
        "/accuracy — точность прошлых оценок\n/help — эта справка")
ADMIN_HELP = ("\n\nАдминистратор:\n/status — состояние сервера и бота\n/logs [N] — последние N строк лога (до 150)\n"
              "/update — проверить и применить новую версию кода сейчас")
LOG_FILE_BYTES, LOG_FILE_KEEP = 1_000_000, 3
BEDROOM_KEYBOARD = {"inline_keyboard": [[
    {"text": "Студия", "callback_data": "bd:0"}, {"text": "1", "callback_data": "bd:1"},
    {"text": "2", "callback_data": "bd:2"}, {"text": "3", "callback_data": "bd:3"},
    {"text": "4+", "callback_data": "bd:4"}]]}


def setup_logging(log_dir=None) -> Optional[logging.Handler]:
    """stdout (journald) plus a rotating file log/bot.log (1 MB x 3) that /logs reads. Secrets are redacted in both."""
    fmt = RedactingFormatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    out = logging.StreamHandler(sys.stdout)
    out.setFormatter(fmt)
    root = logging.getLogger()
    root.handlers[:] = [out]
    root.setLevel(logging.INFO)
    try:
        d = Path(log_dir or config.LOG_DIR)
        d.mkdir(parents=True, exist_ok=True)
        fh = logging.handlers.RotatingFileHandler(d / admin.LOG_NAME, maxBytes=LOG_FILE_BYTES,
                                                  backupCount=LOG_FILE_KEEP, encoding="utf-8")
    except OSError:
        logging.getLogger("appraiser.bot").warning("cannot write log/bot.log; /logs will be empty")
        return None
    fh.setFormatter(fmt)
    root.addHandler(fh)
    return fh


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
                 max_mb: Optional[int] = None, group_wait: float = GROUP_WAIT_S, admin_ids=None):
        self.api = api
        self.allowed = set(config.ALLOWED_CHAT_IDS if allowed_ids is None else allowed_ids)
        if admin_ids is None:
            admin_ids = config.ADMIN_CHAT_IDS if allowed_ids is None else set()
        self.admins = set(admin_ids)
        self.allowed |= self.admins      # an administrator is always allowed to talk to the bot
        self.started = time.time()
        self.inbox = Path(inbox or config.INBOX_DIR)
        self.max_bytes = (max_mb or config.MAX_FILE_MB) * 1024 * 1024
        self.pool = ThreadPoolExecutor(max_workers=workers or config.WORKERS)
        self.busy: set = set()
        self.pending: dict = {}      # chat_id -> UnitCard awaiting bedrooms
        self.lock = threading.Lock()
        self.group_wait = group_wait
        self.groups: dict = {}       # (chat_id, media_group_id) -> album being collected
        self.denied_at: dict = {}    # stranger chat_id -> time of the last "access denied" reply
        self.purge_inbox()

    def purge_inbox(self) -> int:
        """Delete documents left over from a previous run (killed mid-job). They hold owner data."""
        n = 0
        try:
            for p in self.inbox.glob("*"):
                if p.is_file() and p.name != ".gitkeep":
                    p.unlink(missing_ok=True)
                    n += 1
                elif p.is_dir() and p.name.startswith("job_"):    # unpacked archive of a killed job
                    shutil.rmtree(p, ignore_errors=True)
                    n += 1
        except OSError:
            log.exception("inbox purge failed")
        if n:
            log.warning("removed %d leftover file(s) from inbox", n)
        return n

    # --- sending
    def say(self, chat_id, text: str, markup=None) -> None:
        parts = split_message(text)
        for i, p in enumerate(parts):
            try:
                self.api.send_message(chat_id, p, markup if i == len(parts) - 1 else None)
            except Exception:  # noqa: BLE001 - a failed send must never take a worker or the loop down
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
        # strangers get their chat id, but at most once per DENY_REPLY_EVERY_S: no reply to every message
        now = time.monotonic()
        with self.lock:
            last = self.denied_at.get(chat_id)
            if last is not None and now - last < DENY_REPLY_EVERY_S:
                return False
            if len(self.denied_at) >= 1000:
                self.denied_at.clear()
            self.denied_at[chat_id] = now
        self.say(chat_id, f"Доступ закрыт. Ваш chat id: {chat_id}. Передайте его владельцу бота, чтобы вас добавили.")
        return False

    def _message(self, m: dict) -> None:
        chat_id = m["chat"]["id"]
        if m["chat"].get("type") != "private" or not self._allowed(chat_id):
            return
        text = (m.get("text") or "").strip()
        group = m.get("media_group_id")
        if "document" in m:
            return self._file(chat_id, m["document"]["file_id"], m["document"].get("file_name") or "",
                              m["document"].get("file_size", 0), group)
        if "photo" in m:
            ph = max(m["photo"], key=lambda p: p.get("file_size", 0) or p.get("width", 0))
            return self._file(chat_id, ph["file_id"], "photo.jpg", ph.get("file_size", 0), group)
        if any(k in m for k in ("video", "video_note", "audio", "voice", "animation")):
            return self.say(chat_id, "Видео и аудио пока не учитываются. Пришлите Oqood или Title Deed — "
                                     "PDF, фото, Word или архив ZIP.")
        cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        if cmd in ("/status", "/logs", "/update") and chat_id in self.admins:
            return self._admin(chat_id, cmd, text.split()[1:])
        if cmd in ("/start", "/help"):
            self.say(chat_id, HELP + (ADMIN_HELP if chat_id in self.admins else ""))
        elif cmd == "/sold":
            self._sold(chat_id, text.split()[1:])
        elif cmd == "/accuracy":
            self.say(chat_id, journal.format_accuracy(journal.accuracy_report()))
        else:
            self.say(chat_id, "Пришлите Oqood или Title Deed — PDF, фото, Word или архив ZIP. Справка: /help")

    def _spawn(self, fn) -> None:
        threading.Thread(target=fn, daemon=True).start()

    def _admin(self, chat_id, cmd: str, args: list) -> None:
        """Service commands run off the polling loop: they call subprocesses and /update waits minutes."""
        def work():
            try:
                if cmd == "/status":
                    self.say(chat_id, admin.status_text(self, self.started))
                elif cmd == "/logs":
                    self.say(chat_id, admin.logs_text(admin.parse_n(args)))
                else:
                    self.say(chat_id, "Запрашиваю обновление, жду итог до 3 минут…")
                    self.say(chat_id, admin.request_update())
            except Exception:  # noqa: BLE001
                log.exception("admin command failed")
                self.say(chat_id, "Команда не выполнилась, подробности: /logs")
        self._spawn(work)

    def announce_start(self) -> None:
        """Tell the admins the bot (re)started and on which version. One notice per version per hour:
        a crash loop does not flood the chat, a new version is always announced."""
        try:
            ver = admin._version(Path(config.ROOT))
            notify.send_notice(f"start:{ver.split()[0] if ver != admin.NA else 'x'}",
                               f"Бот запущен. Версия: {ver}", api=self.api, admins=self.admins)
        except Exception:  # noqa: BLE001
            log.exception("start notice failed")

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

    def _too_big(self, chat_id) -> None:
        mb = self.max_bytes // 1024 // 1024
        if config.TELEGRAM_LOCAL_MODE:
            self.say(chat_id, f"Файл слишком большой: больше {mb} МБ. Пришлите только Title Deed или Oqood "
                              "отдельным файлом (PDF или фото).")
            return
        log.warning("file over %d MB refused: the cloud Bot API serves bots at most 20 MB; run a local "
                    "Bot API server (deploy/install.sh --with-local-bot-api) to lift the limit", mb)
        self.say(chat_id, f"Файл слишком большой: больше {mb} МБ, Telegram не отдаёт такие файлы боту. "
                          "Пришлите только Title Deed или Oqood отдельным файлом (PDF или фото).")

    def _file(self, chat_id, file_id: str, name: str, size: int, group=None) -> None:
        if size and size > self.max_bytes:
            return self._too_big(chat_id)
        if group is not None:
            return self._group_item(chat_id, group, file_id, name)
        with self.lock:
            if chat_id in self.busy:
                return self.say(chat_id, "Предыдущий документ ещё в обработке, подождите.")
            self.busy.add(chat_id)
            self.pending.pop(chat_id, None)
        self.say(chat_id, "Документ получен, читаю… обычно 1–2 минуты")
        self._submit_files(chat_id, [(file_id, name)])

    def _group_item(self, chat_id, group, file_id: str, name: str) -> None:
        """Album: items are separate updates with one media_group_id. The first one claims the chat,
        the rest join it; a timer that restarts on every item starts one job when the album is complete."""
        key = (chat_id, str(group))
        with self.lock:
            g = self.groups.get(key)
            if g is None:
                if chat_id in self.busy:
                    g = {"rejected": True, "items": [], "timer": None}
                else:
                    self.busy.add(chat_id)
                    self.pending.pop(chat_id, None)
                    g = {"rejected": False, "items": [], "timer": None}
                self.groups[key] = g
                first = True
            else:
                first = False
            if not g["rejected"] and len(g["items"]) < MAX_GROUP_FILES:
                g["items"].append((file_id, name))
            if g["timer"] is not None:
                g["timer"].cancel()
            t = threading.Timer(self.group_wait, self._flush_group, args=(key,))
            t.daemon = True
            g["timer"] = t
        if first and g["rejected"]:
            self.say(chat_id, "Предыдущий документ ещё в обработке, подождите.")
        t.start()

    def _flush_group(self, key) -> None:
        with self.lock:
            g = self.groups.pop(key, None)
        if g is None or g["rejected"]:
            return
        chat_id, items = key[0], g["items"]
        self.say(chat_id, f"Получено файлов: {len(items)}, читаю… обычно 1–3 минуты")
        self._submit_files(chat_id, items)

    def _submit_files(self, chat_id, items: list) -> None:
        dests = []
        for file_id, name in items:
            ext = re.sub(r"[^a-z0-9]", "", Path(name).suffix.lower())[:8]
            dests.append(self.inbox / f"{chat_id}_{uuid.uuid4().hex}{'.' + ext if ext else ''}")
        names = [n or "file" for _, n in items]
        ids = [f for f, _ in items]
        try:
            self.pool.submit(self._job, chat_id, lambda: self._download_and_process(chat_id, ids, dests, names))
        except Exception:  # noqa: BLE001 - e.g. pool shut down
            log.exception("submit failed")
            with self.lock:
                self.busy.discard(chat_id)
            self.say(chat_id, pipeline.render.FALLBACK)

    def _download_and_process(self, chat_id, file_ids: list, dests: list, names: list):
        """Runs in a worker (the polling loop never waits for a download). Files never outlive the job."""
        try:
            got = []
            for fid, dest in zip(file_ids, dests):
                try:
                    self.api.download_file(fid, dest, self.max_bytes)
                    got.append(dest)
                except FileTooBig:
                    self._too_big(chat_id)
                    if len(file_ids) == 1:
                        return None
                except TelegramError:
                    log.exception("download failed")
                    if len(file_ids) == 1:
                        return pipeline.PipelineResult("error", "Не удалось скачать файл, пришлите ещё раз.")
            if not got:
                return pipeline.PipelineResult("error", "Не удалось скачать файлы, пришлите ещё раз.")
            keep = [n for d, n in zip(dests, names) if d in got]
            return pipeline.process_document(got[0] if len(got) == 1 else got, chat_id, names=keep)
        finally:
            for dest in dests:
                try:
                    dest.unlink(missing_ok=True)
                except OSError:
                    log.exception("could not delete %s", dest.name)

    def _callback(self, cb: dict) -> None:
        chat_id = ((cb.get("message") or {}).get("chat") or {}).get("id")
        if chat_id is None or chat_id not in self.allowed:
            return
        try:
            self.api.answer_callback_query(cb["id"])
        except TelegramError:
            pass
        data = cb.get("data", "")
        m = re.fullmatch(r"bd:([0-4])", data)
        with self.lock:
            if chat_id in self.busy:
                return
            card = self.pending.pop(chat_id, None) if m else None
            if card is not None:
                self.busy.add(chat_id)
        if card is None:
            return self.say(chat_id, "Этот вопрос уже неактуален. Пришлите документ заново.")
        card.bedrooms = int(m.group(1))
        self.say(chat_id, "Принято, считаю…")
        self.pool.submit(self._job, chat_id, lambda: pipeline.process_card(card, chat_id))

    def _typing(self, chat_id, stop: threading.Event) -> None:
        """While a job runs, keep «печатает…» visible so the broker sees the bot is working.
        Telegram shows the status for ~5 s, so it is re-sent every TYPING_EVERY_S; capped in time."""
        deadline = time.monotonic() + TYPING_MAX_S
        while time.monotonic() < deadline:
            try:
                self.api.send_chat_action(chat_id, "typing")
            except Exception:  # noqa: BLE001 - a status line must never break a job
                log.debug("chat action failed", exc_info=True)
            if stop.wait(TYPING_EVERY_S):
                return

    def _job(self, chat_id, fn) -> None:
        stop = threading.Event()
        threading.Thread(target=self._typing, args=(chat_id, stop), daemon=True).start()
        try:
            res = fn()
        except Exception:  # noqa: BLE001
            log.exception("job crashed")
            res = pipeline.PipelineResult("error", pipeline.render.FALLBACK)
        finally:
            stop.set()
            with self.lock:
                self.busy.discard(chat_id)
        if res is None:                      # the job already told the broker everything (e.g. file too big)
            return
        if res.kind == "ask_bedrooms" and res.card is not None:
            with self.lock:
                self.pending[chat_id] = res.card
            self.say(chat_id, res.text, BEDROOM_KEYBOARD)
        else:
            self.say(chat_id, res.text)

    # --- loop
    def run(self, once: bool = False) -> None:
        offset, delay = None, 1
        log.info("bot started; whitelisted chats: %d, admins: %d", len(self.allowed), len(self.admins))
        if not once:
            self.announce_start()
        while True:
            try:
                updates = self.api.get_updates(offset)
                delay = 1
            except Exception as e:  # noqa: BLE001 - nothing may end the polling loop
                if not isinstance(e, TelegramError):
                    log.exception("getUpdates crashed")
                log.warning("getUpdates failed: %s; retry in %ss", e, delay)
                time.sleep(delay)
                delay = min(delay * 2, 60)
                continue
            for u in updates if isinstance(updates, list) else []:
                try:
                    offset = u["update_id"] + 1
                except (TypeError, KeyError):
                    continue
                self.handle_update(u)
            if once:
                return


def main() -> int:
    setup_logging()
    if not config.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN не задан в .env", file=sys.stderr)
        return 1
    Bot(TelegramAPI(config.TELEGRAM_BOT_TOKEN)).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
