"""Unattended, pull-based update of the server's code. Run by deploy/auto-update.sh (systemd timer, every 10 min).

    python -m appraiser.autoupdate

Flow: lock -> git fetch -> (nothing new: quiet exit) -> refuse on local changes / diverged history ->
back up data/dld -> fast-forward only -> merge the server's DLD data back -> pytest -> DLD verify (informational)
-> restart the bot -> it must be `active` within 20 s. Tests fail or the bot does not come up: roll back to the
previous commit (data re-merged, so no stored sale is lost), notify the admins, write log/autoupdate.last.
Never touches .env, units/, log/ (except its own files) or inbox/. A commit that failed is not retried until a
newer commit arrives or an admin sends /update (which clears the mark).

Files (in log/): autoupdate.last (outcome of the last run that did something), autoupdate.state,
autoupdate.lock, autoupdate.request (created by the bot's /update; picked up by appraiser-autoupdate.path).
"""
from __future__ import annotations

import fcntl
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from . import config
from .redact import redact

SERVICE = "appraiser-bot.service"
ACTIVE_TIMEOUT_S = 20.0
ACTIVE_SETTLE_S = 3.0
TESTS_TIMEOUT_S = 900
VERIFY_TIMEOUT_S = 1200

# statuses; the first word of autoupdate.last. FAILED ones make the process exit 1.
OK, UP_TO_DATE, LOCKED = "ok", "up-to-date", "locked"
TESTS_FAILED, ROLLED_BACK, REFUSED, FETCH_FAILED, ERROR = "tests-failed", "rolled-back", "refused", "fetch-failed", "error"
FAILED = {TESTS_FAILED, ROLLED_BACK, REFUSED, ERROR}


@dataclass
class Outcome:
    status: str
    message: str = ""

    @property
    def failed(self) -> bool:
        return self.status in FAILED


def _git_env() -> dict:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"       # unattended: fail instead of asking for a password
    env["LC_ALL"] = "C"
    return env


def git(repo: Path, *args: str, check: bool = True, timeout: int = 120) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout, env=_git_env())
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout.strip()


def _git_ok(repo: Path, *args: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=_git_env()).returncode == 0


# --- default side effects (all replaced in tests)
def _run(cmd: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def default_run_tests(repo: Path) -> tuple[bool, str]:
    if _run([sys.executable, "-c", "import pytest"], repo, 30).returncode != 0:
        return False, "pytest не установлен (sudo apt install python3-pytest): без тестов автообновление не применяет код"
    try:
        r = _run([sys.executable, "-m", "pytest", "-q"], repo, TESTS_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return False, "pytest не уложился в таймаут"
    return r.returncode == 0, (r.stdout + r.stderr)


def default_run_verify(repo: Path) -> int:
    try:
        return _run([sys.executable, "-m", "appraiser.dld.verify"], repo, VERIFY_TIMEOUT_S).returncode
    except subprocess.TimeoutExpired:
        return 124


def default_merge_data(repo: Path, backup: Path) -> bool:
    """Union the pre-update copy of every DLD csv with the file now in the tree. Nothing is ever lost."""
    ok = True
    for f in sorted(backup.glob("*.csv")):
        r = _run([sys.executable, "-m", "appraiser.dld.fetch", "--building", f.stem, "--merge-from", str(f)], repo, 600)
        ok &= r.returncode == 0
    return ok


def default_restart() -> bool:
    return subprocess.run(["sudo", "-n", "systemctl", "restart", SERVICE], capture_output=True).returncode == 0


def default_is_active() -> bool:
    r = subprocess.run(["systemctl", "is-active", SERVICE], capture_output=True, text=True)
    return r.stdout.strip() == "active"


def default_notify(kind: str, text: str) -> None:
    try:
        from .notify import send_notice
        send_notice(kind, text)
    except Exception:  # noqa: BLE001
        pass


@dataclass
class Hooks:
    run_tests: Callable[[Path], tuple[bool, str]] = default_run_tests
    run_verify: Callable[[Path], int] = default_run_verify
    merge_data: Callable[[Path, Path], bool] = default_merge_data
    restart: Callable[[], bool] = default_restart
    is_active: Callable[[], bool] = default_is_active
    notify: Callable[[str, str], None] = default_notify
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic


# --- state files
def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def write_last(log_dir: Path, outcome: Outcome) -> None:
    body = redact(outcome.message).strip()[:3000]
    _atomic_text(Path(log_dir) / "autoupdate.last", f"{_now()} {outcome.status}\n{body}\n")


def read_last(log_dir: Path) -> str:
    try:
        return (Path(log_dir) / "autoupdate.last").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _load_state(log_dir: Path) -> dict:
    try:
        d = json.loads((Path(log_dir) / "autoupdate.state").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(log_dir: Path, state: dict) -> None:
    _atomic_text(Path(log_dir) / "autoupdate.state", json.dumps(state))


def clear_failed(log_dir: Path) -> None:
    """Called by /update: the next run retries even the commit that failed before."""
    state = _load_state(log_dir)
    if state.pop("failed_sha", None) is not None:
        _save_state(log_dir, state)


# --- steps
def wait_active(hooks: Hooks, timeout: float = ACTIVE_TIMEOUT_S, settle: float = ACTIVE_SETTLE_S) -> bool:
    """`active` within `timeout`, and still active `settle` seconds later (a crash on import is seen)."""
    deadline = hooks.clock() + timeout
    while hooks.clock() < deadline:
        if hooks.is_active():
            hooks.sleep(settle)
            if hooks.is_active():
                return True
        else:
            hooks.sleep(1.0)
    return False


def dirty_paths(repo: Path) -> list[str]:
    """Tracked files with local changes, except data/dld/ (the server's timer legitimately rewrites it)."""
    r = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],
                       capture_output=True, text=True, env=_git_env())      # not git(): its strip() eats the leading blank
    if r.returncode != 0:
        raise RuntimeError(f"git status: {r.stderr.strip()[:300]}")
    return [line for line in r.stdout.splitlines() if line.strip() and not line[3:].startswith("data/dld/")]


def _backup_data(repo: Path) -> Path:
    backup = repo / "backup" / f"dld-auto-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    backup.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.csv", "*.meta.json"):
        for f in (repo / "data" / "dld").glob(pattern):
            shutil.copy2(f, backup / f.name)
    return backup


