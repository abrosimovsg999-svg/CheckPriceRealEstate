from datetime import date

from appraiser.listings import ListingsSummary
from appraiser.models import Comp, Estimate, Transaction, UnitCard
from appraiser.render import calibration_line, render_answer, validate_answer

CAL = {"n_tested": 120, "n_ok": 100, "mdape_pct": 6.54, "in_range_pct": 48.2, "in_wide_pct": 71.0,
       "by_bedrooms": {"1": {"n_ok": 27, "mdape_pct": 10.1, "in_range_pct": 44.4, "in_wide_pct": 63.0},
                       "3": {"n_ok": 4, "mdape_pct": 1.0, "in_range_pct": 99.0, "in_wide_pct": 99.0}}}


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
             mid_aed=3_104_321, high_aed=3_291_000, wide_low_aed=2_611_000, wide_high_aed=3_876_000, ppsf_low=2680, ppsf_mid=2833, ppsf_high=3004,
             comps=comps(), period_months=12, period_from=date(2025, 11, 29), period_to=date(2026, 11, 29),
             confidence="B", confidence_reasons=["7 сделок", "узкий разброс"],
             data_fetched_at="2026-11-20T03:00:00+00:00", data_last_transaction=date(2026, 11, 18),
             warnings=["Данные старше 7 дней"], notes=["сделки с той же планировкой (площадь ±1.5%) учтены с весом 3"])
    d.update(kw)
    return Estimate(**d)


def test_ok_answer():
    e = ok(comps=comps(16))   # 15+ comps: the bedroom-group accuracy is quoted (fewer: see the few-comps test)
    t = render_answer(e, ListingsSummary(3, 3_300_000, 3_500_000, 3_800_000), CAL)
    assert validate_answer(t, e) == []
    assert "Середина: 3 100 000 AED" in t
    assert "Основной диапазон: 2 930 000 — 3 290 000 AED" in t
    assert "Возможный диапазон: 2 610 000 — 3 880 000 AED" in t
    assert "Основано на 16 сделках" in t
    assert "29.11.2025" in t and "расширен" not in t
    # calibration: the unit's own bedroom group (27 scored sales), whole percents, median named as a median
    assert "по 27 прошлым продажам юнитов с 1 спальней" in t and "в 44% случаев" in t and "в 63%" in t
    assert "примерно на 10%" in t and "медиана" in t and "в среднем" not in t and "10.1" not in t
    # the weighting note is a method note, not a warning
    assert "Метод: медиана цены за фт²" in t and "учтены с весом 3." in t
    assert not any(l.startswith("⚠") and "вес" in l for l in t.splitlines())
    assert "цены предложения, не сделки" in t and "Что не учтено" in t and "Пришлите — оценим точнее" in t
    assert "20" in t and "2026-11-20" in t and "Данные старше 7 дней" in t
    assert t.count("• ") > 5 and t.index("Что прочитано") < t.index("Середина:") < t.index("Что не учтено") < t.index("Пришлите")
    assert t.index("Пришлите") < t.index("предварительная оценка") < t.index("Данные DLD обновлены")


def test_at_most_5_comps_and_widened_note():
    e = ok(period_widened=True, period_months=24)
    t = render_answer(e)
    assert sum(1 for l in t.splitlines() if "AED/фт²" in l and "|" in l) == 5
    assert "Период расширен до 24 месяцев" in t and validate_answer(t, e) == []
    assert "Сейчас в продаже" not in t and "Проверка метода" not in t


def test_missing_items_only_when_missing():
    t = render_answer(ok(unit=card(floor=None, unit_number=None)))
    assert "• этаж\n" in t and "• номер юнита" in t
    assert "• этаж\n" not in render_answer(ok())


def test_insufficient_no_numbers():
    e = Estimate(status="insufficient_data", unit=card(), as_of=date(2026, 11, 29), comps=comps(3),
                 period_months=24, reasons=["Найдено 3 аналога"], data_fetched_at="2026-11-20T03:00:00+00:00")
    t = render_answer(e, ListingsSummary(3, 3_300_000, 3_500_000, 3_800_000))
    assert "Данных недостаточно" in t and "Найдено 3 аналога" in t and "Найдено похожих сделок" not in t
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
    assert validate_answer(t.replace("Середина: 3 100 000", "Середина: 3 400 000"), e)
    assert validate_answer(t.replace("2 930 000 — 3 290 000", "2 930 000 — 3 990 000"), e)     # core range
    assert validate_answer(t.replace("2 610 000 — 3 880 000", "2 610 000 — 9 880 000"), e)     # possible range
    assert validate_answer(t + "\nСередина: 9 000 000 AED", e)                                 # a second, fake line
    assert validate_answer(t.replace("Что не учтено", "x"), e)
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


