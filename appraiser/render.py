"""Deterministic Russian answer text (plain text). Numbers come only from the Estimate."""
from __future__ import annotations

import re
from typing import Optional

from .estimate import FEW_COMPS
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


INFERRED_BEDROOMS_NOTE = "определено по площади: так в этом здании записаны сделки с такой же площадью"
AREA_ONLY_NOTE = "число спален в документе не указано; аналоги подобраны по площади"


def listings_bedrooms_note(source: str) -> str:
    return f"определено по объявлениям {source} для квартир такой же площади в этом здании"


def _bedrooms(b: Optional[int], basis: str = "document", source: str = "") -> str:
    """Bedrooms line value. An inferred value is never shown as if it were read from the document."""
    if b is None:
        return "в документе не указано"
    label = "студия" if b == 0 else str(b)
    if basis == "inferred":
        return f"{label} ({INFERRED_BEDROOMS_NOTE})"
    if basis == "listings":
        return f"{label} ({listings_bedrooms_note(source)})"
    return label


def _building_name(key: Optional[str]) -> Optional[str]:
    if not key:
        return None
    try:
        from .buildings import BUILDINGS
        return BUILDINGS[key]["name_en"]
    except Exception:  # noqa: BLE001
        return None


def _safe_raw(raw: Optional[str], limit: int = 60) -> str:
    """Document text shown back to the broker: one line, short, digits only as short tokens."""
    s = " ".join((raw or "").split())[:limit]
    return re.sub(r"\d[\d  .,']{3,}", "…", s)


def _plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


CAL_MIN_VARIANT = 10  # scored sales needed before a bedroom-less variant's accuracy is quoted
CAL_MIN_GROUP = 20   # tested sales needed before a bedroom subgroup is quoted on its own


def _pct(x: float) -> str:
    return f"{round(x)}%"


def calibration_line(calibration: Optional[dict], bedrooms: Optional[int],
                     n_comps: Optional[int] = None, basis: str = "document") -> Optional[str]:
    """One honest sentence about past accuracy; None if there is no usable calibration for THIS variant.
    basis "document": the bedroom-filtered backtest (the unit's bedroom subgroup when it has at least
    CAL_MIN_GROUP scored sales). basis "inferred" / "area_only": the backtest of that very variant
    (calibration["no_bedrooms"][basis]), never the figures of the other one.
    An estimate on fewer than FEW_COMPS comps is quoted with the backtest figures of such estimates:
    they are far worse than the building-wide ones (docs/BACKTEST.md, "По числу аналогов")."""
    if not isinstance(calibration, dict):
        return None
    keys = ("n_ok", "mdape_pct", "in_range_pct", "in_wide_pct")
    variant = ""
    if basis == "listings":
        return None       # a bedroom count taken from listings cannot be replayed on past sales: never borrow other figures
    if basis != "document":
        calibration = (calibration.get("no_bedrooms") or {}).get(basis)
        if not isinstance(calibration, dict):
            return None
        if not isinstance(calibration.get("n_ok"), (int, float)) or calibration["n_ok"] < CAL_MIN_VARIANT:
            return None       # too few scored sales to quote: the answer says the accuracy was not checked
        variant = {"inferred": " с числом спален, определённым по площади",
                   "area_only": " без числа спален (аналоги по площади)"}.get(basis, "")
    if n_comps is not None and n_comps < FEW_COMPS:
        few = (calibration.get("by_comp_count") or {}).get(f"lt{FEW_COMPS}")
        if not (isinstance(few, dict) and all(isinstance(few.get(k), (int, float)) for k in keys) and few["n_ok"] > 0):
            return None   # never quote the building-wide accuracy for a few-comps estimate
        return (f"Проверка метода по {int(few['n_ok'])} прошлым оценкам{variant}, которые, как эта, опирались меньше чем на "
                f"{FEW_COMPS} аналогов: цена сделки попала в основной диапазон в {_pct(few['in_range_pct'])} случаев, "
                f"в возможный — в {_pct(few['in_wide_pct'])}. Середина отличалась от цены сделки примерно на "
                f"{_pct(few['mdape_pct'])} (медиана: в половине случаев меньше, в половине больше).")
    group, who = calibration, "продажам в этом здании" + variant
    sub = None
    if basis == "document" and bedrooms is not None:
        sub = (calibration.get("by_bedrooms") or {}).get(str(bedrooms))
    if isinstance(sub, dict) and all(isinstance(sub.get(k), (int, float)) for k in keys) and sub["n_ok"] >= CAL_MIN_GROUP:
        group = sub
        who = "продажам студий" if bedrooms == 0 else \
            f"продажам юнитов с {bedrooms} {_plural(bedrooms, 'спальней', 'спальнями', 'спальнями')}"
    if not all(isinstance(group.get(k), (int, float)) for k in keys) or group["n_ok"] <= 0:
        return None
    tail = ""
    if group is calibration and basis == "document" and bedrooms is not None:
        n_sub = sub.get("n_ok") if isinstance(sub, dict) and isinstance(sub.get("n_ok"), (int, float)) else 0
        tail = (f" Для юнитов с таким числом спален, как у этого, проверенных продаж мало ({int(n_sub)}), "
                "поэтому показана точность по зданию в целом — для этого юнита она может быть хуже.")
    return (f"Проверка метода по {int(group['n_ok'])} прошлым {who}: цена сделки попала в основной диапазон в "
            f"{_pct(group['in_range_pct'])} случаев, в возможный — в {_pct(group['in_wide_pct'])}. "
            f"Середина отличалась от цены сделки примерно на {_pct(group['mdape_pct'])} "
            f"(медиана: в половине случаев меньше, в половине больше).{tail}")


