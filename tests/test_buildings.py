import pytest

from appraiser.buildings import resolve_building


@pytest.mark.parametrize("raw", [
    "Burj Khalifa", "BURJ KHALIFA", "BURJ KHALIFA TOWERS", "The Burj Khalifa", "burj-khalifa",
    "Burj Khalifa Residential Tower Dubai", "Burj Khalifa, Downtown Dubai, UAE", "برج خليفة", "Бурдж-Халифа",
])
def test_the_tower_is_recognised(raw):
    assert resolve_building(raw) == "burj_khalifa"


@pytest.mark.parametrize("raw", [
    # "Burj Khalifa" is also the DLD community of all of Downtown: these are other buildings
    "Burj Khalifa - Boulevard Point",            # live `claude` extraction returned exactly this string
    "Boulevard Point, Burj Khalifa", "Burj Royale - Burj Khalifa", "Burj Vista 1, Burj Khalifa community",
    "Downtown Views II (Burj Khalifa)", "Opera Grand, Burj Khalifa District", "Burj Khalifa Area",
    "BLVD Heights - Downtown Dubai - Burj Khalifa", "Al Khalifa Tower", "Burj Crown", "Some Tower", "", None,
])
def test_other_downtown_buildings_are_not_the_tower(raw):
    assert resolve_building(raw) is None


def test_other_building_gets_no_number():
    from datetime import date
    from appraiser.estimate import estimate_unit
    from appraiser.extract import card_from_llm_text
    from tests.test_comps import tx
    text = ('{"doc_type": "title_deed", "building_name": "Burj Khalifa - Boulevard Point", "unit_number": "2305",'
            ' "floor": 23, "area_sqm": 101.82, "area_sqft": 1095.98, "bedrooms": 1, "property_type": "Unit"}')
    card = card_from_llm_text(text)
    assert card.building_key is None
    pool = [tx(i, date(2026, 8, 1), area=101.82, price=3_000_000 + i * 10_000) for i in range(12)]
    e = estimate_unit(card, pool, date(2026, 11, 1))
    assert e.status == "rejected" and e.mid_aed is None
