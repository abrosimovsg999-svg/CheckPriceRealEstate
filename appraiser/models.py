"""Shared data contracts. Every module talks through these types only.

Rules:
- All areas are stored in square metres (DLD native). Prices are AED.
- Price per sq ft is derived: ppsf = price / (area_sqm * SQFT_PER_SQM).
- Numbers shown to a broker come from these objects, never from an LLM.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional

SQFT_PER_SQM = 10.7639


@dataclass(frozen=True)
class Transaction:
    """One registered DLD sale, normalised."""
    transaction_number: str          # DLD id, unique key
    date: date                       # INSTANCE_DATE (date part)
    building_key: str                # registry key, e.g. "burj_khalifa"
    project_en: str                  # raw PROJECT_EN
    procedure_en: str                # raw PROCEDURE_EN, e.g. "Sale"
    price_aed: float                 # TRANS_VALUE
    area_sqm: float                  # ACTUAL_AREA
    bedrooms: Optional[int]          # 0 = studio, None = unknown; parsed from ROOMS_EN
    rooms_raw: str                   # raw ROOMS_EN
    is_offplan: bool
    prop_type_en: str                # "Unit" expected
    prop_sub_type_en: str            # "Flat" expected
    usage_id: Optional[int] = None   # 1 = residential
    # PROCEDURE_AREA: the area the registered procedure covers. Smaller than area_sqm when only a
    # share of the unit changed hands (price is then for the share, not for the whole unit).
    procedure_area_sqm: Optional[float] = None

    @property
    def ppsf(self) -> float:
        return self.price_aed / (self.area_sqm * SQFT_PER_SQM)


@dataclass
class UnitCard:
    """What we know about the unit being valued. No owner personal data, ever."""
    building_key: Optional[str]      # registry key or None if building not recognised
    building_raw: str                # building name as written in the document
    unit_number: Optional[str]
    floor: Optional[int]
    area_sqm: Optional[float]
    bedrooms: Optional[int]          # 0 = studio
    property_type: Optional[str]     # "apartment", ...
    doc_type: str                    # "title_deed" | "oqood" | "other" | "manual"
    source_file: Optional[str] = None
    extraction_warnings: list[str] = field(default_factory=list)
    # verbatim snippets from the document that back each field: {"area_sqm": "Area Sq Meter 101.82", ...}
    evidence: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Comp:
    """A transaction selected as an analogue, with the reason it qualified."""
    transaction: Transaction
    tier: str                        # "same_layout" (area within +-1.5%) | "similar_area"
    area_diff_pct: float             # signed, vs subject unit


@dataclass
class Estimate:
    """Result of the deterministic calculation.

    status:
      "ok"                 -> low/mid/high (core range) and wide_low/wide_high (possible range) are set
      "insufficient_data"  -> fewer than MIN_COMPS analogues even on the widened period; NO numbers
      "rejected"           -> unit card failed validation (see reasons); NO numbers
    """
    status: str
    unit: UnitCard
    as_of: date
    method: str = ""                 # method id, e.g. "v1_median_iqr"
    low_aed: Optional[float] = None
    mid_aed: Optional[float] = None
    high_aed: Optional[float] = None
    # low/high = core range (P25-P75 of comps' price per sq ft x area): the middle half of similar sales.
    # wide_low/wide_high = possible range (P10-P90): low/high always lie inside it.
    wide_low_aed: Optional[float] = None
    wide_high_aed: Optional[float] = None
    core_floored: bool = False       # core range widened to the minimum half-width (comps nearly identical)
    wide_floored: bool = False
    ppsf_low: Optional[float] = None
    ppsf_mid: Optional[float] = None
    ppsf_high: Optional[float] = None
    comps: list[Comp] = field(default_factory=list)
    period_months: int = 12          # 12, or 24 when widened
    period_widened: bool = False
    period_from: Optional[date] = None
    period_to: Optional[date] = None
    confidence: str = ""             # "A" | "B" | "C"
    confidence_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)       # e.g. stale data, wide spread
    notes: list[str] = field(default_factory=list)          # method notes (not warnings), e.g. weighting
    reasons: list[str] = field(default_factory=list)        # why insufficient / rejected
    data_last_transaction: Optional[date] = None            # newest sale in the dataset
    data_fetched_at: Optional[str] = None                   # ISO timestamp of the last DLD refresh
    # Where unit.bedrooms came from: "document" (stated there; also manual input), "inferred" (taken from
    # the building's sales with nearly the same area), "listings" (from asking listings of that area; the
    # site name is in bedrooms_source) or "area_only" (unknown: analogues chosen by area alone).
    bedrooms_basis: str = "document"
    bedrooms_source: str = ""
