import csv, json
from datetime import date
from pathlib import Path

import pytest

from appraiser.dld import fetch
from appraiser.dld.store import load_meta, load_transactions, parse_bedrooms

FIX = json.loads((Path(__file__).parent / "fixtures" / "dld_rows.json").read_text())


@pytest.mark.parametrize("raw,exp", [("Studio", 0), ("1 B/R", 1), ("2 B/R", 2), ("5 B/R", 5),
                                      ("PENTHOUSE", None), ("", None), (None, None), ("Office", None)])
def test_bedrooms(raw, exp):
    assert parse_bedrooms(raw) == exp


def test_select_matches_parcel_or_project_and_area():
    rows = fetch.select_building_rows(FIX, "burj_khalifa")
    ids = {r["transaction_number"] for r in rows}
    assert ids == {"101-1-2026", "101-2-2026"}   # null project by parcel; other parcel/other area excluded
    assert next(r for r in rows if r["transaction_number"] == "101-2-2026")["bedrooms"] == 0


def test_validate_schema_rejects_missing_field():
    bad = [{k: v for k, v in FIX[0].items() if k != "TRANS_VALUE"}]
    with pytest.raises(fetch.DataGateError):
        fetch.validate_rows(bad)


def test_merge_dedupes_and_newer_wins():
    a = fetch.select_building_rows(FIX, "burj_khalifa")
    old = fetch.merge({}, a)
    changed = dict(a[0], price_aed="3100000")
    m = fetch.merge(old, [changed])
    assert len(m) == 2 and m[a[0]["transaction_number"]]["price_aed"] == "3100000"


def test_write_and_gate(tmp_path):
    rows = fetch.merge({}, fetch.select_building_rows(FIX, "burj_khalifa"))
    meta = fetch.write_dataset("burj_khalifa", rows, 0, tmp_path)
    assert meta["row_count"] == 2 and meta["min_date"] == "2026-11-03"
    tx = load_transactions("burj_khalifa", tmp_path)
    assert len(tx) == 2 and tx[0].area_sqm == 101.82 and load_meta("burj_khalifa", tmp_path)["row_count"] == 2
    before = (tmp_path / "burj_khalifa.csv").read_text()
    shrunk = dict(list(rows.items())[:1])
    with pytest.raises(fetch.DataGateError):
        fetch.write_dataset("burj_khalifa", shrunk, 2, tmp_path)
    assert (tmp_path / "burj_khalifa.csv").read_text() == before
    assert not list(tmp_path.glob("*.tmp"))


def test_run_incremental_with_fake_fetcher(tmp_path):
    calls = []

    def fake(d1, d2):
        calls.append((d1, d2))
        return [r for r in FIX if d1.isoformat() <= r["INSTANCE_DATE"][:10] <= d2.isoformat()]

    m = fetch.run("burj_khalifa", 1, today=date(2026, 11, 28), data_dir=tmp_path, fetcher=fake, workers=1, log=lambda *_: None)
    assert m["row_count"] == 2
    m2 = fetch.run("burj_khalifa", 1, today=date(2026, 11, 29), data_dir=tmp_path, fetcher=fake, workers=1, log=lambda *_: None)
    assert m2["row_count"] == 2


def test_run_refuses_empty_result(tmp_path):
    with pytest.raises(fetch.DataGateError):
        fetch.run("burj_khalifa", 1, today=date(2026, 11, 28), data_dir=tmp_path, fetcher=lambda a, b: [], workers=1, log=lambda *_: None)


def test_month_windows():
    w = fetch.month_windows(date(2026, 1, 15), date(2026, 3, 2))
    assert w == [(date(2026, 1, 15), date(2026, 1, 31)), (date(2026, 2, 1), date(2026, 2, 28)), (date(2026, 3, 1), date(2026, 3, 2))]


# ---------------------------------------------------------------- API quirks and the turn of the year

