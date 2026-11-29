"""A Title Deed has no bedroom count and the broker is never asked: DLD inference, listings, area only."""
import json
from datetime import date

import pytest

from appraiser import backtest, comps as comps_mod, config, extract, listings, pipeline, render
from appraiser.estimate import estimate_unit
from appraiser.models import SQFT_PER_SQM, UnitCard
from tests.test_comps import tx

AS_OF = date(2026, 11, 1)
INFERRED = "определено по площади: так в этом здании записаны сделки с такой же площадью"
AREA_ONLY = "число спален в документе не указано; аналоги подобраны по площади"


def card(area=100.0, bed=None, **kw):
    d = dict(building_key="burj_khalifa", building_raw="Burj Khalifa", unit_number="4506", floor=45, area_sqm=area,
             bedrooms=bed, property_type="apartment", doc_type="title_deed")
    d.update(kw)
    return UnitCard(**d)


def sales(n, area=100.0, bed=1, start=0, price=3_000_000, step=20_000, month=8):
    return [tx(start + i, date(2026, month, 1 + i % 20), area=area, bed=bed, price=price + i * step) for i in range(n)]


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "UNITS_DIR", tmp_path / "units")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "log")
    monkeypatch.setattr(config, "CALIBRATION_PATH", tmp_path / "none.json")
    monkeypatch.setattr(config, "LISTINGS_ENABLED", False)


# ------------------------------------------------------------------ inference from DLD

def test_dominant_label_is_used_and_disclosed():
    pool = sales(12)                                   # 12 one-bedroom sales of the same area
    assert comps_mod.infer_bedrooms(pool, 100.0, AS_OF)[:3] == (1, 12, 12)
    e = estimate_unit(card(), pool, AS_OF)
    assert e.status == "ok" and e.bedrooms_basis == "inferred" and e.unit.bedrooms == 1
    assert any("определено по площади" in n for n in e.notes)
    t = render.render_answer(e)
    assert f"• Спальни: 1 ({INFERRED})" in t and render.validate_answer(t, e) == []


def test_eighty_percent_is_enough_seventy_is_not():
    four_one = sales(8) + sales(2, bed=2, start=50)    # 80 %
    assert comps_mod.infer_bedrooms(four_one, 100.0, AS_OF)[0] == 1
    mixed = sales(7) + sales(3, bed=2, start=50)       # 70 %
    assert comps_mod.infer_bedrooms(mixed, 100.0, AS_OF) is None


def test_tight_tier_ambiguity_is_not_overruled_by_a_wider_tier():
    pool = sales(2, area=100.0) + sales(2, area=100.5, bed=2, start=10) + sales(30, area=104.0, start=20)
    assert comps_mod.infer_bedrooms(pool, 100.0, AS_OF) is None


def test_wider_tier_used_when_tight_tier_has_too_few():
    pool = sales(1, area=100.0) + sales(5, area=103.0, start=10)       # 1 within +-1.5 %, 6 within +-5 %
    assert comps_mod.infer_bedrooms(pool, 100.0, AS_OF)[0] == 1
    assert comps_mod.infer_bedrooms(sales(2), 100.0, AS_OF) is None   # two sales: no neighbours worth the name
    assert comps_mod.infer_bedrooms(sales(20, area=130.0), 100.0, AS_OF) is None


def test_inference_ignores_the_future_and_unknown_labels():
    pool = sales(2) + [tx(90, date(2026, 12, 1)), tx(91, date(2026, 8, 1), bed=None)]
    assert comps_mod.infer_bedrooms(pool, 100.0, AS_OF) is None


# ------------------------------------------------------------------ area only

def mixed_pool():
    # same area, two layouts: ambiguous, 12 + 12 sales; bedroom filter would leave 12
    return sales(12, bed=1) + sales(12, bed=2, start=100, price=3_400_000)


def test_ambiguous_area_estimates_on_area_alone():
    e = estimate_unit(card(), mixed_pool(), AS_OF)
    assert e.status == "ok" and e.bedrooms_basis == "area_only" and e.unit.bedrooms is None
    assert len(e.comps) == 24                           # no bedroom filter
    assert AREA_ONLY in e.notes
    t = render.render_answer(e)
    assert AREA_ONLY in t and "• Спальни: в документе не указано" in t
    assert render.validate_answer(t, e) == []
    for banned in ("Сколько спален", "число спален\n", "Укажите"):
        assert banned not in t


