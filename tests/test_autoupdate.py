import fcntl
import subprocess
from pathlib import Path

import pytest

from appraiser import autoupdate as au

GIT = ["git", "-c", "user.email=t@t", "-c", "user.name=t"]


def sh(cwd, *args):
    return subprocess.run([*GIT, *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def pair(tmp_path):
    origin = tmp_path / "origin.git"
    sh(tmp_path, "init", "--bare", "-b", "main", str(origin))
    work = tmp_path / "work"
    sh(tmp_path, "clone", str(origin), str(work))
    (work / "data" / "dld").mkdir(parents=True)
    (work / "data" / "dld" / "b.csv").write_text("id\n1\n")
    (work / "app.txt").write_text("v1\n")
    sh(work, "add", "-A")
    sh(work, "commit", "-m", "v1")
    sh(work, "push", "origin", "HEAD:main")
    server = tmp_path / "server"
    sh(tmp_path, "clone", "-b", "main", str(origin), str(server))
    return work, server, tmp_path / "logdir"


def push_commit(work, text="v2\n", msg="v2"):
    (work / "app.txt").write_text(text)
    sh(work, "commit", "-am", msg)
    sh(work, "push", "origin", "HEAD:main")
    return sh(work, "rev-parse", "HEAD")


class Fake:
    """Hooks that record calls; behaviour is set per test."""

    def __init__(self, tests_ok=True, verify_rc=0, active=True, restart_ok=True):
        self.tests_ok, self.verify_rc, self.active, self.restart_ok = tests_ok, verify_rc, active, restart_ok
        self.calls, self.notices, self.t = [], [], 0.0
        self.active_seq = None

    def hooks(self):
        def run_tests(repo):
            self.calls.append("tests")
            return self.tests_ok, "collected 3\nFAILED test_x\n1 failed"

        def verify(repo):
            self.calls.append("verify")
            return self.verify_rc

        def merge(repo, backup):
            self.calls.append("merge")
            # emulate fetch --merge-from: the server's copy wins back (union with the tree is the real logic)
            for f in backup.glob("*.csv"):
                (repo / "data" / "dld" / f.name).write_text(f.read_text())
            return True

        def restart():
            self.calls.append("restart")
            return self.restart_ok

        def is_active():
            if self.active_seq is not None:
                return self.active_seq.pop(0) if self.active_seq else self.active
            return self.active

        def sleep(s):
            self.t += s

        return au.Hooks(run_tests=run_tests, run_verify=verify, merge_data=merge, restart=restart, is_active=is_active,
                        notify=lambda k, t: self.notices.append((k, t)), sleep=sleep, clock=lambda: self.t)


def test_up_to_date_is_quiet(pair):
    work, server, logs = pair
    f = Fake()
    out = au.run(server, logs, f.hooks())
    assert out.status == au.UP_TO_DATE and f.calls == [] and f.notices == []
    assert not (logs / "autoupdate.last").exists()          # nothing to report


def test_new_commit_passes(pair):
    work, server, logs = pair
    # the server's timer has appended a sale locally: must survive
    (server / "data" / "dld" / "b.csv").write_text("id\n1\n2\n")
    new = push_commit(work)
    f = Fake()
    out = au.run(server, logs, f.hooks())
    assert out.status == au.OK, out.message
    assert sh(server, "rev-parse", "HEAD") == new
    assert f.calls == ["merge", "tests", "verify", "restart"]
    assert (server / "data" / "dld" / "b.csv").read_text() == "id\n1\n2\n"
    last = au.read_last(logs)
    assert last.splitlines()[0].endswith(" ok") and "v2" in last
    assert f.notices == []                                  # the new bot announces itself on start


def test_tests_fail_rolls_back_and_does_not_restart(pair):
    work, server, logs = pair
    old = sh(server, "rev-parse", "HEAD")
    (server / "data" / "dld" / "b.csv").write_text("id\n1\n2\n")
    new = push_commit(work)
    f = Fake(tests_ok=False)
    out = au.run(server, logs, f.hooks())
    assert out.status == au.TESTS_FAILED
    assert sh(server, "rev-parse", "HEAD") == old
    assert (server / "app.txt").read_text() == "v1\n"
    assert "restart" not in f.calls
    assert (server / "data" / "dld" / "b.csv").read_text() == "id\n1\n2\n"      # data kept through the rollback
    assert "tests-failed" in au.read_last(logs) and "1 failed" in au.read_last(logs)
    assert f.notices and f.notices[0][0] == "update_failed"
    # the same bad commit is not retried every 10 minutes ...
    f2 = Fake()
    assert au.run(server, logs, f2.hooks()).status == au.UP_TO_DATE and f2.calls == []
    # ... until an admin asks (/update) or a newer commit arrives
    au.clear_failed(logs)
    assert au.run(server, logs, Fake().hooks()).status == au.OK
    assert sh(server, "rev-parse", "HEAD") == new


def test_bot_not_active_rolls_back_and_restarts_old_code(pair):
    work, server, logs = pair
    old = sh(server, "rev-parse", "HEAD")
    push_commit(work)
    f = Fake()
    f.active_seq = [False] * 40 + [True, True]     # never active in the 20 s window, then fine on the old code
    h = f.hooks()
    seq_calls = {"n": 0}
    orig_restart = h.restart

    def restart():
        seq_calls["n"] += 1
        if seq_calls["n"] == 2:                    # second restart = the rollback one: the old code starts fine
            f.active_seq = None
            f.active = True
        return orig_restart()
    h.restart = restart
    out = au.run(server, logs, h)
    assert out.status == au.ROLLED_BACK
    assert sh(server, "rev-parse", "HEAD") == old
    assert f.calls.count("restart") == 2
    assert f.notices[0][0] == "update_failed" and "active" in f.notices[0][1]
    assert au.read_last(logs).splitlines()[0].endswith("rolled-back")


def test_bot_crashes_right_after_start_is_detected(pair):
    work, server, logs = pair
    push_commit(work)
    f = Fake()
    f.active_seq = [True, False] + [False] * 60     # active for a moment, dead 3 s later
    out = au.run(server, logs, f.hooks())
    assert out.status == au.ROLLED_BACK


def test_old_code_also_down_raises_alarm(pair):
    work, server, logs = pair
    push_commit(work)
    f = Fake(active=False)
    out = au.run(server, logs, f.hooks())
    assert out.status == au.ROLLED_BACK and "НЕ ЗАПУСТИЛСЯ" in out.message
    assert "bot_down" in [k for k, _ in f.notices]


def test_restart_not_permitted(pair):
    work, server, logs = pair
    old = sh(server, "rev-parse", "HEAD")
    push_commit(work)
    f = Fake(restart_ok=False, active=True)
    out = au.run(server, logs, f.hooks())
    assert out.status == au.ROLLED_BACK and "sudoers" in out.message
    assert sh(server, "rev-parse", "HEAD") == old


def test_dirty_tree_refused(pair):
    work, server, logs = pair
    push_commit(work)
    (server / "app.txt").write_text("hand edit\n")
    f = Fake()
    out = au.run(server, logs, f.hooks())
    assert out.status == au.REFUSED and "app.txt" in out.message
    assert (server / "app.txt").read_text() == "hand edit\n"       # never overwritten
    assert f.calls == [] and f.notices[0][0] == "update_refused"


def test_dirty_data_dld_alone_is_fine(pair):
    work, server, logs = pair
    push_commit(work)
    (server / "data" / "dld" / "b.csv").write_text("id\n1\n9\n")
    assert au.run(server, logs, Fake().hooks()).status == au.OK


def test_diverged_history_refused(pair):
    work, server, logs = pair
    push_commit(work)
    (server / "local.txt").write_text("x")
    sh(server, "add", "local.txt")
    sh(server, "commit", "-m", "local only")
    local = sh(server, "rev-parse", "HEAD")
    f = Fake()
    out = au.run(server, logs, f.hooks())
    assert out.status == au.REFUSED and "разошлась" in out.message
    assert sh(server, "rev-parse", "HEAD") == local and f.calls == []


def test_lock_held(pair):
    work, server, logs = pair
    push_commit(work)
    logs.mkdir()
    with open(logs / "autoupdate.lock", "a") as held:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f = Fake()
        out = au.run(server, logs, f.hooks())
    assert out.status == au.LOCKED and f.calls == []
    assert sh(server, "log", "-1", "--format=%s") == "v1"


def test_manual_request_reports_even_when_up_to_date(pair):
    work, server, logs = pair
    logs.mkdir()
    (logs / "autoupdate.request").write_text("x")
    out = au.run(server, logs, Fake().hooks())
    assert out.status == au.UP_TO_DATE
    assert not (logs / "autoupdate.request").exists()
    assert "up-to-date" in au.read_last(logs)


def test_branch_mismatch_refused(pair):
    work, server, logs = pair
    out = au.run(server, logs, Fake().hooks(), branch="release")
    assert out.status == au.REFUSED and "release" in out.message


def test_fetch_failure_is_quiet(pair, tmp_path):
    work, server, logs = pair
    sh(server, "remote", "set-url", "origin", str(tmp_path / "nope.git"))
    f = Fake()
    out = au.run(server, logs, f.hooks())
    assert out.status == au.FETCH_FAILED and not out.failed and f.notices == []
    assert not (logs / "autoupdate.last").exists()


def test_verify_failure_still_updates_but_warns(pair):
    work, server, logs = pair
    push_commit(work)
    f = Fake(verify_rc=1)
    out = au.run(server, logs, f.hooks())
    assert out.status == au.OK and "Сверка DLD" in out.message
    assert [k for k, _ in f.notices] == ["verify_failed"]


def test_last_file_is_redacted(pair):
    work, server, logs = pair
    push_commit(work)
    f = Fake(tests_ok=False)
    h = f.hooks()
    h.run_tests = lambda repo: (False, "boom 123456789:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
    au.run(server, logs, h)
    assert "AAAAAAAAAAAA" not in au.read_last(logs)
