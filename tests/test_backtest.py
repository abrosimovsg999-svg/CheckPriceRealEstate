from datetime import date

from appraiser import backtest, estimate
from tests.test_comps import tx


def data():
    return [tx(i, date(2026, 1 + i // 4, 1 + (i % 4) * 5), price=3_000_000 + i * 20_000) for i in range(36)]


def test_no_leakage(monkeypatch):
    seen = []
    orig = estimate.estimate_unit

    def spy(unit, transactions, as_of, meta=None, method="x"):
        assert all(t.date < as_of for t in transactions), "future/same-day data leaked"
        seen.append(len(transactions))
        return orig(unit, transactions, as_of, meta, method=method)

    monkeypatch.setattr(backtest.est, "estimate_unit", spy)
    res = backtest.run_method("burj_khalifa", data(), "v1_median_iqr", 36)
    assert seen and len(res) == 36


def test_future_price_change_does_not_affect_past_estimate():
    d = data()
    base = backtest.run_method("burj_khalifa", d, "v1_median_iqr", 36)
    d2 = d[:-1] + [tx(999, date(2026, 12, 20), price=9_000_000)]
    alt = backtest.run_method("burj_khalifa", d2, "v1_median_iqr", 36)
    assert base[10]["mid"] == alt[10]["mid"] and base[10]["status"] == alt[10]["status"]


def test_first_sales_insufficient_and_summary():
    res = backtest.run_method("burj_khalifa", data(), "v1_median_iqr", 36)
    assert all(r["status"] == "insufficient_data" for r in res[:5]) and res[-1]["status"] == "ok"
    s = backtest.summarise(res)
    assert s["n_tested"] == 36 and 0 < s["insufficient_pct"] < 100 and s["mdape_pct"] >= 0


def test_recommend_prefers_simple_unless_clear_gain():
    mk = lambda md, ir: {"all": {"mdape_pct": md, "in_range_pct": ir}}
    assert backtest.recommend({"v1_median_iqr": mk(10, 50), "v2_layout_priority": mk(9, 50)})[0] == "v1_median_iqr"
    assert backtest.recommend({"v1_median_iqr": mk(10, 50), "v2_layout_priority": mk(8, 50)})[0] == "v2_layout_priority"
    assert backtest.recommend({"v1_median_iqr": mk(10, 50), "v2_layout_priority": mk(8, 40)})[0] == "v1_median_iqr"


def test_shipped_calibration_matches_what_the_answer_says():
    """calibration.json (written by `backtest --write`, keyed by building) -> the sentence in the answer, end to end."""
    import json
    from pathlib import Path
    from appraiser import buildings
    from appraiser.render import calibration_line
    cal_all = json.loads((Path(__file__).parents[1] / "data" / "calibration.json").read_text(encoding="utf-8"))
    assert cal_all and set(cal_all) <= set(buildings.BUILDINGS), "calibration.json must be keyed by registry building"
    for key, cal in cal_all.items():
        assert cal["method"] == estimate.DEFAULT_METHOD
        assert cal["wide_quantiles"] == [10, 90] and cal["n_ok"] <= cal["n_tested"]
        assert cal["in_wide_pct"] >= cal["in_range_pct"]
        assert set(cal["by_comp_count"]) == {f"lt{estimate.FEW_COMPS}", f"ge{estimate.FEW_COMPS}"}
        for beds, g in cal["by_bedrooms"].items():
            line = calibration_line(cal, int(beds))
            src = g if g["n_ok"] >= 20 else cal
            assert f"по {src['n_ok']} прошлым" in line
            assert f"в {round(src['in_range_pct'])}% случаев" in line and f"в {round(src['in_wide_pct'])}%" in line
            assert f"примерно на {round(src['mdape_pct'])}%" in line


def test_summary_counts_wide_range_and_comp_groups():
    from appraiser.backtest import by_comp_count, summarise
    res = [{"status": "ok", "bedrooms": 1, "actual": 100.0, "low": 95, "mid": 100, "high": 105, "wide_low": 90, "wide_high": 110, "n_comps": 16},
           {"status": "ok", "bedrooms": 1, "actual": 108.0, "low": 95, "mid": 100, "high": 105, "wide_low": 90, "wide_high": 110, "n_comps": 11},
           {"status": "ok", "bedrooms": 1, "actual": 150.0, "low": 95, "mid": 100, "high": 105, "wide_low": 90, "wide_high": 110, "n_comps": 11},
           {"status": "insufficient_data", "bedrooms": 1, "actual": 1.0, "low": None, "mid": None, "high": None, "wide_low": None, "wide_high": None, "n_comps": 0}]
    s = summarise(res)
    assert s["n_tested"] == 4 and s["n_ok"] == 3 and s["in_range_pct"] == 33.3 and s["in_wide_pct"] == 66.7
    assert s["median_wide_width_pct"] == 20.0
    g = by_comp_count(res)
    assert g["lt15"]["n_ok"] == 2 and g["ge15"]["n_ok"] == 1 and g["lt15"]["in_wide_pct"] == 50.0
