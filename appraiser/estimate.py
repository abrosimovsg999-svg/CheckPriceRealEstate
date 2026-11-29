"""Deterministic estimate: comps ladder + methods. All numbers come from here."""
from __future__ import annotations

import dataclasses
import json
from datetime import date, datetime, timezone
from typing import Optional

from appraiser import buildings
from appraiser.comps import (MIN_COMPS, eligible_pool, infer_bedrooms, median, months_before, percentile,
                             select_comps, weighted_percentile)
from appraiser.models import SQFT_PER_SQM, Comp, Estimate, Transaction, UnitCard

DEFAULT_METHOD = "v2_layout_priority"   # chosen by the backtest, see docs/BACKTEST.md
METHODS = ("v1_median_iqr", "v2_layout_priority", "v3_time_adjusted", "v1_p20_p80")

STALE_FETCH_DAYS = 14
STALE_TX_DAYS = 45
WIDE_SPREAD = 0.35
INDEX_MIN_BUCKET = 5  # min sales per half-year bucket for a stable price index

# Two ranges are reported (see docs/BACKTEST.md, "Диапазоны"):
#   core  = P25-P75 of comps' price per sq ft (P20-P80 for v1_p20_p80): the middle half of similar sales;
#   wide  = P10-P90: the "possible" range. On the backtest the actual price fell inside the core range
#           in under half of the cases, inside the wide one in about two thirds.
WIDE_Q = (10, 90)
# Sanity floors, not tuned parameters: with a handful of near-identical comps the percentiles collapse
# (e.g. 9.50-9.55M on 5 near-identical sales) and would claim a precision the backtest (median error ~10 %) never had.
MIN_CORE_HALF_WIDTH = 0.05
MIN_WIDE_HALF_WIDTH = 0.10
# At least MIN_COMPS (10) analogues are required for any number. Between MIN_COMPS and FEW_COMPS the answer
# is still capped at confidence C with a warning: the backtest quotes that group separately.
FEW_COMPS = 15


NON_APARTMENT_WORDS = ("office", "shop", "retail", "villa", "land", "plot", "hotel", "commercial",
                       "warehouse", "townhouse", "офис", "вилла", "магазин", "участок")


def _reject(unit: UnitCard, as_of: date, method: str, reasons: list[str]) -> Estimate:
    return Estimate(status="rejected", unit=unit, as_of=as_of, method=method, reasons=reasons)


def validate_unit(unit: UnitCard) -> list[str]:
    reasons = []
    key = unit.building_key
    if not key or key not in buildings.BUILDINGS:
        reasons.append("Здание не распознано: оценка возможна только для зданий из реестра.")
        return reasons
    ptype = (unit.property_type or "").casefold()
    if any(w in ptype for w in NON_APARTMENT_WORDS):
        # sales of offices / shops / villas are not in the comps (only Unit/Flat): no basis for a number
        reasons.append("Тип объекта в документе — не квартира: бот оценивает только квартиры.")
    if unit.area_sqm is None or unit.area_sqm <= 0:
        reasons.append("Не указана площадь юнита.")
    else:
        lo, hi = buildings.area_bounds(key, unit.bedrooms)
        if not lo <= unit.area_sqm <= hi:
            for_beds = f"для этого числа спален ({unit.bedrooms})" if unit.bedrooms is not None else "для квартир этого здания"
            reasons.append(f"Площадь {unit.area_sqm:g} м² вне допустимого диапазона {lo:g}–{hi:g} м² "
                           f"{for_beds}: проверьте единицы (м² или фут²) и документ.")
    return reasons


