"""Deterministic Russian answer text (plain text). Numbers come only from the Estimate."""
from __future__ import annotations

import re
from typing import Optional

from .models import SQFT_PER_SQM, Estimate

DISCLAIMER = "Это предварительная оценка для переговоров, не официальная оценка."
FALLBACK = "Не удалось сформировать оценку, попробуйте позже."
ROUND_TO = 10_000


def round_aed(x: float) -> int:
    return int(round(x / ROUND_TO)) * ROUND_TO


def fmt_int(n: float) -> str:
    return f"{int(round(n)):,}".replace(",", " ")


def fmt_aed(x: float) -> str:
    return fmt_int(round_aed(x))


def fmt_ppsf(x: float) -> str:
    return fmt_int(round(x / 10) * 10)


def _date(d) -> str:
    return d.strftime("%d.%m.%Y") if d else "?"


def _bedrooms(b: Optional[int]) -> str:
    if b is None:
        return "не указано"
    return "студия" if b == 0 else str(b)


def _doc_block(e: Estimate) -> list[str]:
    u = e.unit
    doc = {"title_deed": "Title Deed", "oqood": "Oqood", "manual": "введено вручную"}.get(u.doc_type, u.doc_type)
    lines = ["Что прочитано из документа (проверьте):", f"• Документ: {doc}"]
    bname = u.building_raw or "не указано"
    lines.append(f"• Здание: {bname}" + ("" if u.building_key else " (не распознано)"))
    lines.append(f"• Юнит: {u.unit_number or 'не указан'}")
    lines.append(f"• Этаж: {u.floor if u.floor is not None else 'не указан'}")
    if u.area_sqm:
        lines.append(f"• Площадь: {u.area_sqm:.2f} м² / {u.area_sqm * SQFT_PER_SQM:.0f} фт²")
    else:
        lines.append("• Площадь: не указана")
    lines.append(f"• Спальни: {_bedrooms(u.bedrooms)}")
    for w in u.extraction_warnings:
        lines.append(f"⚠ {w}")
    return lines


def _comp_lines(e: Estimate) -> list[str]:
    ranked = sorted(e.comps, key=lambda c: (c.tier != "same_layout", -c.transaction.date.toordinal()))[:5]
    out = ["Ближайшие сделки (месяц, площадь, цена, цена за фт²):"]
    for c in ranked:
        t = c.transaction
        out.append(f"• {t.date.strftime('%m.%Y')} | {t.area_sqm:.1f} м² | {fmt_int(t.price_aed)} AED | {fmt_ppsf(t.ppsf)} AED/фт²")
    return out


def _listings_lines(listings) -> list[str]:
    return ["Сейчас в продаже (цены предложения, не сделки):",
            f"• Объявлений: {listings.count}; от {fmt_aed(listings.min_aed)} до {fmt_aed(listings.max_aed)} AED, "
            f"медиана {fmt_aed(listings.median_aed)} AED",
            "• Это цены, которые просят продавцы; в оценку они не входят."]


def _missing(e: Estimate) -> list[str]:
    u = e.unit
    items = []
    if u.unit_number is None:
        items.append("номер юнита")
    if u.floor is None:
        items.append("этаж")
    if u.bedrooms is None:
        items.append("число спален")
    items += ["вид и сторона (фото из окна)", "фото отделки", "меблировка",
              "сдана ли в аренду и до какого числа", "SPA / планировка"]
    return ["Пришлите — оценим точнее:"] + [f"• {i}" for i in items]


NOT_ACCOUNTED = ["Что не учтено (этого нет в данных DLD):",
                 "• вид, этаж и сторона башни", "• отделка и мебель", "• состояние юнита", "• аренда и арендатор"]


