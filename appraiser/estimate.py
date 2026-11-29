"""Deterministic estimate: comps ladder + methods. All numbers come from here."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone
from typing import Optional

from appraiser import buildings
from appraiser.comps import (MIN_COMPS, eligible_pool, median, months_before, percentile,
                             select_comps, weighted_percentile)
from appraiser.models import SQFT_PER_SQM, Comp, Estimate, Transaction, UnitCard

DEFAULT_METHOD = "v2_layout_priority"   # chosen by the backtest, see docs/BACKTEST.md
METHODS = ("v1_median_iqr", "v2_layout_priority", "v3_time_adjusted", "v1_p20_p80")

STALE_FETCH_DAYS = 14
STALE_TX_DAYS = 45
WIDE_SPREAD = 0.35
INDEX_MIN_BUCKET = 5  # min sales per half-year bucket for a stable price index


def _reject(unit: UnitCard, as_of: date, method: str, reasons: list[str]) -> Estimate:
    return Estimate(status="rejected", unit=unit, as_of=as_of, method=method, reasons=reasons)


def validate_unit(unit: UnitCard) -> list[str]:
    reasons = []
    key = unit.building_key
    if not key or key not in buildings.BUILDINGS:
        reasons.append("Здание не распознано: оценка возможна только для зданий из реестра.")
        return reasons
    if unit.bedrooms is None:
        reasons.append("Не указано количество спален.")
    if unit.area_sqm is None or unit.area_sqm <= 0:
        reasons.append("Не указана площадь юнита.")
    elif unit.bedrooms is not None:
        lo, hi = buildings.area_bounds(key, unit.bedrooms)
        if not lo <= unit.area_sqm <= hi:
            reasons.append(f"Площадь {unit.area_sqm:g} м² вне допустимого диапазона {lo:g}–{hi:g} м² "
                           f"для {unit.bedrooms} спален: проверьте единицы (м² или фут²) и документ.")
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
    """Return (p_low, p_mid, p_high) in ppsf, plus notes."""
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
            notes.append("аналоги с той же планировкой взяты с весом 3")
    if any(w != 1.0 for w in weights):
        return (weighted_percentile(ppsf, weights, lo_q), weighted_percentile(ppsf, weights, 50),
                weighted_percentile(ppsf, weights, hi_q), notes)
    return percentile(ppsf, lo_q), percentile(ppsf, 50), percentile(ppsf, hi_q), notes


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
                  meta: Optional[dict] = None, method: str = DEFAULT_METHOD) -> Estimate:
    if method not in METHODS:
        raise ValueError(f"unknown method {method}")
    reasons = validate_unit(unit)
    if reasons:
        return _reject(unit, as_of, method, reasons)
    key = unit.building_key
    pool = eligible_pool(transactions, key, as_of)
    last_tx = max((t.date for t in transactions if t.building_key == key and t.date <= as_of), default=None)
    fetched = (meta or {}).get("fetched_at")

    period = 12
    comps = select_comps(pool, unit, as_of, 12)
    widened = False
    if len(comps) < MIN_COMPS:
        comps = select_comps(pool, unit, as_of, 24)
        period, widened = 24, True
    base = dict(unit=unit, as_of=as_of, method=method, period_months=period, period_widened=widened,
                period_from=months_before(as_of, period), period_to=as_of,
                data_last_transaction=last_tx, data_fetched_at=fetched)
    if len(comps) < MIN_COMPS:
        return Estimate(status="insufficient_data", **base,
                        reasons=[f"Найдено {len(comps)} подходящих сделок за 24 месяца "
                                 f"(нужно минимум {MIN_COMPS}): данных недостаточно для цифры."])

    p_lo, p_mid, p_hi, notes = _calc(method, comps, unit, pool, as_of)
    area_ft = unit.area_sqm * SQFT_PER_SQM
    low, mid, high = p_lo * area_ft, p_mid * area_ft, p_hi * area_ft
    assert 0 < low <= mid <= high, "estimate invariant violated"

    spread = (high - low) / mid
    n_same = sum(1 for c in comps if c.tier == "same_layout")
    newest_age = (as_of - comps[0].transaction.date).days
    share_same = n_same / len(comps)
    reasons_c = [f"аналогов: {len(comps)}", f"с той же планировкой: {n_same} ({share_same:.0%})",
                 f"самая свежая сделка {newest_age} дн. назад", f"разброс диапазона {spread:.0%}"]
    score = 0
    score += 2 if len(comps) >= 10 else (1 if len(comps) >= 7 else 0)
    score += 2 if share_same >= 0.5 else (1 if n_same >= 2 else 0)
    score += 1 if newest_age <= 90 else 0
    score += 2 if spread <= 0.15 else (1 if spread <= 0.25 else 0)
    if widened:
        score -= 1
        reasons_c.append("период расширен до 24 месяцев")
    confidence = "A" if score >= 6 else ("B" if score >= 3 else "C")

    warnings = _staleness(meta, transactions, as_of)
    if spread > WIDE_SPREAD:
        warnings.append(f"Очень широкий диапазон ({spread:.0%} от середины): цена сильно зависит от этажа, вида и состояния.")
    warnings.extend(notes)
    return Estimate(status="ok", **base, low_aed=low, mid_aed=mid, high_aed=high,
                    ppsf_low=p_lo, ppsf_mid=p_mid, ppsf_high=p_hi, comps=comps,
                    confidence=confidence, confidence_reasons=reasons_c, warnings=warnings)