def price_index(pool: list[Transaction], as_of: date) -> Optional[dict]:
    """Building-wide ppsf level: median of the last 6 months vs median of every earlier 6-month
    bucket. Returns {bucket_start_index: ratio_to_latest} or None if not stable enough."""
    buckets: dict[int, list[float]] = {}
    for t in pool:
        if t.date > as_of:
            continue
        age = (as_of.year - t.date.year) * 12 + as_of.month - t.date.month
        buckets.setdefault(age // 6, []).append(t.ppsf)
    if 0 not in buckets or len(buckets[0]) < INDEX_MIN_BUCKET:
        return None
    base = median(buckets[0])
    out = {}
    for b, vals in buckets.items():
        if len(vals) < INDEX_MIN_BUCKET:
            continue
        out[b] = base / median(vals)
    return out


def _calc(method: str, comps: list[Comp], unit: UnitCard, pool: list[Transaction], as_of: date):
    """Return ((p_wide_low, p_low, p_mid, p_high, p_wide_high) in ppsf, notes)."""
    notes: list[str] = []
    ppsf = [c.transaction.ppsf for c in comps]
    if method == "v3_time_adjusted":
        idx = price_index(pool, as_of)
        if idx:
            adj = []
            for c in comps:
                age = (as_of.year - c.transaction.date.year) * 12 + as_of.month - c.transaction.date.month
                adj.append(c.transaction.ppsf * idx.get(age // 6, 1.0))
            ppsf = adj
            notes.append("цены сделок приведены к текущему уровню индексом по зданию")
        else:
            notes.append("индекс цен нестабилен — поправка на время не применялась")
    lo_q, hi_q = (20, 80) if method == "v1_p20_p80" else (25, 75)
    weights = [1.0] * len(comps)
    if method in ("v2_layout_priority", "v3_time_adjusted"):
        n_same = sum(1 for c in comps if c.tier == "same_layout")
        if n_same >= 3:
            weights = [3.0 if c.tier == "same_layout" else 1.0 for c in comps]
            notes.append("сделки с той же планировкой (площадь ±1.5%) учтены с весом 3")
    qs = (WIDE_Q[0], lo_q, 50, hi_q, WIDE_Q[1])
    if any(w != 1.0 for w in weights):
        return tuple(weighted_percentile(ppsf, weights, q) for q in qs), notes
    return tuple(percentile(ppsf, q) for q in qs), notes


def _staleness(meta: Optional[dict], pool_all: list[Transaction], as_of: date) -> list[str]:
    warnings = []
    if meta and meta.get("fetched_at"):
        try:
            f = datetime.fromisoformat(meta["fetched_at"])
            if f.tzinfo is None:
                f = f.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - f).days
            if age > STALE_FETCH_DAYS:
                warnings.append(f"Данные DLD обновлялись {age} дн. назад — возможно, устарели.")
        except ValueError:
            warnings.append("Не удалось прочитать дату обновления данных DLD.")
    if pool_all:
        newest = max(t.date for t in pool_all if t.date <= as_of) if any(t.date <= as_of for t in pool_all) else None
        if newest and (as_of - newest).days > STALE_TX_DAYS:
            warnings.append(f"Последняя сделка в данных от {newest.isoformat()} — более {STALE_TX_DAYS} дней назад.")
    return warnings


def estimate_unit(unit: UnitCard, transactions: list[Transaction], as_of: date,
                  meta: Optional[dict] = None, method: str = DEFAULT_METHOD,
                  infer_missing_bedrooms: bool = True) -> Estimate:
    """`infer_missing_bedrooms=False` forces the area-only variant for a unit without bedrooms (backtest only)."""
    if method not in METHODS:
        raise ValueError(f"unknown method {method}")
    reasons = validate_unit(unit)
    if reasons:
        return _reject(unit, as_of, method, reasons)
    key = unit.building_key
    pool = eligible_pool(transactions, key, as_of)
    last_tx = max((t.date for t in transactions if t.building_key == key and t.date <= as_of), default=None)
    fetched = (meta or {}).get("fetched_at")

    basis, pre_notes = "document", []
    if unit.bedrooms is None:
        inferred = infer_bedrooms(pool, unit.area_sqm, as_of) if infer_missing_bedrooms else None
        if inferred:
            beds, n_agree, n_total, pct = inferred
            unit = dataclasses.replace(unit, bedrooms=beds)
            basis = "inferred"
            pre_notes.append(f"число спален определено по площади: {n_agree} из {n_total} сделок в этом здании "
                             f"с площадью в пределах ±{pct:g}% записаны с таким числом спален")
        else:
            basis = "area_only"
            pre_notes.append("число спален в документе не указано; аналоги подобраны по площади")

    period = 12
    comps = select_comps(pool, unit, as_of, 12)
    widened = False
    if len(comps) < MIN_COMPS:
        comps = select_comps(pool, unit, as_of, 24)
        period, widened = 24, True
    base = dict(unit=unit, as_of=as_of, method=method, period_months=period, period_widened=widened,
                period_from=months_before(as_of, period), period_to=as_of, bedrooms_basis=basis,
                data_last_transaction=last_tx, data_fetched_at=fetched)
    if len(comps) < MIN_COMPS:
        return Estimate(status="insufficient_data", **base,
                        reasons=[f"Найдено {len(comps)} подходящих сделок за 24 месяца "
                                 f"(нужно минимум {MIN_COMPS}): данных недостаточно для цифры."])

    (p_wlo, p_lo, p_mid, p_hi, p_whi), notes = _calc(method, comps, unit, pool, as_of)
    notes = pre_notes + notes
    floored = p_lo > p_mid * (1 - MIN_CORE_HALF_WIDTH) or p_hi < p_mid * (1 + MIN_CORE_HALF_WIDTH)
    wide_floored = p_wlo > p_mid * (1 - MIN_WIDE_HALF_WIDTH) or p_whi < p_mid * (1 + MIN_WIDE_HALF_WIDTH)
    p_lo, p_hi = min(p_lo, p_mid * (1 - MIN_CORE_HALF_WIDTH)), max(p_hi, p_mid * (1 + MIN_CORE_HALF_WIDTH))
    p_wlo, p_whi = min(p_wlo, p_mid * (1 - MIN_WIDE_HALF_WIDTH)), max(p_whi, p_mid * (1 + MIN_WIDE_HALF_WIDTH))
    if floored:
        notes.append(f"сделки-аналоги почти совпадают по цене, поэтому основной диапазон расширен "
                     f"минимум до ±{MIN_CORE_HALF_WIDTH:.0%} от середины")
    area_ft = unit.area_sqm * SQFT_PER_SQM
    low, mid, high = p_lo * area_ft, p_mid * area_ft, p_hi * area_ft
    wide_low, wide_high = p_wlo * area_ft, p_whi * area_ft
    assert 0 < wide_low <= low <= mid <= high <= wide_high, "estimate invariant violated"

    spread = (high - low) / mid
    n_same = sum(1 for c in comps if c.tier == "same_layout")
    newest_age = (as_of - comps[0].transaction.date).days
    share_same = n_same / len(comps)
    reasons_c = [f"аналогов: {len(comps)}", f"с той же планировкой: {n_same} ({share_same:.0%})",
                 f"самая свежая сделка {newest_age} дн. назад", f"ширина основного диапазона {spread:.0%}"]
    score = 0
    score += 2 if len(comps) >= FEW_COMPS else 1
    score += 2 if share_same >= 0.5 else (1 if n_same >= 2 else 0)
    score += 1 if newest_age <= 90 else 0
    score += 2 if spread <= 0.15 else (1 if spread <= 0.25 else 0)
    if widened:
        score -= 1
        reasons_c.append("период расширен до 24 месяцев")
    confidence = "A" if score >= 6 else ("B" if score >= 3 else "C")
    if len(comps) < FEW_COMPS:
        confidence = "C"   # a narrow spread on a few comps is not evidence of precision

    warnings = _staleness(meta, transactions, as_of)
    if len(comps) < FEW_COMPS:
        warnings.append(f"Мало аналогов ({len(comps)}, меньше {FEW_COMPS}): на проверке по прошлым сделкам такие "
                        "оценки ошибались заметно чаще. Используйте как ориентир, не как цену.")
    if spread > WIDE_SPREAD:
        warnings.append(f"Очень широкий основной диапазон ({spread:.0%} от середины): цена сильно зависит от этажа, вида и состояния.")
    return Estimate(status="ok", **base, low_aed=low, mid_aed=mid, high_aed=high,
                    wide_low_aed=wide_low, wide_high_aed=wide_high, core_floored=floored, wide_floored=wide_floored,
                    ppsf_low=p_lo, ppsf_mid=p_mid, ppsf_high=p_hi, comps=comps,
                    confidence=confidence, confidence_reasons=reasons_c, warnings=warnings, notes=notes)