def test_area_only_keeps_the_ten_comps_rule_and_the_area_window():
    e = estimate_unit(card(), sales(5, bed=1) + sales(4, bed=2, start=100) + sales(30, area=130.0, start=200), AS_OF)
    assert e.status == "insufficient_data" and e.mid_aed is None and "минимум 10" in e.reasons[0]
    assert e.bedrooms_basis == "area_only"
    t = render.render_answer(e)
    assert render.validate_answer(t, e) == [] and "Середина" not in t


def test_documented_bedrooms_still_filter_and_nothing_is_inferred():
    e = estimate_unit(card(bed=2), mixed_pool(), AS_OF)
    assert e.bedrooms_basis == "document" and len(e.comps) == 12 and all(c.transaction.bedrooms == 2 for c in e.comps)
    assert "определено" not in render.render_answer(e)


def test_missing_or_implausible_area_is_still_rejected_but_bedrooms_are_not_a_reason():
    assert estimate_unit(card(area=None), sales(12), AS_OF).status == "rejected"
    e = estimate_unit(card(area=5000.0), sales(12), AS_OF)
    assert e.status == "rejected" and all("спален" not in r.lower().replace("числа спален", "") or "Площадь" in r for r in e.reasons)
    assert estimate_unit(card(), sales(12), AS_OF).status == "ok"


# ------------------------------------------------------------------ calibration of the variant used

def cal_with(**kw):
    base = {"n_ok": 50, "mdape_pct": 8.0, "in_range_pct": 50.0, "in_wide_pct": 70.0, "by_bedrooms": {}, "by_comp_count": {}}
    variant = {"n_ok": 21, "mdape_pct": 13.0, "in_range_pct": 40.0, "in_wide_pct": 60.0, "by_comp_count": {}}
    return {**base, "no_bedrooms": {"area_only": variant, **kw}}


def test_calibration_line_uses_the_variant_actually_used():
    c = cal_with()
    line = render.calibration_line(c, None, 20, "area_only")
    assert "по 21 прошлым" in line and "без числа спален" in line and "примерно на 13%" in line and "8%" not in line
    assert render.calibration_line(c, 1, 20, "inferred") is None          # no figures for that variant: none borrowed
    assert render.calibration_line(c, 1, 20, "listings") is None
    assert "по 50 прошлым" in render.calibration_line(c, 1, 20, "document")


def test_answer_without_calibration_for_the_variant_says_so():
    e = estimate_unit(card(), sales(12), AS_OF)       # inferred
    t = render.render_answer(e, calibration=cal_with())
    assert render.NO_CALIBRATION in t and "по 50 прошлым" not in t and "по 21 прошлым" not in t


# ------------------------------------------------------------------ end to end, fake LLM extractor

def deed_runner(*a):
    doc = {"doc_type": "title_deed", "building_name": "Burj Khalifa", "unit_number": "4506", "floor": None,
           "area_sqm": 100.0, "area_sqft": None, "bedrooms": None, "property_type": "apartment", "evidence": {}}
    return 0, json.dumps({"result": json.dumps(doc)}), ""


def run_deed(tmp_path, monkeypatch, data):
    f = tmp_path / "deed.pdf"
    f.write_bytes(b"x")
    monkeypatch.setattr(pipeline, "extract_unit_card", lambda p: extract.extract_unit_card(p, runner=deed_runner))
    monkeypatch.setattr(pipeline, "_load_data", lambda k: (data, {"fetched_at": "2026-11-20T00:00:00+00:00"}))
    monkeypatch.setattr(pipeline, "date", type("D", (date,), {"today": staticmethod(lambda: AS_OF)}))
    r = pipeline.process_document(f, 7)
    assert not f.exists()
    return r


