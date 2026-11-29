from datetime import date

from appraiser.listings import ListingsSummary
from appraiser.models import Comp, Estimate, Transaction, UnitCard
from appraiser.render import render_answer, validate_answer


def card(**kw):
    d = dict(building_key="burj_khalifa", building_raw="BURJ KHALIFA", unit_number="4506", floor=45,
             area_sqm=101.82, bedrooms=1, property_type="apartment", doc_type="title_deed",
             extraction_warnings=["Этаж определён по номеру юнита 4506: 45. Проверьте."])
    d.update(kw)
    return UnitCard(**d)


def tx(i, m, price=3_100_000, area=101.5):
    return Transaction(f"T{i}", date(2026, m, 10), "burj_khalifa", "BURJ KHALIFA", "Sale", price, area, 1,
                       "1 B/R", False, "Unit", "Flat", 1)


def comps(n=7):
    return [Comp(tx(i, 1 + i % 10, 3_000_000 + i * 20_000), "same_layout" if i % 2 else "similar_area", 0.3)
            for i in range(n)]


def ok(**kw):
    d = dict(status="ok", unit=card(), as_of=date(2026, 11, 29), method="v1", low_aed=2_934_567,
             mid_aed=3_104_321, high_aed=3_291_000, ppsf_low=2680, ppsf_mid=2833, ppsf_high=3004,
             comps=comps(), period_months=12, period_from=date(2025, 11, 29), period_to=date(2026, 11, 29),
             confidence="B", confidence_reasons=["7 сделок", "узкий разброс"],
             data_fetched_at="2026-11-20T03:00:00+00:00", data_last_transaction=date(2026, 11, 18),
             warnings=["Данные старше 7 дней"])
    d.update(kw)
    return Estimate(**d)


def test_ok_answer():
    e = ok()
    t = render_answer(e, ListingsSummary(3, 3_300_000, 3_500_000, 3_800_000), {"n_tested": 120, "mdape_pct": 6.5, "in_range_pct": 71})
    assert validate_answer(t, e) == []
    assert "2 930 000" in t and "3 100 000" in t and "3 290 000" in t
    assert "Основано на 7 сделках" in t
    assert "29.11.2025" in t and "расширен" not in t
    assert "по 120 прошлым сделкам" in t and "6.5%" in t and "71%" in t
    assert "цены предложения, не сделки" in t and "Что не учтено" in t and "Пришлите — оценим точнее" in t
    assert "20" in t and "2026-11-20" in t and "Данные старше 7 дней" in t
    assert t.count("• ") > 5 and t.index("Что прочитано") < t.index("Оценка:") < t.index("Что не учтено") < t.index("Пришлите")
    assert t.index("Пришлите") < t.index("предварительная оценка") < t.index("Данные DLD обновлены")


def test_at_most_5_comps_and_widened_note():
    e = ok(period_widened=True, period_months=24)
    t = render_answer(e)
    assert sum(1 for l in t.splitlines() if "AED/фт²" in l and "|" in l) == 5
    assert "Период расширен до 24 месяцев" in t and validate_answer(t, e) == []
    assert "Сейчас в продаже" not in t and "На проверке" not in t


def test_missing_items_only_when_missing():
    t = render_answer(ok(unit=card(floor=None, unit_number=None)))
    assert "• этаж\n" in t and "• номер юнита" in t
    assert "• этаж\n" not in render_answer(ok())


def test_insufficient_no_numbers():
    e = Estimate(status="insufficient_data", unit=card(), as_of=date(2026, 11, 29), comps=comps(3),
                 period_months=24, reasons=["Найдено 3 аналога"], data_fetched_at="2026-11-20T03:00:00+00:00")
    t = render_answer(e, ListingsSummary(3, 3_300_000, 3_500_000, 3_800_000))
    assert "Данных недостаточно" in t and "Найдено похожих сделок: 3" in t
    assert validate_answer(t, e) == []
    assert "3 300 000" not in t and "Сейчас в продаже" not in t


def test_rejected_no_numbers():
    e = Estimate(status="rejected", unit=card(building_key=None, building_raw="Some Tower"), as_of=date(2026, 11, 29),
                 reasons=["Здание не поддерживается"])
    t = render_answer(e)
    assert "Здание не поддерживается" in t and validate_answer(t, e) == []


def test_validate_catches_tampered_number():
    e = ok()
    t = render_answer(e)
    assert validate_answer(t.replace("3 100 000", "3 400 000"), e)
    assert validate_answer(t.replace("предварительная оценка для переговоров", "x"), e)
    assert validate_answer(t.replace("Основано на 7 сделках", "Основано на 9 сделках"), e)
    assert validate_answer(t.replace("29.11.2025", "01.01.2020"), e)


def test_validate_catches_price_in_non_ok():
    e = Estimate(status="insufficient_data", unit=card(), as_of=date(2026, 11, 29), reasons=["x"])
    t = render_answer(e) + "\nПримерно 3 100 000 AED"
    assert validate_answer(t, e)
    assert validate_answer(render_answer(e) + "\n3100000", e)
    assert validate_answer(render_answer(e) + "\n3.1 млн", e)


def test_widened_without_note_flagged():
    e = ok(period_widened=True, period_months=24)
    assert validate_answer(render_answer(ok()), e)
