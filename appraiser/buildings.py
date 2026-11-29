"""Building registry: DLD matchers, aliases, sanity bounds.

Bounds are derived from the real DLD data in data/dld/<key>.csv (see docs/BACKTEST.md)
and are deliberately wider than the observed range: they catch OCR/units errors
(e.g. sq ft typed as sq m), not market opinions.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

BUILDINGS: dict[str, dict] = {
    "burj_khalifa": {
        "name_ru": "Бурдж-Халифа",
        "name_en": "Burj Khalifa",
        "dld": {
            # DLD AREA_EN is the whole Downtown district; the tower itself is identified by
            # parcel id or project name. A row matches if area matches AND (parcel OR project).
            "area_en": ["BURJ KHALIFA"],
            "area_id": None,  # server-side P_AREA_ID not discoverable (see docs); filter client-side
            "parcel_ids": [3450829],
            "project_names": ["BURJ KHALIFA TOWERS", "BURJ KHALIFA"],
        },
        "aliases": [
            "burj khalifa", "burj khalifa tower", "burj khalifa towers", "burj khalifa residences",
            "burj khalifa downtown", "burj khalifa downtown dubai", "burj khalifa - downtown dubai",
            "the burj khalifa", "khalifa tower", "برج خليفة", "برج خليفه",
            "бурдж халифа", "бурдж-халифа", "бурж халифа", "бурдж халифа",
        ],
        # Plausible AED per sq ft for a registered sale (observed 1.3k-6.5k in 2026 YTD, widened).
        "ppsf_bounds": (900.0, 8000.0),
        # Plausible area (m2) per bedroom count; widened beyond the observed min/max.
        "area_bounds_by_bedrooms": {
            0: (30.0, 75.0),
            1: (50.0, 160.0),
            2: (90.0, 260.0),
            3: (150.0, 420.0),
            4: (230.0, 700.0),
        },
        "floors": (1, 163),
        "unit_number_starts_with_floor": True,
        "community_en": "Downtown Dubai",
    },
    "terraces_marasi_drive": {
        "name_ru": "The Terraces, Marasi Drive (Business Bay)",
        "name_en": "The Terraces, Marasi Drive",
        "community_en": "Business Bay",
        # Identity in the DLD open data (all 2026 rows, checked 2026-11-29): PROJECT_EN "TERRACES MARASI DRIVE"
        # (PROJECT_AR "تيراسيس مراسي درايف"), AREA_EN "BUSINESS BAY", PARCEL_ID 3450661: 15 sales, one project
        # name on one parcel. NOT this building: "Rove Home Marasi Drive" (parcel 3450643, off-plan hotel
        # apartments), "The Terraces" in Sobha Heartland, Lake Terrace (JLT) and every other *Terraces* project.
        "dld": {
            "area_en": ["BUSINESS BAY"],
            "area_id": None,
            "parcel_ids": [3450661],
            "project_names": ["TERRACES MARASI DRIVE"],
        },
        # Only names that carry "Marasi Drive": "The Terraces" alone is the name of several unrelated projects.
        "aliases": [
            "terraces marasi drive", "the terraces marasi drive", "terraces at marasi drive",
            "the terraces at marasi drive", "marasi drive terraces", "the terraces by marasi drive",
            "تيراسيس مراسي درايف", "ذا تيراسيس مراسي درايف", "تيراسز مراسي درايف", "ذا تيراسز مراسي درايف",
            "террасес марази драйв", "терассес марази драйв", "террасы марази драйв", "зе террасес марази драйв",
        ],
        # the community may follow the name ("The Terraces, Marasi Drive, Business Bay, Dubai")
        "extra_generic_words": ["business", "bay"],
        # Observed 2026 resale ppsf 1.4k-2.4k here (Business Bay flats overall: p1 ~0.9k, p99 ~3.7k): wide on purpose.
        "ppsf_bounds": (900.0, 4500.0),
        # Business Bay flats overall (resale 2026, p1-p99, widened) and this building's own sales
        # (1BR 93-114 m2, 2BR 105-234 m2, one 4BR 1213 m2).
        "area_bounds_by_bedrooms": {
            0: (25.0, 110.0),
            1: (35.0, 170.0),
            2: (65.0, 300.0),
            3: (100.0, 450.0),
            4: (150.0, 1400.0),
        },
        "floors": (1, 80),   # not verified, not used by code
        # Comp pool: resale only (the default). This building has no developer / pre-registration sales in
        # the data (all 15 rows are "Sale"/"Delayed Sell", IS_OFFPLAN = 0), so nothing is mixed in.
    },
}

DEFAULT_AREA_BOUNDS = (25.0, 1500.0)

# Which registered sales make up the comp pool of a building. Default = open-market resale of a finished unit.
# A building may override it in its registry entry under "comp_pool"; if it admits anything but plain resale it
# MUST carry a "method_note": render.py prints it in every answer and the answer gate refuses an answer without it.
DEFAULT_COMP_POOL = {
    "procedures": ("sale", "delayed sell", "sale on payment plan"),
    "include_offplan": False,
    "method_note": None,
}


def comp_pool(building_key: str) -> dict:
    cfg = dict(DEFAULT_COMP_POOL)
    cfg.update(BUILDINGS.get(building_key, {}).get("comp_pool", {}))
    return cfg


def floor_from_unit_number(building_key: Optional[str], unit_number: Optional[str]) -> Optional[int]:
    """Floor from the unit number for buildings numbered floor+two digits (4506 -> 45); else None."""
    if not building_key or not unit_number or not BUILDINGS.get(building_key, {}).get("unit_number_starts_with_floor"):
        return None
    m = re.fullmatch(r"\d{3,4}", unit_number)
    return int(unit_number[:-2]) if m else None


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").casefold()
    s = re.sub(r"[\-–—_,.|/()]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_ALIAS_INDEX: dict[str, str] = {
    _norm(a): key for key, b in BUILDINGS.items() for a in (b["aliases"] + [b["name_en"], b["name_ru"]])
}


# Words that may surround a building alias without naming another building.
_GENERIC_WORDS = frozenset({
    "the", "tower", "towers", "residence", "residences", "residential", "building", "bldg",
    "apartment", "apartments", "downtown", "dubai", "uae", "united", "arab", "emirates",
})


def resolve_building(raw_name: Optional[str]) -> Optional[str]:
    """Map a building name as written in a document to a registry key, or None."""
    if not raw_name:
        return None
    n = _norm(raw_name)
    if not n:
        return None
    if n in _ALIAS_INDEX:
        return _ALIAS_INDEX[n]
    # Tolerate extra GENERIC words around an alias ("Burj Khalifa Residential Tower Dubai"), but nothing
    # else: "Burj Khalifa" is also the DLD name of the whole Downtown district, so "Burj Khalifa - Boulevard
    # Point" or "Burj Vista 1, Burj Khalifa" are OTHER buildings and must not get the tower's prices.
    for alias, key in sorted(_ALIAS_INDEX.items(), key=lambda kv: -len(kv[0])):
        if len(alias) < 8:
            continue
        rest, hits = re.subn(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", " ", n)
        allowed = _GENERIC_WORDS | set(BUILDINGS[key].get("extra_generic_words", ()))
        if hits and all(w in allowed for w in rest.split()):
            return key
    return None


def area_bounds(building_key: str, bedrooms: Optional[int]) -> tuple[float, float]:
    b = BUILDINGS.get(building_key, {})
    by = b.get("area_bounds_by_bedrooms", {})
    if bedrooms in by:
        return by[bedrooms]
    if bedrooms is None and by:      # bedrooms unknown: the widest plausible area over all layouts
        return (min(lo for lo, _ in by.values()), max(hi for _, hi in by.values()))
    return DEFAULT_AREA_BOUNDS


def ppsf_bounds(building_key: str) -> tuple[float, float]:
    return BUILDINGS[building_key]["ppsf_bounds"]


def row_matches(building_key: str, area_en, project_en, parcel_id) -> bool:
    """Does a raw DLD row (fields as in the API) belong to the building?"""
    d = BUILDINGS[building_key]["dld"]
    area_ok = (not d["area_en"]) or (str(area_en or "").strip().upper() in d["area_en"])
    if not area_ok:
        return False
    try:
        pid = int(parcel_id) if parcel_id is not None else None
    except (TypeError, ValueError):
        pid = None
    if pid is not None and pid in d["parcel_ids"]:
        return True
    return str(project_en or "").strip().upper() in d["project_names"]
