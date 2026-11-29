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
