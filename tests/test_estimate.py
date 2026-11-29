from datetime import date

import pytest

from appraiser.estimate import estimate_unit
from appraiser.models import SQFT_PER_SQM
from tests.test_comps import tx, unit

AS_OF = date(2026, 11, 1)


def pool(n, d=date(2026, 8, 1), base=3_000_000, step=100_000):
    return [tx(i, d, price=base + i * step) for i in range(n)]


def test_five_comps_ok_and_hand_computed():
    # prices 3.0..3.4M on 100 m2 -> ppsf values; median = 3.2M price
    t = pool(5)
    e = estimate_unit(unit(), t, AS_OF, method="v1_median_iqr")
    assert e.status == "ok" and e.method == "v1_median_iqr" and len(e.comps) == 5
    assert e.mid_aed == pytest.approx(3_200_000)
    assert e.low_aed == pytest.approx(3_100_000) and e.high_aed == pytest.approx(3_300_000)
    assert e.low_aed <= e.mid_aed <= e.high_aed
    assert e.ppsf_mid == pytest.approx(3_200_000 / (100 * SQFT_PER_SQM))
    assert not e.period_widened and e.period_months == 12


def test_four_comps_insufficient_no_numbers():
    e = estimate_unit(unit(), pool(4), AS_OF)
    assert e.status == "insufficient_data"
    assert e.mid_aed is None and e.low_aed is None and e.high_aed is None and not e.comps
    assert "4" in e.reasons[0]


def test_widening_12_to_24():
    t = pool(3, date(2026, 8, 1)) + [tx(10 + i, date(2025, 2, 1), price=3_000_000 + i * 50_000) for i in range(3)]
    e = estimate_unit(unit(), t, AS_OF, method="v1_median_iqr")
    assert e.status == "ok" and e.period_widened and e.period_months == 24 and len(e.comps) == 6
    t2 = pool(3, date(2026, 8, 1)) + [tx(10 + i, date(2024, 1, 1)) for i in range(3)]   # too old
    assert estimate_unit(unit(), t2, AS_OF).status == "insufficient_data"


def test_future_and_other_bedrooms_ignored():
    t = pool(4) + [tx(99, date(2026, 12, 1)), tx(98, date(2026, 8, 1), bed=2)]
    assert estimate_unit(unit(), t, AS_OF).status == "insufficient_data"
    assert estimate_unit(unit(), t + [tx(97, AS_OF)], AS_OF).status == "ok"   # on as_of counts


@pytest.mark.parametrize("u", [
    unit(area=None), unit(area=5000), unit(area=10), unit(bed=None),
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
    e = estimate_unit(unit(), pool(12, step=10_000), AS_OF)
    assert e.confidence == "A"
    wide = [tx(i, date(2026, 8, 1), price=2_000_000 + i * 600_000) for i in range(6)]
    e2 = estimate_unit(unit(), wide, AS_OF)
    assert any("широкий" in w for w in e2.warnings)
    stale = estimate_unit(unit(), pool(5, date(2026, 5, 1)), AS_OF)
    assert any("более 45" in w for w in stale.warnings)


def test_all_methods_invariants():
    t = pool(8)
    for m in ("v1_median_iqr", "v2_layout_priority", "v3_time_adjusted", "v1_p20_p80"):
        e = estimate_unit(unit(), t, AS_OF, method=m)
        assert e.status == "ok" and 0 < e.low_aed <= e.mid_aed <= e.high_aed


def test_v2_weights_same_layout():
    same = [tx(i, date(2026, 8, 1), area=100, price=4_000_000) for i in range(3)]
    other = [tx(10 + i, date(2026, 8, 1), area=110, price=3_000_000 + i * 10_000) for i in range(4)]
    v1 = estimate_unit(unit(), same + other, AS_OF, method="v1_median_iqr")
    v2 = estimate_unit(unit(), same + other, AS_OF, method="v2_layout_priority")
    assert v2.mid_aed > v1.mid_aed