def test_pipeline_deed_without_bedrooms_inferred(tmp_path, monkeypatch):
    r = run_deed(tmp_path, monkeypatch, sales(12))
    assert r.kind == "answer" and f"Спальни: 1 ({INFERRED})" in r.text and "Середина:" in r.text
    assert r.card.bedrooms == 1 and "Сколько спален" not in r.text
    assert render.validate_answer(r.text, r.estimate) == []
    assert '"bedrooms_basis": "inferred"' in (tmp_path / "log/estimates.jsonl").read_text()


def test_pipeline_deed_without_bedrooms_area_only(tmp_path, monkeypatch):
    r = run_deed(tmp_path, monkeypatch, mixed_pool())
    assert r.kind == "answer" and AREA_ONLY in r.text and r.estimate.bedrooms_basis == "area_only"
    assert r.card.bedrooms is None and render.validate_answer(r.text, r.estimate) == []


def test_pipeline_not_enough_data_is_an_answer_not_a_question(tmp_path, monkeypatch):
    r = run_deed(tmp_path, monkeypatch, sales(4))
    assert r.kind == "answer" and "Данных недостаточно" in r.text and "?" not in r.text


# ------------------------------------------------------------------ step 2: listings

@pytest.fixture
def listings_on(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)

AREA_SQFT = 100.0 * SQFT_PER_SQM


def L(beds, area_sqft=AREA_SQFT, n=0, src="propertyfinder", price=5_000_000):
    return {"bedrooms": beds, "area_sqft": area_sqft, "price_aed": price, "url": f"https://x/{beds}/{n}/{src}", "source": src}


def runner_for(items):
    return lambda cmd, prompt, timeout: (0, json.dumps({"result": json.dumps({"listings": items})}), "")


def test_listings_agree_choose_bedrooms(listings_on):
    got = listings.infer_bedrooms("burj_khalifa", 100.0, runner=runner_for(
        [L(2, n=1), L(2, n=2, area_sqft=AREA_SQFT * 1.02), L(1, area_sqft=AREA_SQFT * 1.2)]))
    assert got["bedrooms"] == 2 and got["source"] == "Property Finder"


def test_listings_decision_rules():
    ok = listings.clean_bedroom_items
    assert listings.decide_bedrooms(ok([L(2, n=1)]), 100.0) is None                                   # one listing
    assert listings.decide_bedrooms(ok([L(2, n=1), L(1, n=2)]), 100.0) is None                        # disagree
    assert listings.decide_bedrooms(ok([L(2, n=1), L(2, n=2, area_sqft=AREA_SQFT * 1.05)]), 100.0) is None   # outside +-3 %
    b, src, _ = listings.decide_bedrooms(ok([L(2, n=1), L(2, n=2, src="bayut")]), 100.0)
    assert (b, src) == (2, "Property Finder и Bayut")
    junk = [L(2, n=1), {**L(2, n=2), "url": "http://insecure"}, {**L(2, n=3), "bedrooms": "2"}, {**L(2, n=4), "source": "evil"},
            {**L(2, n=5), "bedrooms": True}, {**L(2, n=6), "area_sqft": 5}, "junk"]
    assert len(ok(junk)) == 1


def process(monkeypatch, data, fake_infer, fetch=None):
    monkeypatch.setattr(pipeline, "_load_data", lambda k: (data, {"fetched_at": "x"}))
    monkeypatch.setattr(pipeline, "date", type("D", (date,), {"today": staticmethod(lambda: AS_OF)}))
    monkeypatch.setattr(pipeline.listings_mod, "infer_bedrooms", fake_infer)
    monkeypatch.setattr(pipeline.listings_mod, "fetch_listings", fetch or (lambda k, b: None))
    return pipeline.process_card(card(), 7)


def test_dld_first_listings_not_even_called(monkeypatch, listings_on):
    calls = []
    r = process(monkeypatch, sales(12), lambda *a, **k: calls.append(a))
    assert r.kind == "answer" and r.estimate.bedrooms_basis == "inferred" and calls == []


