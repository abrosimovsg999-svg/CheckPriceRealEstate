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