NO_CALIBRATION = ("Точность метода по этому зданию на прошлых сделках не проверена (для бэктеста пока нет данных): "
                  "считайте оценку ориентиром.")


NO_CALIBRATION_LISTINGS = ("Точность варианта «число спален по объявлениям» на прошлых сделках не проверялась "
                           "(объявления прошлого восстановить нельзя): считайте оценку ориентиром.")


def _pool_note(key: Optional[str]) -> Optional[str]:
    """Building-specific method note (e.g. the sales are developer sales, not resales); None for plain resale."""
    if not key:
        return None
    try:
        from .buildings import comp_pool
        return comp_pool(key).get("method_note")
    except Exception:  # noqa: BLE001
        return None


def _doc_block(e: Estimate) -> list[str]:
    u = e.unit
    doc = {"title_deed": "Title Deed", "oqood": "Oqood", "manual": "введено вручную"}.get(u.doc_type, u.doc_type)
    lines = ["Что прочитано из документа (проверьте):", f"• Документ: {doc}"]
    # File names come from the broker's archive: shown shortened, digit runs masked (_safe_raw)
    if u.source_file:
        lines.append(f"• Файл: {_safe_raw(u.source_file, 40)}")
    if u.evidence.get("other_files"):
        where = "В архиве также" if u.evidence.get("package") == "archive" else "Также получено"
        lines.append(f"• {where}: {_safe_raw(u.evidence['other_files'], 100)} — пока не учитываются в расчёте")
    # A recognised building is printed by its registry name: the raw string comes from the document
    # (via the LLM) and must not be able to smuggle text or numbers into the answer.
    bname = _building_name(u.building_key) or _safe_raw(u.building_raw) or "не указано"
    lines.append(f"• Здание: {bname}" + ("" if u.building_key else " (не распознано)"))
    lines.append(f"• Юнит: {u.unit_number or 'не указан'}")
    lines.append(f"• Этаж: {u.floor if u.floor is not None else 'не указан'}")
    if u.area_sqm:
        lines.append(f"• Площадь: {u.area_sqm:.2f} м² / {u.area_sqm * SQFT_PER_SQM:.0f} фт²")
    else:
        lines.append("• Площадь: не указана")
    lines.append(f"• Спальни: {_bedrooms(u.bedrooms, e.bedrooms_basis, e.bedrooms_source)}")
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
    items += ["вид и сторона (фото из окна)", "фото отделки", "меблировка",
              "сдана ли в аренду и до какого числа", "SPA / планировка (в них указаны спальни и точная площадь)"]
    return ["Пришлите — оценим точнее:"] + [f"• {i}" for i in items]