def test_listings_decide_when_dld_is_ambiguous_and_prices_stay_out(monkeypatch, listings_on):
    items = clean = listings.clean_bedroom_items([L(2, n=1, price=99_000_000), L(2, n=2, price=88_000_000)])
    found = {"bedrooms": 2, "source": "Property Finder", "items": items}
    r = process(monkeypatch, mixed_pool(), lambda *a, **k: found)
    e = r.estimate
    assert e.bedrooms_basis == "listings" and e.unit.bedrooms == 2 and len(e.comps) == 12
    assert "Спальни: 2 (определено по объявлениям Property Finder для квартир такой же площади в этом здании)" in r.text
    assert "определено по площади" not in r.text and render.validate_answer(r.text, e) == []
    assert render.NO_CALIBRATION_LISTINGS in r.text
    # estimate is DLD-only: identical to one made from the sales alone with the same bedrooms
    ref = estimate_unit(card(bed=2), mixed_pool(), AS_OF)
    assert (e.low_aed, e.mid_aed, e.high_aed) == (ref.low_aed, ref.mid_aed, ref.high_aed) and e.mid_aed < 10_000_000
    assert "Сейчас в продаже" in r.text and "цены предложения" in r.text    # listing prices only in their own block
    assert r.card.bedrooms == 2


@pytest.mark.parametrize("fake", [lambda *a, **k: None, lambda *a, **k: (_ for _ in ()).throw(TimeoutError("t"))])
def test_listings_failure_falls_back_to_area_only(monkeypatch, listings_on, fake):
    r = process(monkeypatch, mixed_pool(), fake)
    assert r.kind == "answer" and r.estimate.bedrooms_basis == "area_only" and AREA_ONLY in r.text


def test_listings_not_asked_when_there_is_no_number_anyway(monkeypatch, listings_on):
    calls = []
    r = process(monkeypatch, sales(4), lambda *a, **k: calls.append(a))
    assert "Данных недостаточно" in r.text and calls == []


def test_listings_runner_timeout_and_garbage_are_none(monkeypatch, listings_on):
    def slow(*a):
        raise listings.llm.LLMTimeout("t")
    assert listings.infer_bedrooms("burj_khalifa", 100.0, runner=slow) is None
    assert listings.infer_bedrooms("burj_khalifa", 100.0, runner=lambda *a: (0, "not json", "")) is None
    assert listings.infer_bedrooms("burj_khalifa", 100.0, runner=lambda *a: (1, "", "x")) is None


# ------------------------------------------------------------------ backtest

def test_backtest_covers_both_variants_on_the_same_sales():
    data = [tx(i, date(2026, 1 + i // 4, 1 + (i % 4) * 5), price=3_000_000 + i * 20_000) for i in range(36)]
    nb = backtest.evaluate_no_bedrooms("burj_khalifa", data)
    assert nb["document"]["n_tested"] == nb["blind"]["n_tested"] == nb["forced_area_only"]["n_tested"] == 36
    assert nb["inferred"]["n_tested"] + nb["area_only"]["n_tested"] == nb["blind"]["n_tested"]
    assert nb["n_inferred_right"] == nb["n_inferred"] > 0
    cal = backtest.calibration_entry({"v2_layout_priority": {"all": nb["document"], "by_bedrooms": {}, "by_comp_count": nb["document"]["by_comp_count"]}},
                                     {}, nb)
    assert "inferred" in cal["no_bedrooms"]
    md = backtest.render_doc([("burj_khalifa", {m: {"all": nb["document"], "by_bedrooms": {}, "by_comp_count": nb["document"]["by_comp_count"]}
                                                 for m in ("v1_median_iqr", "v2_layout_priority", "v3_time_adjusted", "v1_p20_p80")},
                               "v1_median_iqr", "why", {}, nb)], 36)
    assert "Документ без числа спален" in md and "принудительно" in md


def test_backtest_does_not_leak_into_the_no_bedrooms_variants(monkeypatch):
    seen = []
    orig = backtest.est.estimate_unit

    def spy(unit, transactions, as_of, *a, **k):
        assert all(t.date < as_of for t in transactions)
        seen.append(unit.bedrooms)
        return orig(unit, transactions, as_of, *a, **k)
    monkeypatch.setattr(backtest.est, "estimate_unit", spy)
    data = [tx(i, date(2026, 1 + i // 4, 1 + (i % 4) * 5)) for i in range(20)]
    backtest.run_method("burj_khalifa", data, "v1_median_iqr", 36, variant="blind")
    assert seen and set(seen) == {None}