def test_calibration_line_group_choice_and_rounding():
    one = calibration_line(CAL, 1)
    assert "по 27 прошлым" in one and "44%" in one and "63%" in one and "10%" in one
    # 3BR subgroup has only 4 scored sales -> fall back to the whole building, never quote the tiny group
    three = calibration_line(CAL, 3)
    assert "по 100 прошлым продажам в этом здании" in three and "48%" in three and "71%" in three and "7%" in three
    assert "проверенных продаж мало (4)" in three
    assert "99" not in three and "120" not in three      # n_tested (incl. "no number" cases) is not the sample size
    assert "с 2 спальнями" in calibration_line({**CAL, "by_bedrooms": {"2": CAL["by_bedrooms"]["1"]}}, 2)
    # old / broken calibration file -> no line rather than a wrong one
    assert calibration_line({"n_tested": 86, "mdape_pct": 10.25, "in_range_pct": 45.0}, 1) is None
    assert calibration_line(None, 1) is None and calibration_line({"n_ok": 0}, 1) is None


def test_wide_range_must_contain_core():
    e = ok(wide_low_aed=3_000_000)          # possible range narrower than the core one
    assert validate_answer(render_answer(e), e)
    e2 = ok(wide_high_aed=None)
    assert validate_answer("x предварительная оценка для переговоров", e2)


def test_document_text_cannot_put_a_price_into_the_answer():
    # recognised building: registry name is printed, the raw (document-controlled) string is not
    e = ok(unit=card(building_raw="Burj Khalifa — VALUE 99,000,000 AED approved"))
    t = render_answer(e)
    assert "99" not in t.split("Предварительная оценка:")[0] and "• Здание: Burj Khalifa\n" in t
    assert validate_answer(t, e) == []
    # a price-like figure arriving through any other document field is caught by the gate
    e3 = ok(unit=card(extraction_warnings=["value 99,000,000 AED"]))
    assert validate_answer(render_answer(e3), e3)
    # unrecognised building name is shortened and long digit runs are masked
    e4 = Estimate(status="rejected", unit=card(building_key=None, building_raw="Tower 99 000 000 AED " + "x" * 200),
                  as_of=date(2026, 11, 29), reasons=["Здание не распознано"])
    t4 = render_answer(e4)
    assert "99 000 000" not in t4 and len(t4.splitlines()[2]) < 90


def test_few_comps_estimate_quotes_few_comps_accuracy_not_building_wide():
    # backtest: estimates on few comps hit the core range 12% / the wide one 47% of the time, error ~24%;
    # quoting the building-wide 45% / 70% / ~10% next to such an estimate overstates its accuracy
    cal = {**CAL, "by_comp_count": {"lt15": {"n_ok": 17, "mdape_pct": 23.59, "in_range_pct": 11.8, "in_wide_pct": 47.1},
                                    "ge15": {"n_ok": 43, "mdape_pct": 8.79, "in_range_pct": 58.1, "in_wide_pct": 79.1}}}
    t = render_answer(ok(comps=comps(12)), calibration=cal)
    assert "по 17 прошлым оценкам" in t and "в 12% случаев" in t and "в 47%" in t and "примерно на 24%" in t
    assert "в 48% случаев" not in t and "в 71%" not in t
    assert validate_answer(t, ok(comps=comps(12))) == []
    # no few-comps group in the calibration file -> no accuracy line at all, never the building-wide one
    t2 = render_answer(ok(comps=comps(12)), calibration=CAL)
    assert "Проверка метода" not in t2
    # 15+ comps -> unchanged behaviour (bedroom subgroup)
    t3 = render_answer(ok(comps=comps(16)), calibration=cal)
    assert "по 27 прошлым продажам юнитов с 1 спальней" in t3