def _raw(n, when, price=3_000_000, area=101.82, rooms="1 B/R", **kw):
    r = dict(FIX[0], TRANSACTION_NUMBER=n, INSTANCE_DATE=when, TRANS_VALUE=price, ACTUAL_AREA=area,
             PROCEDURE_AREA=area, ROOMS_EN=rooms, AREA_EN="BURJ KHALIFA", PROJECT_EN="BURJ KHALIFA TOWERS",
             PARCEL_ID=3450829, PROCEDURE_EN="Sale", PROP_TYPE_EN="Unit", PROP_SB_TYPE_EN="Flat", IS_OFFPLAN=0, USAGE_ID=1)
    r.update(kw)
    return r


class FakeDLD:
    """Behaves like the live endpoint (checked 2026-11-29): serves only the calendar year of `today`,
    and a window that starts on a Saturday/Sunday loses everything registered before that day 15:15."""

    def __init__(self, rows):
        self.rows, self.today, self.calls = rows, None, []

    def __call__(self, d1, d2):
        self.calls.append((d1, d2))
        lo = f"{d1.isoformat()}T15:15:00" if d1.weekday() >= 5 else f"{d1.isoformat()}T00:00:00"
        return [r for r in self.rows
                if r["INSTANCE_DATE"][:4] == str(self.today.year) and lo <= r["INSTANCE_DATE"] <= f"{d2.isoformat()}T23:59:59"]


def _run(api, today, tmp_path, **kw):
    api.today = today
    return fetch.run("burj_khalifa", 60, today=today, data_dir=tmp_path, fetcher=api, workers=1, log=lambda *_: None, **kw)


def test_window_starting_on_weekend_does_not_lose_rows(tmp_path):
    # live case: sale 11-23852-2026 registered Fri 2026-07-31 18:43 was missing from the August window
    # (1 August 2026 is a Saturday) and from the July one. Overlapping windows must pick it up.
    api = FakeDLD([_raw("11-23852-2026", "2026-08-01T09:00:00", 2_275_740, 105.26),
                   _raw("11-1-2026", "2026-03-10T10:00:00")])
    m = _run(api, date(2026, 11, 29), tmp_path)
    assert m["row_count"] == 2
    assert all(b >= a for a, b in api.calls)
    aug = next(c for c in api.calls if c[1] == date(2026, 8, 31))
    assert aug[0] == date(2026, 7, 25)                                   # 7 days of overlap
    assert fetch.month_windows(date(2026, 1, 15), date(2026, 2, 10), 7)[1] == (date(2026, 1, 25), date(2026, 2, 10))


def test_incomplete_window_fails_the_gate():
    page = [dict(FIX[0], TOTAL=5)] * 3            # API says 5 rows exist, only 3 arrive
    with pytest.raises(fetch.DataGateError):
        fetch.fetch_window(date(2026, 1, 1), date(2026, 1, 31), pace=0, post=lambda body: page)
    ok = [dict(FIX[0], TOTAL=3)] * 3
    assert len(fetch.fetch_window(date(2026, 1, 1), date(2026, 1, 31), pace=0, post=lambda body: ok)) == 3


