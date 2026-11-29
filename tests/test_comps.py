from datetime import date

from appraiser.comps import (ELIGIBLE_PROCEDURES, is_eligible_sale, percentile, select_comps, weighted_median)
from appraiser.models import Transaction, UnitCard


def tx(n, d, area=100.0, price=3_000_000, bed=1, proc="Sale", **kw):
    base = dict(transaction_number=str(n), date=d, building_key="burj_khalifa", project_en="BURJ KHALIFA TOWERS",
                procedure_en=proc, price_aed=price, area_sqm=area, bedrooms=bed, rooms_raw="1 B/R", is_offplan=False,
                prop_type_en="Unit", prop_sub_type_en="Flat", usage_id=1)
    base.update(kw)
    return Transaction(**base)


def unit(area=100.0, bed=1):
    return UnitCard("burj_khalifa", "Burj Khalifa", None, None, area, bed, "apartment", "manual")


def test_percentile_hand_computed():
    # numpy default: [10,20,30,40,50] -> p25 = 20, p75 = 40; [1,2,3,4] p25=1.75
    assert percentile([10, 20, 30, 40, 50], 25) == 20
    assert percentile([50, 10, 40, 20, 30], 75) == 40
    assert percentile([1, 2, 3, 4], 25) == 1.75
    assert percentile([1, 2, 3, 4], 50) == 2.5


def test_weighted_median():
    assert weighted_median([1, 2, 3], [1, 1, 1]) == 2
    assert weighted_median([1, 2, 10], [1, 1, 3]) == 10


def test_eligibility():
    assert is_eligible_sale(tx(1, date(2026, 1, 1)), "burj_khalifa")
    assert not is_eligible_sale(tx(1, date(2026, 1, 1), proc="Sell - Pre registration"), "burj_khalifa")
    assert not is_eligible_sale(tx(1, date(2026, 1, 1), proc="Gift"), "burj_khalifa")
    assert not is_eligible_sale(tx(1, date(2026, 1, 1), price=10_000), "burj_khalifa")      # ppsf out of bounds
    assert not is_eligible_sale(tx(1, date(2026, 1, 1), prop_type_en="Land"), "burj_khalifa")
    assert "sale" in ELIGIBLE_PROCEDURES


def test_tiers_and_area_window():
    pool = [tx(1, date(2026, 6, 1), area=101), tx(2, date(2026, 6, 1), area=110), tx(3, date(2026, 6, 1), area=120)]
    comps = select_comps(pool, unit(), date(2026, 7, 1), 12)
    assert {c.transaction.transaction_number: c.tier for c in comps} == {"1": "same_layout", "2": "similar_area"}


def test_date_boundaries():
    pool = [tx(1, date(2026, 7, 1)), tx(2, date(2026, 7, 2))]
    assert [c.transaction.transaction_number for c in select_comps(pool, unit(), date(2026, 7, 1), 12)] == ["1"]