def _prune_backups(repo: Path, keep: int = 14) -> None:
    dirs = sorted((repo / "backup").glob("dld-auto-*"))
    for d in dirs[:-keep]:
        shutil.rmtree(d, ignore_errors=True)


def _subject(repo: Path, rev: str) -> str:
    try:
        return git(repo, "log", "-1", "--format=%h %s", rev)
    except Exception:  # noqa: BLE001
        return rev[:7]


def _rollback(repo: Path, old: str, backup: Path, hooks: Hooks) -> bool:
    git(repo, "reset", "--hard", old)
    return hooks.merge_data(repo, backup)


def run(repo: Path, log_dir: Path, hooks: Optional[Hooks] = None, branch: Optional[str] = None,
        remote: str = "origin") -> Outcome:
    hooks = hooks or Hooks()
    repo, log_dir = Path(repo), Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    request = log_dir / "autoupdate.request"
    manual = request.exists()
    try:
        request.unlink(missing_ok=True)
    except OSError:
        pass

    lock = open(log_dir / "autoupdate.lock", "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        out = Outcome(LOCKED, "Другое обновление уже выполняется.")
        if manual:
            write_last(log_dir, out)
        return out
    try:
        out = _run_locked(repo, log_dir, hooks, branch, remote, manual)
    except Exception as e:  # noqa: BLE001 - the updater must always leave a trace and never raise into systemd
        out = Outcome(ERROR, f"Непредвиденная ошибка автообновления: {type(e).__name__}: {e}")
        write_last(log_dir, out)
        hooks.notify("update_error", f"Автообновление: {out.message}")
    finally:
        lock.close()
    return out


def _run_locked(repo: Path, log_dir: Path, hooks: Hooks, branch: Optional[str], remote: str, manual: bool) -> Outcome:
    current = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    branch = branch or config.AUTOUPDATE_BRANCH or current

    def done(out: Outcome, notify_kind: Optional[str] = None, quiet: bool = False) -> Outcome:
        if not quiet or manual:
            write_last(log_dir, out)
        if notify_kind:
            hooks.notify(notify_kind, f"Автообновление: {out.status}.\n{out.message}"[:3500])
        return out

    if current == "HEAD" or current != branch:
        return done(Outcome(REFUSED, f"На сервере выбрана ветка '{current}', автообновление следит за '{branch}'. "
                                     f"Выполните git checkout {branch} вручную."), "update_refused")
    try:
        git(repo, "fetch", remote, branch)
        remote_sha = git(repo, "rev-parse", "FETCH_HEAD")
    except Exception as e:  # noqa: BLE001 - network or credentials; retried in 10 minutes
        return done(Outcome(FETCH_FAILED, f"git fetch не удался: {e}"), quiet=True)
    old = git(repo, "rev-parse", "HEAD")
    if remote_sha == old or _git_ok(repo, "merge-base", "--is-ancestor", remote_sha, old):
        return done(Outcome(UP_TO_DATE, f"Новых коммитов нет ({_subject(repo, old)})."), quiet=True)
    if not _git_ok(repo, "merge-base", "--is-ancestor", old, remote_sha):
        return done(Outcome(REFUSED, "Локальная история разошлась с удалённой (на сервере есть коммиты, которых нет "
                                     "в ветке). Автообновление только fast-forward и ничего не перезаписывает."),
                    "update_refused")
    dirty = dirty_paths(repo)
    if dirty:
        return done(Outcome(REFUSED, "На сервере есть локальные изменения в отслеживаемых файлах, обновление "
                                     "отменено:\n" + "\n".join(dirty[:10])), "update_refused")
    state = _load_state(log_dir)
    if state.get("failed_sha") == remote_sha:
        return done(Outcome(UP_TO_DATE, f"Коммит {remote_sha[:7]} уже не прошёл проверку; жду нового коммита "
                                        "(или /update для повтора)."), quiet=True)

    new_subject = _subject(repo, remote_sha)
    backup = _backup_data(repo)
    _prune_backups(repo)
    git(repo, "checkout", "--", "data/dld", check=False)
    try:
        git(repo, "merge", "--ff-only", remote_sha)
    except Exception as e:  # noqa: BLE001
        hooks.merge_data(repo, backup)
        return done(Outcome(REFUSED, f"Fast-forward не удался, код не изменён: {e}"), "update_refused")
    data_ok = hooks.merge_data(repo, backup)

    def fail(status: str, text: str, kind: str, rollback: bool = True) -> Outcome:
        restored = ""
        if rollback:
            try:
                ok = _rollback(repo, old, backup, hooks)
                restored = f"\nОткат на {_subject(repo, old)}." + ("" if ok else " ВНИМАНИЕ: данные DLD не удалось объединить, копия: " + str(backup))
            except Exception as e:  # noqa: BLE001
                restored = f"\nОткат НЕ УДАЛСЯ ({e}); копия данных: {backup}"
        state["failed_sha"] = remote_sha
        _save_state(log_dir, state)
        return done(Outcome(status, f"Обновление {old[:7]} -> {new_subject}\n{text}{restored}"), kind)

    if not data_ok:
        return fail(ROLLED_BACK, "Не удалось объединить данные DLD с новой версией.", "update_failed")
    ok, output = hooks.run_tests(repo)
    if not ok:
        tail = "\n".join(output.strip().splitlines()[-15:])
        return fail(TESTS_FAILED, f"Тесты не прошли, бот остаётся на прежнем коде.\n{tail}", "update_failed")
    verify_rc = hooks.run_verify(repo)

    restarted = hooks.restart()
    if not restarted or not wait_active(hooks):
        why = "systemctl restart не выполнился (проверьте /etc/sudoers.d/appraiser)" if not restarted \
            else f"бот не стал active за {int(ACTIVE_TIMEOUT_S)} с после перезапуска"
        out = fail(ROLLED_BACK, f"Тесты прошли, но {why}.", "update_failed")
        hooks.restart()
        if not wait_active(hooks):
            out.message += "\nБОТ НЕ ЗАПУСТИЛСЯ и на старом коде. Нужен вход на сервер."
            write_last(log_dir, out)
            hooks.notify("bot_down", out.message)
        return out

    if state.pop("failed_sha", None) is not None:
        _save_state(log_dir, state)
    msg = f"Обновлено {old[:7]} -> {new_subject}. Тесты прошли, бот active."
    if verify_rc != 0:
        msg += f"\nСверка DLD: код {verify_rc} (расхождение или API недоступен), см. /status."
        hooks.notify("verify_failed", f"После обновления сверка данных DLD не пройдена (код {verify_rc}). "
                                      "Ответы бота идут на данных, которые не подтверждены источником.")
    return done(Outcome(OK, msg))


def main(argv=None) -> int:
    out = run(config.ROOT, config.LOG_DIR)
    print(f"{out.status}: {redact(out.message)}")
    return 1 if out.failed else 0


if __name__ == "__main__":
    sys.exit(main())
