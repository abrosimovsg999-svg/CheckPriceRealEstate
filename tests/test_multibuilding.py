"""Several buildings: one pull for all, per-building gate, no confusion between buildings, per-building calibration."""
import json
from datetime import date

import pytest

from appraiser import buildings, config, pipeline, render
from appraiser.buildings import resolve_building
from appraiser.dld import fetch
from appraiser.dld.store import load_transactions
from appraiser.models import UnitCard
from tests.test_dld_fetch import _raw
from tests.test_estimate import AS_OF

T = "terraces_marasi_drive"


def _terr(n, when, price=2_000_000, area=100.0, rooms="1 B/R", **kw):
    d = dict(AREA_EN="BUSINESS BAY", PROJECT_EN="TERRACES MARASI DRIVE", PARCEL_ID=3450661)
    d.update(kw)
    return _raw(n, when, price, area, rooms, **d)


# ---------------------------------------------------------------- identity

@pytest.mark.parametrize("raw", [
    "THE TERRACES, MARASI DRIVE", "The Terraces Marasi Drive", "Terraces Marasi Drive", "terraces - marasi drive",
    "The Terraces, Marasi Drive, Business Bay, Dubai", "تيراسيس مراسي درايف", "ذا تيراسيس مراسي درايف", "The Terraces, Marasi Drive (Business Bay)",
])
def test_terraces_is_recognised(raw):
    assert resolve_building(raw) == T


@pytest.mark.parametrize("raw", [
    # similarly named / neighbouring projects must never get this building's prices
    "The Terraces", "Terraces", "Rove Home Marasi Drive", "Marasi Drive", "Marasi Riverside", "Marasi Bay",
    "The Residences Marasi Drive", "The Terraces - Sobha Hartland", "Wilton Terraces", "Lake Terrace",
    "Oxford Terraces 2", "Binghatti Skyterraces", "Terraces Marasi Drive Tower B", "Business Bay", "Marasi Drive, Business Bay",
])
def test_other_business_bay_and_marasi_projects_are_not_terraces(raw):
    assert resolve_building(raw) is None


@pytest.mark.parametrize("raw", ["Burj Khalifa, Business Bay", "Terraces Marasi Drive - Burj Khalifa", "Burj Khalifa Terraces"])
def test_the_two_buildings_never_mix(raw):
    assert resolve_building(raw) is None


def test_row_matchers_are_disjoint_and_exact():
    terr = dict(AREA_EN="BUSINESS BAY", PROJECT_EN="TERRACES MARASI DRIVE", PARCEL_ID=3450661)
    assert buildings.row_matches(T, **{k.lower(): v for k, v in terr.items()}) is True
    assert not buildings.row_matches("burj_khalifa", terr["AREA_EN"], terr["PROJECT_EN"], terr["PARCEL_ID"])
    for area, proj, parcel in [("BUSINESS BAY", "Rove Home Marasi Drive", 3450643), ("SOBHA HEARTLAND", "The Terraces", None),
                               ("BUSINESS BAY", "TERRACES MARASI DRIVE X", 3450999), ("JUMEIRAH LAKES TOWERS", "LAKE TERRACE", 3930956),
                               ("DOWNTOWN DUBAI", "TERRACES MARASI DRIVE", 3450661)]:
        assert not buildings.row_matches(T, area, proj, parcel)
    # a row may never belong to two buildings
    for k1 in buildings.BUILDINGS:
        for k2 in buildings.BUILDINGS:
            if k1 != k2:
                d1 = buildings.BUILDINGS[k1]["dld"]
                assert not (set(d1["parcel_ids"]) & set(buildings.BUILDINGS[k2]["dld"]["parcel_ids"]))
                assert not (set(d1["project_names"]) & set(buildings.BUILDINGS[k2]["dld"]["project_names"]))


def test_registry_entries_are_complete():
    for k, b in buildings.BUILDINGS.items():
        assert b["name_ru"] and b["name_en"] and b["aliases"] and b["dld"]["area_en"]
        assert b["dld"]["parcel_ids"] or b["dld"]["project_names"]
        lo, hi = b["ppsf_bounds"]
        assert 0 < lo < hi
        assert b["floors"][0] >= 1
        assert resolve_building(b["name_en"]) == k and resolve_building(b["name_ru"]) == k


# ---------------------------------------------------------------- one pull, per-building gate

class Api:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def __call__(self, d1, d2):
        self.calls.append((d1, d2))
        return [r for r in self.rows if d1.isoformat() <= r["INSTANCE_DATE"][:10] <= d2.isoformat()]


def _rows():
    return ([_raw(f"11-{i}-2026", f"2026-{9 + i % 3:02d}-10T10:00:00", 3_000_000 + i * 1000) for i in range(6)]
            + [_terr(f"22-{i}-2026", f"2026-{10 + i % 2:02d}-12T10:00:00", 2_000_000 + i * 1000) for i in range(5)]
            + [_terr("33-1-2026", "2026-05-12T10:00:00", AREA_EN="BUSINESS BAY", PROJECT_EN="Rove Home Marasi Drive", PARCEL_ID=3450643)])