def render_answer(estimate: Estimate, listings=None, calibration: Optional[dict] = None) -> str:
    e = estimate
    out: list[str] = _doc_block(e) + [""]
    if e.status == "ok":
        out.append("Предварительная оценка:")
        out.append(f"Оценка: низ {fmt_aed(e.low_aed)} — середина {fmt_aed(e.mid_aed)} — верх {fmt_aed(e.high_aed)} AED")
        if e.ppsf_low and e.ppsf_mid and e.ppsf_high:
            out.append(f"Цена за фт²: {fmt_ppsf(e.ppsf_low)} — {fmt_ppsf(e.ppsf_mid)} — {fmt_ppsf(e.ppsf_high)} AED")
        out.append(f"Основано на {len(e.comps)} сделках DLD за период {_date(e.period_from)} — {_date(e.period_to)}.")
        if e.period_widened:
            out.append(f"Период расширен до {e.period_months} месяцев: за 12 месяцев сделок было мало.")
        reasons = "; ".join(e.confidence_reasons)
        out.append(f"Уверенность: {e.confidence}" + (f" ({reasons})" if reasons else ""))
        if calibration and all(calibration.get(k) is not None for k in ("n_tested", "mdape_pct", "in_range_pct")):
            out.append(f"На проверке по {calibration['n_tested']} прошлым сделкам середина отклонялась от "
                       f"фактической цены в среднем на {calibration['mdape_pct']:g}%, цена попадала в диапазон "
                       f"в {calibration['in_range_pct']:g}% случаев.")
        out += [""] + _comp_lines(e)
        if listings:
            out += [""] + _listings_lines(listings)
    elif e.status == "insufficient_data":
        out.append("Данных недостаточно, чтобы назвать цену.")
        out.append(f"Найдено похожих сделок: {len(e.comps)}; нужно минимум 5 (даже за {e.period_months} месяцев).")
        out += [f"• {r}" for r in e.reasons]
    else:
        out.append("Оценка не выполнена: документ не прошёл проверку.")
        out += [f"• {r}" for r in e.reasons]
    out += [""] + NOT_ACCOUNTED + [""] + _missing(e) + ["", DISCLAIMER]
    fresh = (e.data_fetched_at or "")[:10]
    out.append(f"Данные DLD обновлены: {fresh or 'дата неизвестна'}"
               + (f"; последняя сделка в базе: {_date(e.data_last_transaction)}" if e.data_last_transaction else ""))
    out += [f"⚠ {w}" for w in e.warnings]
    return "\n".join(out)


_PRICE_LIKE = re.compile(r"\d{1,3}(?:[  ,]\d{3})+|\d{6,}|\d\s*(?:AED|aed|млн|тыс)")
_RANGE_LINE = re.compile(r"Оценка: низ ([\d ]+) — середина ([\d ]+) — верх ([\d ]+) AED")


def validate_answer(text: str, estimate: Estimate) -> list[str]:
    """Answer gate: returns a list of problems (empty = OK)."""
    problems = []
    e = estimate
    if "предварительная оценка для переговоров" not in text:
        problems.append("нет дисклеймера")
    if e.status == "ok":
        m = _RANGE_LINE.search(text)
        if not m:
            problems.append("нет строки с диапазоном")
        else:
            got = tuple(int(g.replace(" ", "")) for g in m.groups())
            want = tuple(round_aed(x) for x in (e.low_aed, e.mid_aed, e.high_aed))
            if got != want:
                problems.append(f"числа не совпадают с Estimate: {got} != {want}")
        if f"Основано на {len(e.comps)} сделках" not in text:
            problems.append("нет числа сделок")
        if e.period_from is None or e.period_to is None or _date(e.period_from) not in text or _date(e.period_to) not in text:
            problems.append("нет периода")
        if e.period_widened and "расширен" not in text:
            problems.append("нет пометки о расширенном периоде")
        if not (e.low_aed <= e.mid_aed <= e.high_aed):
            problems.append("low/mid/high нарушают порядок")
    else:
        if _PRICE_LIKE.search(text):
            problems.append("в ответе без оценки есть число, похожее на цену")
    return problems
