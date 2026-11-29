from datetime import date

import pytest

from appraiser.estimate import estimate_unit
from appraiser.models import SQFT_PER_SQM
from tests.test_comps import tx, unit

AS_OF = date(2026, 11, 1)


def pool(n, d=date(2026, 8, 1), base=3_000_000, step=100_000):
    return [tx(i, d, price=base + i * step) for i in range(n)]


def test_ten_comps_ok_and_hand_computed():
    # prices 3.00..3.18M (step 20k) on 100 m2 -> median = 3.09M
    t = pool(10, step=20_000)
    e = estimate_unit(unit(), t, AS_OF, method="v1_median_iqr")
    assert e.status == "ok" and e.method == "v1_median_iqr" and len(e.comps) == 10
    assert e.mid_aed == pytest.approx(3_090_000)
    # P25/P75 = 3.045M/3.135M are within 5 % of the middle -> the core range is floored at +-5 %
    assert e.low_aed == pytest.approx(3_090_000 * 0.95) and e.high_aed == pytest.approx(3_090_000 * 1.05)
    # P10/P90 = 3.018M/3.162M are within 10 % -> the possible range is floored at +-10 %
    assert e.wide_low_aed == pytest.approx(3_090_000 * 0.90) and e.wide_high_aed == pytest.approx(3_090_000 * 1.10)
    assert e.wide_low_aed <= e.low_aed <= e.mid_aed <= e.high_aed <= e.wide_high_aed
    assert e.confidence == "C" and any("Мало аналогов (10, меньше 15" in w for w in e.warnings)   # < 15 comps
    assert e.ppsf_mid == pytest.approx(3_090_000 / (100 * SQFT_PER_SQM))
    assert not e.period_widened and e.period_months == 12


def test_min_comps_is_ten():
    from appraiser.comps import MIN_COMPS
    assert MIN_COMPS == 10


def test_nine_comps_insufficient_no_numbers():
    e = estimate_unit(unit(), pool(9), AS_OF)
    assert e.status == "insufficient_data"
    assert e.mid_aed is None and e.low_aed is None and e.high_aed is None and not e.comps
    assert "9" in e.reasons[0] and "минимум 10" in e.reasons[0]
    assert estimate_unit(unit(), pool(10), AS_OF).status == "ok"


def test_widening_12_to_24():
    t = pool(6, date(2026, 8, 1)) + [tx(10 + i, date(2025, 2, 1), price=3_000_000 + i * 50_000) for i in range(4)]
    e = estimate_unit(unit(), t, AS_OF, method="v1_median_iqr")
    assert e.status == "ok" and e.period_widened and e.period_months == 24 and len(e.comps) == 10
    # 9 in 24 months -> still insufficient; 10 within the first 12 months -> no widening
    assert estimate_unit(unit(), t[:-1], AS_OF).status == "insufficient_data"
    assert not estimate_unit(unit(), pool(10), AS_OF).period_widened
    t2 = pool(6, date(2026, 8, 1)) + [tx(10 + i, date(2024, 1, 1)) for i in range(6)]   # too old
    assert estimate_unit(unit(), t2, AS_OF).status == "insufficient_data"


def test_future_and_other_bedrooms_ignored():
    t = pool(9) + [tx(99, date(2026, 12, 1)), tx(98, date(2026, 8, 1), bed=2)]
    assert estimate_unit(unit(), t, AS_OF).status == "insufficient_data"
    assert estimate_unit(unit(), t + [tx(97, AS_OF)], AS_OF).status == "ok"   # on as_of counts


@pytest.mark.parametrize("u", [
    unit(area=None), unit(area=5000), unit(area=10), unit(area=10, bed=None), unit(area=5000, bed=None),
    pytest.param(None, marks=pytest.mark.skip),
])
def test_rejected(u):
    e = estimate_unit(u, pool(8), AS_OF)
    assert e.status == "rejected" and e.mid_aed is None and e.reasons


def test_rejected_unknown_building():
    u = unit()
    u.building_key = None
    e = estimate_unit(u, pool(8), AS_OF)
    assert e.status == "rejected" and "Здание" in e.reasons[0]
    u.building_key = "nowhere"
    assert estimate_unit(u, pool(8), AS_OF).status == "rejected"


def test_confidence_and_warnings():
    e = estimate_unit(unit(), pool(16, step=10_000), AS_OF)
    assert e.confidence == "A"
    assert estimate_unit(unit(), pool(12, step=10_000), AS_OF).confidence == "C"   # 10-14 comps never above C
    wide = [tx(i, date(2026, 8, 1), price=2_000_000 + i * 600_000) for i in range(10)]
    e2 = estimate_unit(unit(), wide, AS_OF)
    assert any("широкий" in w for w in e2.warnings)
    stale = estimate_unit(unit(), pool(10, date(2026, 5, 1)), AS_OF)
    assert any("более 45" in w for w in stale.warnings)