def test_all_buildings_come_from_one_pull(tmp_path):
    api = Api(_rows())
    metas, errors = fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), tmp_path, api, workers=1, log=lambda *_: None)
    assert not errors and metas["burj_khalifa"]["row_count"] == 6 and metas[T]["row_count"] == 5
    windows = fetch.month_windows(date(2026, 1, 1), date(2026, 11, 29), fetch.OVERLAP_DAYS)
    assert api.calls == windows                                  # each window asked ONCE, not once per building
    assert {t.building_key for t in load_transactions(T, tmp_path)} == {T}
    assert not any(t.project_en == "Rove Home Marasi Drive" for t in load_transactions(T, tmp_path))


def test_second_run_is_incremental_per_building(tmp_path):
    api = Api(_rows())
    kw = dict(data_dir=tmp_path, fetcher=api, workers=1, log=lambda *_: None)
    fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), **kw)
    api.calls.clear()
    fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 30), **kw)
    assert len(api.calls) <= 4                                   # both files exist -> only the tail is re-pulled


def test_one_failing_building_does_not_block_or_corrupt_the_other(tmp_path):
    api = Api(_rows())
    kw = dict(data_dir=tmp_path, fetcher=api, workers=1, log=lambda *_: None)
    fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), **kw)
    before = (tmp_path / f"{T}.csv").read_text()
    # next run: the Terraces rows vanish from the API (1 January-style empty answer is fine, a pull that shrinks is not):
    api.rows = [r for r in api.rows if r["PARCEL_ID"] != 3450661] + [_raw("11-77-2026", "2026-11-20T10:00:00")]
    metas, errors = fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), **kw)
    # nothing is ever dropped: the Terraces file simply keeps its rows (no new ones), Burj gains one
    assert not errors and metas["burj_khalifa"]["row_count"] == 7 and (tmp_path / f"{T}.csv").read_text() == before
    # a registry error is a gate failure: a row claimed by two buildings stops the run
    api.rows = _rows()
    fake = {"project_names": ["TERRACES MARASI DRIVE"], "parcel_ids": [], "area_en": ["BUSINESS BAY"], "area_id": None}
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(buildings.BUILDINGS["burj_khalifa"], "dld", fake)
        with pytest.raises(fetch.DataGateError):
            fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), **kw)


def test_new_building_in_registry_gets_a_full_year_while_old_ones_stay_incremental(tmp_path):
    api = Api(_rows())
    kw = dict(data_dir=tmp_path, fetcher=api, workers=1, log=lambda *_: None)
    fetch.run_many(["burj_khalifa"], 60, date(2026, 11, 29), **kw)
    api.calls.clear()
    metas, _ = fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 11, 29), **kw)
    assert api.calls[0][0] <= date(2026, 1, 1) and metas[T]["row_count"] == 5 and metas["burj_khalifa"]["row_count"] == 6


def test_year_rollover_applies_to_every_building(tmp_path):
    rows = _rows()
    api = Api(rows)
    kw = dict(data_dir=tmp_path, fetcher=api, workers=1, log=lambda *_: None)
    fetch.run_many(list(buildings.BUILDINGS), 60, date(2026, 12, 31), **kw)
    before = {k: (tmp_path / f"{k}.csv").read_text() for k in buildings.BUILDINGS}
    api.rows = []                                                # 2027: the API serves only 2027, nothing yet
    metas, errors = fetch.run_many(list(buildings.BUILDINGS), 60, date(2027, 1, 1), **kw)
    assert not errors and all((tmp_path / f"{k}.csv").read_text() == before[k] for k in buildings.BUILDINGS)


