"""Administrator commands of the bot: /status, /logs, /update. Every piece degrades to «н/д», nothing raises."""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

from . import autoupdate, buildings, config
from .redact import redact

LOG_NAME = "bot.log"
LOGS_DEFAULT, LOGS_MAX = 40, 150
UPDATE_WAIT_S = 180
UPDATE_POLL_S = 3.0
NA = "н/д"
SYSTEM_UNITS = ("appraiser-bot.service", "appraiser-dld.timer", "appraiser-dld-verify.timer",
                "appraiser-autoupdate.timer")


def _safe(fn: Callable[[], str]) -> str:
    try:
        return fn()
    except Exception as e:  # noqa: BLE001 - a broken piece must not break the report
        return f"{NA} ({type(e).__name__})"


def _cmd(args: list[str], cwd: Optional[Path] = None, timeout: int = 10, check: bool = True) -> str:
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd)
    if check and r.returncode != 0:
        raise OSError(f"{args[0]} exit {r.returncode}")
    return r.stdout.strip()


def _version(root: Path) -> str:
    return _cmd(["git", "-C", str(root), "log", "-1", "--format=%h %s"], timeout=5) or NA


def _uptime(started: float, now: float) -> str:
    s = int(max(0, now - started))
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    return (f"{d} д " if d else "") + f"{h} ч {s // 60} мин"


def _systemd() -> str:
    parts = []
    for u in SYSTEM_UNITS:
        try:
            st = _cmd(["systemctl", "is-active", u], timeout=5, check=False).splitlines()[0]
            if st not in ("active", "inactive", "failed", "activating", "deactivating", "unknown"):
                st = NA
        except (OSError, subprocess.SubprocessError, IndexError):
            st = NA
        parts.append(f"{u.replace('appraiser-', '').replace('.service', '').replace('.timer', '-timer')}: {st}")
    return ", ".join(parts)


def _dld(data_dir: Path) -> str:
    lines = []
    for key in buildings.BUILDINGS:
        try:
            m = json.loads((Path(data_dir) / "dld" / f"{key}.meta.json").read_text(encoding="utf-8"))
            lines.append(f"  {key}: {m.get('row_count', NA)} сделок, загрузка {str(m.get('fetched_at', NA))[:16]}, "
                         f"последняя сделка {m.get('max_date', NA)}")
        except (OSError, ValueError):
            lines.append(f"  {key}: {NA}")
    return "\n".join(lines)


def _first_line(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        return NA
    return text[:400] if text else NA


def estimates_24h(log_dir: Path, now: Optional[datetime] = None) -> dict[str, int]:
    now = now or datetime.now(timezone.utc)
    path = Path(log_dir) / "estimates.jsonl"
    counts: dict[str, int] = {}
    with open(path, "rb") as f:                      # only the tail: the journal grows forever
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 2_000_000))
        data = f.read().decode("utf-8", "replace")
    for line in data.splitlines():
        try:
            e = json.loads(line)
            ts = datetime.fromisoformat(e["ts"])
        except (ValueError, KeyError, TypeError):
            continue
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if now - ts <= timedelta(hours=24):
            st = str(e.get("status", "?"))
            counts[st] = counts.get(st, 0) + 1
    return counts


def _estimates(log_dir: Path) -> str:
    try:
        c = estimates_24h(log_dir)
    except OSError:
        return "нет журнала"
    return ", ".join(f"{k}: {v}" for k, v in sorted(c.items())) + f" (всего {sum(c.values())})" if c else "0"


def _disk(root: Path) -> str:
    u = shutil.disk_usage(root)
    return f"свободно {u.free / 1e9:.1f} ГБ из {u.total / 1e9:.0f} ГБ"


def _claude() -> str:
    out = _cmd([config.CLAUDE_BIN, "--version"], timeout=10)
    return f"доступен ({out.splitlines()[0][:60]})" if out else "нет ответа"


def status_text(bot=None, started: Optional[float] = None, now: Optional[float] = None) -> str:
    root, log_dir = Path(config.ROOT), Path(config.LOG_DIR)
    now = time.time() if now is None else now
    jobs = NA
    if bot is not None:
        with bot.lock:
            jobs = f"в работе {len(bot.busy)}, ждут ответа о спальнях {len(bot.pending)}"
    rows = [
        ("Версия", _safe(lambda: _version(root))),
        ("Бот работает", _safe(lambda: _uptime(started, now)) if started is not None else NA),
        ("systemd", _safe(_systemd)),
        ("Автообновление, последний итог", _safe(lambda: autoupdate.read_last(log_dir).replace("\n", " | ")[:400] or NA)),
        ("Сверка DLD, последняя", _safe(lambda: _first_line(log_dir / "verify.last"))),
        ("Диск", _safe(lambda: _disk(root))),
        ("Локальный Bot API", "включён" if config.TELEGRAM_LOCAL_MODE else "нет (облачный)"),
        ("Claude CLI", _safe(_claude)),
        ("Задачи", jobs),
        ("Оценки за 24 ч", _safe(lambda: _estimates(log_dir))),
    ]
    text = "\n".join(f"{k}: {v}" for k, v in rows)
    text += "\nДанные DLD:\n" + _safe(lambda: _dld(Path(config.DATA_DIR)))
    return redact(text)


def parse_n(args: list[str]) -> int:
    try:
        n = int(args[0])
    except (IndexError, ValueError):
        return LOGS_DEFAULT
    return max(1, min(n, LOGS_MAX))


def logs_text(n: int, log_dir: Optional[Path] = None) -> str:
    path = Path(log_dir or config.LOG_DIR) / LOG_NAME
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 300_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return f"Файл {LOG_NAME} пока не создан или недоступен."
    tail = lines[-n:]
    return redact("\n".join(tail)) if tail else "Лог пуст."


def request_update(log_dir: Optional[Path] = None, wait_s: float = UPDATE_WAIT_S, poll_s: float = UPDATE_POLL_S,
                   sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.time) -> str:
    """Ask the systemd path unit to run the updater now, then wait for its summary in autoupdate.last.
    Blocking: call from a worker thread. If the update succeeds, the bot itself is restarted and this
    thread dies with it — the new bot's start notice is the confirmation."""
    log_dir = Path(log_dir or config.LOG_DIR)
    last = log_dir / "autoupdate.last"
    try:
        before = last.stat().st_mtime
    except OSError:
        before = 0.0
    try:
        autoupdate.clear_failed(log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "autoupdate.request").write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")
    except OSError as e:
        return f"Не удалось запросить обновление: {e}"
    deadline = clock() + wait_s
    while clock() < deadline:
        sleep(poll_s)
        try:
            if last.stat().st_mtime > before:
                return redact(autoupdate.read_last(log_dir))
        except OSError:
            pass
    return ("Итог пока не пришёл (за 3 минуты). Если обновление применилось, бот перезапустится и напишет сам; "
            "иначе смотрите /status. Если appraiser-autoupdate.path не установлен, выполните install.sh.")
