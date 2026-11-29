"""Read the local DLD dataset written by fetch.py."""
from __future__ import annotations

import csv
import json
import re
from datetime import date
from pathlib import Path
from typing import Optional

from appraiser.models import Transaction

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "dld"


def parse_bedrooms(rooms: Optional[str]) -> Optional[int]:
    """'Studio' -> 0, '2 B/R' -> 2, anything else -> None."""
    if not rooms:
        return None
    s = str(rooms).strip().lower()
    if s == "studio":
        return 0
    m = re.fullmatch(r"(\d+)\s*(?:b/?r|bed(?:room)?s?)", s)
    return int(m.group(1)) if m else None


def _float(v) -> Optional[float]:
    try:
        x = float(v)
        return x if x == x and x > 0 else None
    except (TypeError, ValueError):
        return None


def _int(v) -> Optional[int]:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def load_transactions(building_key: str, data_dir: Path = DATA_DIR) -> list[Transaction]:
    p = Path(data_dir) / f"{building_key}.csv"
    if not p.exists():
        return []
    out = []
    with p.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.append(Transaction(
                transaction_number=r["transaction_number"],
                date=date.fromisoformat(r["date"]),
                building_key=r["building_key"],
                project_en=r["project_en"],
                procedure_en=r["procedure_en"],
                price_aed=float(r["price_aed"]),
                area_sqm=float(r["area_sqm"]),
                bedrooms=_int(r["bedrooms"]),
                rooms_raw=r["rooms_raw"],
                is_offplan=r["is_offplan"] in ("1", "True", "true"),
                prop_type_en=r["prop_type_en"],
                prop_sub_type_en=r["prop_sub_type_en"],
                usage_id=_int(r["usage_id"]),
                procedure_area_sqm=_float(r.get("procedure_area_sqm")),
            ))
    out.sort(key=lambda t: (t.date, t.transaction_number))
    return out


def load_meta(building_key: str, data_dir: Path = DATA_DIR) -> dict:
    p = Path(data_dir) / f"{building_key}.meta.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))