def test_all_methods_invariants():
    t = pool(12)
    for m in ("v1_median_iqr", "v2_layout_priority", "v3_time_adjusted", "v1_p20_p80"):
        e = estimate_unit(unit(), t, AS_OF, method=m)
        assert e.status == "ok" and 0 < e.wide_low_aed <= e.low_aed <= e.mid_aed <= e.high_aed <= e.wide_high_aed


def test_v2_weights_same_layout():
    same = [tx(i, date(2026, 8, 1), area=100, price=4_000_000) for i in range(3)]
    other = [tx(10 + i, date(2026, 8, 1), area=110, price=3_000_000 + i * 10_000) for i in range(8)]
    v1 = estimate_unit(unit(), same + other, AS_OF, method="v1_median_iqr")
    v2 = estimate_unit(unit(), same + other, AS_OF, method="v2_layout_priority")
    assert v2.mid_aed > v1.mid_aed


def test_core_and_wide_ranges_hand_computed():
    # 21 comps, prices 2.0M..6.0M step 0.2M on 100 m2: P10=2.4M P25=3.0M P50=4.0M P75=5.0M P90=5.6M
    t = [tx(i, date(2026, 8, 1), price=2_000_000 + i * 200_000) for i in range(21)]
    e = estimate_unit(unit(), t, AS_OF, method="v1_median_iqr")
    assert (e.wide_low_aed, e.low_aed, e.mid_aed, e.high_aed, e.wide_high_aed) == pytest.approx(
        (2_400_000, 3_000_000, 4_000_000, 5_000_000, 5_600_000))
    assert e.ppsf_low == pytest.approx(3_000_000 / (100 * SQFT_PER_SQM))
    assert not any("Мало аналогов" in w for w in e.warnings)


def test_identical_comps_do_not_give_a_point_estimate():
    # real case: 3BR 247.4 m2, ten sales at 9.5M -> a point estimate would claim precision the data never had
    t = [tx(i, date(2026, 8, 1), area=247.4, price=9_500_000, bed=3) for i in range(10)]
    e = estimate_unit(unit(area=247.4, bed=3), t, AS_OF)
    assert e.mid_aed == pytest.approx(9_500_000)
    assert e.low_aed == pytest.approx(9_025_000) and e.high_aed == pytest.approx(9_975_000)
    assert e.wide_low_aed == pytest.approx(8_550_000) and e.wide_high_aed == pytest.approx(10_450_000)
    assert e.confidence == "C" and any("расширен" in n for n in e.notes) and e.core_floored and e.wide_floored


def test_weight_note_is_a_note_not_a_warning():
    same = [tx(i, date(2026, 8, 1), area=100, price=3_000_000 + i * 150_000) for i in range(12)]
    e = estimate_unit(unit(), same, AS_OF)
    assert any("весом 3" in n for n in e.notes) and not any("вес" in w for w in e.warnings)


def test_partial_share_sale_is_not_a_comp():
    # live DLD row 11-28299-2026: 175.4 m2 unit, PROCEDURE_AREA 87.7 m2, price 2.5M = half of its neighbours
    full = [tx(i, date(2026, 8, 1), area=175.4, price=5_000_000 + i * 50_000, bed=2, procedure_area_sqm=175.4) for i in range(10)]
    share = tx(99, date(2026, 9, 15), area=175.4, price=2_500_000, bed=2, procedure_area_sqm=87.7)
    rounding = tx(98, date(2026, 9, 16), area=152.27, price=5_000_000, bed=2, procedure_area_sqm=152.23)
    e = estimate_unit(unit(area=175.4, bed=2), full + [share, rounding], AS_OF)
    ids = {c.transaction.transaction_number for c in e.comps}
    assert "99" not in ids and "98" in ids and len(e.comps) == 11
    assert e.wide_low_aed > 4_000_000
    assert estimate_unit(unit(area=175.4, bed=2), full, AS_OF).mid_aed == pytest.approx(
        estimate_unit(unit(area=175.4, bed=2), full + [share], AS_OF).mid_aed)


@pytest.mark.parametrize("ptype,ok_", [("apartment", True), ("Flat", True), (None, True), ("Unit", True),
                                       ("Office", False), ("Retail shop", False), ("villa", False)])
def test_only_apartments_are_valued(ptype, ok_):
    u = unit()
    u.property_type = ptype
    e = estimate_unit(u, pool(12), AS_OF)
    assert (e.status == "ok") == ok_ and (ok_ or e.mid_aed is None)
