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
    },
}

DEFAULT_AREA_BOUNDS = (25.0, 1500.0)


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
        if hits and all(w in _GENERIC_WORDS for w in rest.split()):
            return key
    return None


def area_bounds(building_key: str, bedrooms: Optional[int]) -> tuple[float, float]:
    b = BUILDINGS.get(building_key, {})
    by = b.get("area_bounds_by_bedrooms", {})
    if bedrooms in by:
        return by[bedrooms]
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