def test_cli_default_is_all_buildings(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(fetch, "run_many", lambda keys, *a, **k: (seen.update(keys=list(keys)), ({}, {}))[1])
    assert fetch.main([]) == 0 and seen["keys"] == list(buildings.BUILDINGS)
    assert fetch.main(["--building", T]) == 0 and seen["keys"] == [T]
    monkeypatch.setattr(fetch, "run_many", lambda *a, **k: ({}, {T: "boom"}))
    assert fetch.main([]) == 1


# ---------------------------------------------------------------- comp pool is a registry setting

def _tx(proc, offplan, key="burj_khalifa"):
    from tests.test_comps import tx
    return tx(1, date(2026, 6, 1), proc=proc, is_offplan=offplan, building_key=key)


def test_default_pool_excludes_developer_sales_and_a_building_can_opt_in(monkeypatch):
    from appraiser.comps import is_eligible_sale
    assert not is_eligible_sale(_tx("Sell - Pre registration", True), "burj_khalifa")
    assert not is_eligible_sale(_tx("Sell - Pre registration", False), "burj_khalifa")
    assert is_eligible_sale(_tx("Sale", False), "burj_khalifa")
    monkeypatch.setitem(buildings.BUILDINGS["burj_khalifa"], "comp_pool", {
        "procedures": ("sale", "delayed sell", "sell - pre registration"), "include_offplan": True,
        "method_note": "В расчёт входят цены первичных продаж застройщика, а не перепродажи."})
    assert is_eligible_sale(_tx("Sell - Pre registration", True), "burj_khalifa")
    assert not is_eligible_sale(_tx("Gift", False), "burj_khalifa")
    assert not is_eligible_sale(_tx("Sell Development", True), "burj_khalifa")
    assert not is_eligible_sale(_tx("Sell - Pre registration", True), T)   # the setting is per building


def test_opted_in_developer_sales_must_be_disclosed_in_the_answer(monkeypatch):
    from tests.test_render import ok
    note = "В расчёт входят цены первичных продаж застройщика, а не перепродажи."
    e = ok()
    assert note not in render.render_answer(e)
    monkeypatch.setitem(buildings.BUILDINGS["burj_khalifa"], "comp_pool", {"method_note": note})
    t = render.render_answer(e)
    assert note in t and render.validate_answer(t, e) == []
    assert any("пометки о составе сделок" in p for p in render.validate_answer(t.replace(note, ""), e))


# ---------------------------------------------------------------- calibration per building

CAL_B = {"method": "v2_layout_priority", "n_tested": 80, "n_ok": 60, "mdape_pct": 9.0, "in_range_pct": 50.0,
         "in_wide_pct": 75.0, "by_bedrooms": {}, "by_comp_count": {}}


def test_pipeline_reads_the_buildings_own_calibration(tmp_path, monkeypatch):
    p = tmp_path / "cal.json"
    p.write_text(json.dumps({"burj_khalifa": CAL_B}))
    monkeypatch.setattr(config, "CALIBRATION_PATH", p)
    assert pipeline._calibration("burj_khalifa")["n_ok"] == 60
    assert pipeline._calibration(T) is None and pipeline._calibration(None) is None
    p.write_text("not json")
    assert pipeline._calibration("burj_khalifa") is None
    p.write_text(json.dumps(CAL_B))                      # an old flat file must never be taken for a building's figures
    assert pipeline._calibration("burj_khalifa") is None


def test_building_without_calibration_gets_an_honest_sentence_not_another_buildings_figures():
    from tests.test_render import comps, ok
    e = ok(comps=comps(16))
    t = render.render_answer(e, calibration=None)
    assert render.NO_CALIBRATION in t and "Проверка метода по" not in t and render.validate_answer(t, e) == []
    t2 = render.render_answer(e, calibration=CAL_B)
    assert render.NO_CALIBRATION not in t2 and "Проверка метода по 60 прошлым" in t2


def test_backtest_writes_calibration_per_building_and_skips_empty_ones(tmp_path, monkeypatch):
    from appraiser import backtest
    from tests.test_backtest import data
    few = [t for t in data()][:5]
    store = {"burj_khalifa": data(), T: few}
    monkeypatch.setattr(backtest, "load_transactions", lambda k: store.get(k, []))
    monkeypatch.setattr(backtest, "load_meta", lambda k: {"min_date": "2026-01-01", "max_date": "2026-11-01", "row_count": len(store.get(k, []))})
    monkeypatch.setattr(backtest, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    assert backtest.main(["--write"]) == 0
    cal = json.loads((tmp_path / "data" / "calibration.json").read_text())
    assert list(cal) == ["burj_khalifa"] and cal["burj_khalifa"]["method"] == "v2_layout_priority"
    doc = (tmp_path / "docs" / "BACKTEST.md").read_text()
    assert "## Почему минимум аналогов — 10" in doc and f"(`{T}`)" in doc and "(`burj_khalifa`)" in doc
    with pytest.raises(SystemExit):
        backtest.main(["--write", "--building", T])


# ---------------------------------------------------------------- the second building end to end

def test_terraces_unit_answers_from_its_own_data_only():
    from appraiser.estimate import estimate_unit
    from tests.test_comps import tx
    pool = [tx(i, date(2026, 8, 1), area=93.0, price=2_000_000 + i * 10_000, building_key=T, project_en="TERRACES MARASI DRIVE")
            for i in range(10)]
    burj = [tx(100 + i, date(2026, 8, 1), area=93.0, price=3_000_000) for i in range(30)]
    card = UnitCard(T, "THE TERRACES, MARASI DRIVE", "708", None, 93.0, 1, "apartment", "manual")
    e = estimate_unit(card, pool + burj, AS_OF)
    assert e.status == "ok" and len(e.comps) == 10 and e.mid_aed < 2_500_000     # Burj Khalifa rows never leak in
    assert estimate_unit(card, pool[:9] + burj, AS_OF).status == "insufficient_data"