def test_year_rollover_keeps_history_and_bot_keeps_working(tmp_path):
    from appraiser.estimate import estimate_unit
    from appraiser.models import UnitCard
    rows = [_raw(f"11-{i}-2026", f"2026-{1 + i % 12:02d}-{5 + i % 20:02d}T10:00:00", 2_800_000 + i * 20_000) for i in range(30)]
    rows.append(_raw("11-999-2026", "2026-12-30T10:00:00", 3_050_000))
    api = FakeDLD(rows)
    assert _run(api, date(2026, 12, 20), tmp_path)["row_count"] == 30          # first, full pull
    assert _run(api, date(2026, 12, 31), tmp_path)["row_count"] == 31          # the late-December sale arrives
    before = load_transactions("burj_khalifa", tmp_path)

    # 1 January 2027: the API now serves 2027 only -> every window comes back empty
    api.calls.clear()
    m = _run(api, date(2027, 1, 1), tmp_path)                                   # must not raise DataGateError
    assert m["row_count"] == 31 and m["min_date"] == "2026-01-05" and m["max_date"] == "2026-12-30"
    assert load_transactions("burj_khalifa", tmp_path) == before               # nothing lost, nothing changed
    assert len(api.calls) <= 4                                                 # incremental, not a 60-month pull

    # a few weekly runs with nothing new, then the first 2027 sales appear
    for d in (date(2027, 1, 8), date(2027, 1, 15)):
        assert _run(api, d, tmp_path)["row_count"] == 31
    api.rows = rows + [_raw("11-5-2027", "2027-01-18T11:00:00", 3_100_000), _raw("11-9-2027", "2027-02-02T11:00:00", 3_150_000)]
    assert _run(api, date(2027, 1, 22), tmp_path)["row_count"] == 32
    m = _run(api, date(2027, 2, 5), tmp_path)
    assert m["row_count"] == 33 and m["min_date"] == "2026-01-05" and m["max_date"] == "2027-02-02"
    # even an explicit full pull in the new year cannot shrink the file
    assert _run(api, date(2027, 2, 12), tmp_path, full=True)["row_count"] == 33
    tx = load_transactions("burj_khalifa", tmp_path)
    assert {t.transaction_number for t in before} <= {t.transaction_number for t in tx}

    # the bot answers across the turn of the year from the stored history (12-month window back into 2026)
    card = UnitCard("burj_khalifa", "Burj Khalifa", None, None, 101.82, 1, "apartment", "manual")
    for as_of in (date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 20), date(2027, 2, 5)):
        e = estimate_unit(card, tx, as_of, load_meta("burj_khalifa", tmp_path))
        assert e.status == "ok" and len(e.comps) >= 20 and e.period_from.year == as_of.year - 1
        assert all(c.transaction.date <= as_of for c in e.comps)


def test_stored_rows_can_never_disappear(tmp_path):
    rows = fetch.merge({}, fetch.select_building_rows(FIX, "burj_khalifa"))
    fetch.write_dataset("burj_khalifa", rows, 0, tmp_path)
    before = (tmp_path / "burj_khalifa.csv").read_text()
    swapped = {("x" + k): v for k, v in rows.items()}          # same count, different transactions
    with pytest.raises(fetch.DataGateError):
        fetch.write_dataset("burj_khalifa", swapped, len(rows), tmp_path, required_ids=rows.keys())
    assert (tmp_path / "burj_khalifa.csv").read_text() == before


def test_merge_from_backup_restores_rows_git_pull_replaced(tmp_path):
    api = FakeDLD([_raw("11-1-2026", "2026-03-10T10:00:00"), _raw("11-2-2026", "2026-04-10T10:00:00")])
    _run(api, date(2026, 11, 29), tmp_path)
    backup = tmp_path / "backup.csv"
    backup.write_text((tmp_path / "burj_khalifa.csv").read_text())
    fetched = load_meta("burj_khalifa", tmp_path)["fetched_at"]
    # the repository version that replaced the server file knows a different set of rows
    other = tmp_path / "repo"
    api2 = FakeDLD([_raw("11-2-2026", "2026-04-10T10:00:00"), _raw("11-3-2026", "2026-05-10T10:00:00")])
    api2.today = date(2026, 11, 29)
    fetch.run("burj_khalifa", 60, today=date(2026, 11, 29), data_dir=other, fetcher=api2, workers=1, log=lambda *_: None)
    (tmp_path / "burj_khalifa.csv").write_text((other / "burj_khalifa.csv").read_text())
    m = fetch.merge_from("burj_khalifa", backup, tmp_path, log=lambda *_: None)
    assert m["row_count"] == 3 and m["fetched_at"] == fetched
    assert {t.transaction_number for t in load_transactions("burj_khalifa", tmp_path)} == {"11-1-2026", "11-2-2026", "11-3-2026"}
