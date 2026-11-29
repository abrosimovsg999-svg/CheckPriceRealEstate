"""Comparable selection. Pure functions over Transaction lists."""
from __future__ import annotations

import calendar
import statistics
from datetime import date, timedelta
from typing import Optional

from appraiser import buildings
from appraiser.models import Comp, Transaction, UnitCard

# Hard minimum of analogues (owner decision, docs/BACKTEST.md): on 5-9 comps the median error was ~24 %
# against ~9 % on 10 and more.
MIN_COMPS = 10
AREA_WINDOW_PCT = 15.0      # similar_area: +-15 %
SAME_LAYOUT_PCT = 1.5       # same_layout: +-1.5 %

# Arm's-length open-market sale procedures in DLD group "Sales".
# Seen in the data: "Sale", "Delayed Sell" (a sale registered late), "Sale On Payment Plan"(seen rarely).
# Excluded: "Sell - Pre registration" (off-plan Oqood), "Sell Development*", "Lease to Own*",
# "Development Registration*", "Adding Land By Sell" - not a resale of a finished unit.
# Gifts/grants/inheritance are separate DLD groups and never appear in group 1, but the guard
# below also rejects any procedure containing those words.
ELIGIBLE_PROCEDURES = frozenset({"sale", "delayed sell", "sale on payment plan"})
# A sale whose PROCEDURE_AREA is clearly below the unit's ACTUAL_AREA transfers only a share of the
# unit (seen live: 175.4 m2 unit, procedure area 87.7 m2, price exactly half of its neighbours).
# The price is for the share, so price / full area is not a market price per sq ft: not a comp.
# Tiny differences (152.23 vs 152.27) are survey rounding and stay.
MIN_PROCEDURE_AREA_SHARE = 0.95
_EXCLUDE_WORDS = ("gift", "grant", "inherit", "mortgage", "pre registration", "development", "lease")


def months_before(d: date, months: int) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 - months, 12)
    m += 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def is_eligible_sale(t: Transaction, building_key: str) -> bool:
    cfg = buildings.comp_pool(building_key)
    p = (t.procedure_en or "").strip().lower()
    allowed = frozenset(cfg["procedures"])
    # the exclusion words never veto a procedure the building's registry entry explicitly admits
    if p not in allowed or any(w in p for w in _EXCLUDE_WORDS if not any(w in a for a in allowed)):
        return False
    if t.building_key != building_key or (t.is_offplan and not cfg["include_offplan"]):
        return False
    if (t.prop_type_en or "").lower() != "unit" or (t.prop_sub_type_en or "").lower() != "flat":
        return False
    if t.usage_id is not None and t.usage_id != 1:
        return False
    if not (t.price_aed > 0 and t.area_sqm > 0):
        return False
    if is_partial_share(t):
        return False
    lo, hi = buildings.ppsf_bounds(building_key)
    return lo <= t.ppsf <= hi


def is_partial_share(t: Transaction) -> bool:
    pa = t.procedure_area_sqm
    return pa is not None and pa > 0 and pa < MIN_PROCEDURE_AREA_SHARE * t.area_sqm


def eligible_pool(transactions: list[Transaction], building_key: str, as_of: date) -> list[Transaction]:
    return [t for t in transactions if t.date <= as_of and is_eligible_sale(t, building_key)]


def select_comps(pool: list[Transaction], unit: UnitCard, as_of: date, months: int) -> list[Comp]:
    """Area within +-15 %, last `months` months up to and including as_of; same bedrooms when the unit's
    bedroom count is known (inferred or read from the document), otherwise by area alone."""
    start = months_before(as_of, months)
    out = []
    for t in pool:
        if not (start < t.date <= as_of) or (unit.bedrooms is not None and t.bedrooms != unit.bedrooms):
            continue
        diff = (t.area_sqm - unit.area_sqm) / unit.area_sqm * 100.0
        if abs(diff) > AREA_WINDOW_PCT:
            continue
        tier = "same_layout" if abs(diff) <= SAME_LAYOUT_PCT else "similar_area"
        out.append(Comp(t, tier, round(diff, 2)))
    out.sort(key=lambda c: (c.transaction.date, c.transaction.transaction_number), reverse=True)
    return out


# Bedroom inference from the building's own sales (the Title Deed does not state bedrooms).
INFER_TIERS_PCT = (SAME_LAYOUT_PCT, 5.0)   # area tiers tried in this order
INFER_MIN_SALES = 3
INFER_MIN_SHARE = 0.80


def infer_bedrooms(pool: list[Transaction], area_sqm: float, as_of: date) -> Optional[tuple[int, int, int, float]]:
    """Bedroom label of the building's eligible sales with nearly the same area.

    Tiers are tried tightest first. A tier with fewer than INFER_MIN_SALES sales is skipped (widen); a tier
    with enough sales decides: one label with at least INFER_MIN_SHARE -> (bedrooms, n_agree, n_total, tier_pct),
    otherwise ambiguous -> None (a wider tier is not allowed to overrule a tight one). Whole history up to
    as_of is used: a layout's bedroom label does not age.
    """
    for pct in INFER_TIERS_PCT:
        labels = [t.bedrooms for t in pool
                  if t.date <= as_of and t.bedrooms is not None
                  and abs(t.area_sqm - area_sqm) / area_sqm * 100.0 <= pct]
        if len(labels) < INFER_MIN_SALES:
            continue
        top = statistics.multimode(labels)[0]
        n = labels.count(top)
        return (top, n, len(labels), pct) if n / len(labels) >= INFER_MIN_SHARE else None
    return None


def percentile(values: list[float], q: float) -> float:
    """Linear-interpolation percentile (same as numpy default), q in [0,100]."""
    xs = sorted(values)
    if not xs:
        raise ValueError("empty")
    k = (len(xs) - 1) * q / 100.0
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def weighted_median(values: list[float], weights: list[float]) -> float:
    pairs = sorted(zip(values, weights))
    total = sum(w for _, w in pairs)
    acc = 0.0
    for i, (v, w) in enumerate(pairs):
        acc += w
        if acc > total / 2:
            return v
        if acc == total / 2:
            return (v + pairs[i + 1][0]) / 2
    return pairs[-1][0]


def weighted_percentile(values: list[float], weights: list[float], q: float) -> float:
    """Percentile over a sample where each value is repeated `weight` times (integer weights)."""
    expanded: list[float] = []
    for v, w in zip(values, weights):
        expanded.extend([v] * int(round(w)))
    return percentile(expanded, q)


def median(values: list[float]) -> float:
    return statistics.median(values)