NOT_ACCOUNTED = ["Что не учтено (этого нет в данных DLD):",
                 "• вид, этаж и сторона башни", "• отделка и мебель", "• состояние юнита", "• аренда и арендатор"]


def render_answer(estimate: Estimate, listings=None, calibration: Optional[dict] = None) -> str:
    e = estimate
    out: list[str] = _doc_block(e) + [""]
    if e.status == "ok":
        out.append("Предварительная оценка:")
        out.append(f"Середина: {fmt_aed(e.mid_aed)} AED")
        core_why = "расширен до минимальной ширины: аналоги почти одинаковы по цене" if e.core_floored \
            else "средняя половина похожих сделок"
        wide_why = "расширен до минимальной ширины" if e.wide_floored else "около 80% похожих сделок"
        out.append(f"Основной диапазон: {fmt_aed(e.low_aed)} — {fmt_aed(e.high_aed)} AED ({core_why})")
        out.append(f"Возможный диапазон: {fmt_aed(e.wide_low_aed)} — {fmt_aed(e.wide_high_aed)} AED "
                   f"({wide_why}; зависит от этажа, вида и состояния)")
        if e.ppsf_low and e.ppsf_mid and e.ppsf_high:
            out.append(f"Цена за фт² (основной диапазон): {fmt_ppsf(e.ppsf_low)} — {fmt_ppsf(e.ppsf_mid)} — {fmt_ppsf(e.ppsf_high)} AED")
        out.append(f"Основано на {len(e.comps)} сделках DLD за период {_date(e.period_from)} — {_date(e.period_to)}.")
        if e.period_widened:
            out.append(f"Период расширен до {e.period_months} месяцев: за 12 месяцев сделок было мало.")
        method = "Метод: медиана цены за фт² по сделкам-аналогам × площадь юнита"
        out.append(method + ("; " + "; ".join(e.notes) if e.notes else "") + ".")
        pool_note = _pool_note(e.unit.building_key)
        if pool_note:
            out.append(f"⚠ {pool_note}")
        reasons = "; ".join(e.confidence_reasons)
        out.append(f"Уверенность: {e.confidence}" + (f" ({reasons})" if reasons else ""))
        cal = calibration_line(calibration, e.unit.bedrooms, len(e.comps), e.bedrooms_basis)
        out.append(cal or (NO_CALIBRATION_LISTINGS if e.bedrooms_basis == "listings" else NO_CALIBRATION))
        out += [f"⚠ {w}" for w in e.warnings]      # next to the number, not below the fold
        out += [""] + _comp_lines(e)
        if listings:
            out += [""] + _listings_lines(listings)
    elif e.status == "insufficient_data":
        out.append("Данных недостаточно, чтобы назвать цену.")
        out += [f"• {r}" for r in e.reasons]
    else:
        out.append("Оценка не выполнена: документ не прошёл проверку.")
        out += [f"• {r}" for r in e.reasons]
    out += [""] + NOT_ACCOUNTED + [""] + _missing(e) + ["", DISCLAIMER]
    fresh = (e.data_fetched_at or "")[:10]
    out.append(f"Данные DLD обновлены: {fresh or 'дата неизвестна'}"
               + (f"; последняя сделка в базе: {_date(e.data_last_transaction)}" if e.data_last_transaction else ""))
    if e.status != "ok":
        out += [f"⚠ {w}" for w in e.warnings]
    return "\n".join(out)


