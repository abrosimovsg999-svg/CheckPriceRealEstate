"""Source verification against a fake DLD API: match, mismatch, missing row, past-year row."""
import random
from datetime import date

import pytest

from appraiser.dld import fetch, verify
from tests.test_dld_fetch import _raw

TODAY = date(2026, 11, 29)


def _store(tmp_path, raws, key="burj_khalifa"):
    rows = fetch.merge({}, fetch.select_building_rows(raws, key))
    fetch.write_dataset(key, rows, 0, tmp_path)


class Api:
    """fetcher(d1, d2) like fetch_window: the rows whose date lies in the window."""
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def __call__(self, d1, d2):
        self.calls.append((d1, d2))
        return [r for r in self.rows if d1.isoformat() <= r["INSTANCE_DATE"][:10] <= d2.isoformat()]


def raws(n=12):
    return [_raw(f"11-{i}-2026", f"2026-{1 + i % 11:02d}-{3 + i:02d}T10:00:00", 3_000_000 + i * 10_000) for i in range(n)]


def run(tmp_path, api, **kw):
    return verify.run(["burj_khalifa"], kw.pop("n", 5), TODAY, tmp_path, api, seed=1)


def test_everything_matches(tmp_path):
    rs = raws()
    _store(tmp_path, rs)
    checks = run(tmp_path, Api(rs))
    assert len(checks) == 8 and all(c.status == "ok" for c in checks)       # 5 random + 3 newest
    newest = {c.transaction_number for c in checks[:3]}
    stored = fetch.read_existing("burj_khalifa", tmp_path)
    top3 = sorted(stored.values(), key=lambda r: (r["date"], r["transaction_number"]), reverse=True)[:3]
    assert newest == {r["transaction_number"] for r in top3}
    assert verify.main(["--n", "5", "--seed", "1"], Api(rs), TODAY, tmp_path) == 0


@pytest.mark.parametrize("field,value,label", [
    ("TRANS_VALUE", 3_333_333, "price"), ("ACTUAL_AREA", 150.0, "area"), ("PROCEDURE_AREA", 50.0, "procedure_area"),
    ("ROOMS_EN", "2 B/R", "rooms"), ("PROCEDURE_EN", "Delayed Sell", "procedure"),
    ("PROJECT_EN", "BURJ KHALIFA", "project"), ("INSTANCE_DATE", "2026-11-20T10:00:00", "date"),
])
def test_each_changed_field_is_a_mismatch(tmp_path, field, value, label, capsys):
    rs = raws()
    _store(tmp_path, rs)
    live = [dict(r) for r in rs]
    for r in live:
        # the live API disagrees with what we stored (on every row); a moved date stays in the +-3 day window
        r[field] = (r["INSTANCE_DATE"][:8] + f"{int(r['INSTANCE_DATE'][8:10]) + 1:02d}T10:00:00") if field == "INSTANCE_DATE" else value
    api = Api(live)
    checks = run(tmp_path, api)
    assert checks and all(c.status == "mismatch" for c in checks)
    assert all(label in [d[0] for d in c.diffs] for c in checks)
    assert verify.main(["--n", "2", "--seed", "1"], api, TODAY, tmp_path) == 1
    out = capsys.readouterr().out
    assert "РАСХОЖДЕНИЕ" in out and "ПРОВЕРКА НЕ ПРОЙДЕНА" in out


def test_missing_row_fails(tmp_path, capsys):
    rs = raws()
    _store(tmp_path, rs)
    newest = max(rs, key=lambda r: r["INSTANCE_DATE"])["TRANSACTION_NUMBER"]
    live = [r for r in rs if r["TRANSACTION_NUMBER"] != newest]            # the newest sale vanished
    checks = run(tmp_path, Api(live))
    miss = [c for c in checks if c.status == "missing"]
    assert [c.transaction_number for c in miss] == [newest]
    assert verify.main(["--n", "5", "--seed", "1"], Api(live), TODAY, tmp_path) == 1
    assert "СДЕЛКА НЕ НАЙДЕНА" in capsys.readouterr().out


def test_past_year_rows_are_not_verifiable_not_failures(tmp_path, capsys):
    old = [_raw(f"10-{i}-2025", f"2025-{1 + i:02d}-10T10:00:00") for i in range(6)]
    new = [_raw("11-1-2026", "2026-11-10T10:00:00"), _raw("11-2-2026", "2026-11-12T10:00:00")]
    _store(tmp_path, old + new)
    api = Api(new)                               # the API knows only the current year
    checks = verify.run(["burj_khalifa"], 6, TODAY, tmp_path, api, seed=3)
    assert sum(c.status == "past_year" for c in checks) == 6 and sum(c.status == "ok" for c in checks) == 2
    assert all(w[0].year == 2026 for w in api.calls)                       # never asked about 2025
    assert verify.main(["--n", "6", "--seed", "3"], api, TODAY, tmp_path) == 0
    out = capsys.readouterr().out
    assert "не проверяемо: API отдаёт только текущий год" in out


def test_all_past_year_is_exit_zero_with_note(tmp_path, capsys):
    _store(tmp_path, [_raw(f"10-{i}-2025", f"2025-{1 + i:02d}-10T10:00:00") for i in range(5)])
    api = Api([])
    assert verify.main(["--n", "5"], api, TODAY, tmp_path) == 0 and api.calls == []
    assert "ни одной сделки проверить не удалось" in capsys.readouterr().out


def test_api_failure_is_a_failure(tmp_path, capsys):
    _store(tmp_path, raws())

    def boom(a, b):
        raise fetch.DataGateError("down")
    assert verify.main(["--n", "2"], boom, TODAY, tmp_path) == 1
    assert "СВЕРКА НЕ ВЫПОЛНЕНА" in capsys.readouterr().err


def test_narrow_windows_and_unknown_building(tmp_path):
    rs = raws()
    _store(tmp_path, rs)
    api = Api(rs)
    run(tmp_path, api)
    assert all((b - a).days <= 2 * verify.WINDOW_DAYS for a, b in api.calls)
    assert verify.main(["--building", "nope"], api, TODAY, tmp_path) == 1