_PRICE_LIKE = re.compile(r"\d{1,3}(?:[  ,]\d{3})+|\d{6,}|\d\s*(?:AED|aed|млн|тыс)")
_MID_LINE = re.compile(r"^Середина: ([\d ]+) AED$", re.M)
_CORE_LINE = re.compile(r"^Основной диапазон: ([\d ]+) — ([\d ]+) AED", re.M)
_WIDE_LINE = re.compile(r"^Возможный диапазон: ([\d ]+) — ([\d ]+) AED", re.M)


def _ints(m) -> tuple:
    return tuple(int(g.replace(" ", "")) for g in m.groups())


_FOREIGN_PRICE = re.compile(r"\d{1,3}(?:[  ,.']\d{3}){2,}|\d{7,}|\d\s*(?:AED|aed|млн|тыс|million|mln)")


def _doc_part(text: str) -> str:
    """Everything before the estimate block: text that originates from the broker's document."""
    return text.split("Предварительная оценка:", 1)[0]


def validate_answer(text: str, estimate: Estimate) -> list[str]:
    """Answer gate: returns a list of problems (empty = OK)."""
    problems = []
    e = estimate
    if "предварительная оценка для переговоров" not in text:
        problems.append("нет дисклеймера")
    if e.status == "ok":
        vals = (e.wide_low_aed, e.low_aed, e.mid_aed, e.high_aed, e.wide_high_aed)
        if any(v is None for v in vals):
            return problems + ["в Estimate нет середины или диапазонов"]
        ms = [rx.findall(text) for rx in (_MID_LINE, _CORE_LINE, _WIDE_LINE)]
        if any(len(m) != 1 for m in ms):
            problems.append("нет строки с серединой или диапазоном (или их несколько)")
        else:
            got = (_ints(_MID_LINE.search(text)), _ints(_CORE_LINE.search(text)), _ints(_WIDE_LINE.search(text)))
            want = ((round_aed(e.mid_aed),), (round_aed(e.low_aed), round_aed(e.high_aed)),
                    (round_aed(e.wide_low_aed), round_aed(e.wide_high_aed)))
            if got != want:
                problems.append(f"числа не совпадают с Estimate: {got} != {want}")
        if f"Основано на {len(e.comps)} сделках" not in text:
            problems.append("нет числа сделок")
        if e.period_from is None or e.period_to is None or _date(e.period_from) not in text or _date(e.period_to) not in text:
            problems.append("нет периода")
        if e.period_widened and "расширен" not in text:
            problems.append("нет пометки о расширенном периоде")
        if not (0 < e.wide_low_aed <= e.low_aed <= e.mid_aed <= e.high_aed <= e.wide_high_aed):
            problems.append("диапазоны нарушают порядок")
        note = _pool_note(e.unit.building_key)
        if note and note not in text:
            problems.append("нет обязательной пометки о составе сделок для этого здания")
        if e.bedrooms_basis == "area_only" and AREA_ONLY_NOTE not in text:
            problems.append("нет пометки, что аналоги подобраны по площади без числа спален")
        if e.bedrooms_basis == "inferred" and INFERRED_BEDROOMS_NOTE not in text:
            problems.append("нет пометки, что число спален определено по площади")
        if e.bedrooms_basis == "listings" and listings_bedrooms_note(e.bedrooms_source) not in text:
            problems.append("нет пометки, что число спален определено по объявлениям")
        if e.bedrooms_basis == "area_only" and e.unit.bedrooms is not None:
            problems.append("для расчёта по площади число спален должно быть не задано")
        if "Что не учтено" not in text or "Пришлите — оценим точнее" not in text:
            problems.append("нет блока «что не учтено» или «что прислать»")
        if _FOREIGN_PRICE.search(_doc_part(text)):
            problems.append("в блоке данных документа есть число, похожее на цену")
    else:
        if _PRICE_LIKE.search(text):
            problems.append("в ответе без оценки есть число, похожее на цену")
    return problems
