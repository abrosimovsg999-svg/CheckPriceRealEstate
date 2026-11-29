"""Journal: unit cards (units/<building>/<unit>.json) + estimate log (log/estimates.jsonl).

No owner personal data is stored: cards contain unit facts only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import statistics
import tempfile
import threading
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from . import config
from .models import Estimate, UnitCard

_lock = threading.Lock()


class JournalError(Exception):
    """Message is Russian and safe to show."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _card_dict(card: UnitCard) -> dict:
    """Only unit facts are persisted. `evidence` (verbatim document snippets) and free text from the
    document are dropped: a snippet can contain an owner's name, and nothing downstream needs it."""
    d = card.to_dict()
    d.pop("source_file", None)
    d.pop("evidence", None)
    if card.building_key:
        d["building_raw"] = card.building_key
        d["extraction_warnings"] = list(card.extraction_warnings)
    else:
        # unrecognised building: the raw string is free document text (it may carry an owner's name),
        # so it is not persisted at all
        d["building_raw"] = None
        d["extraction_warnings"] = [w for w in card.extraction_warnings if (card.building_raw or "\0") not in w]
    return d


def unit_id(card: UnitCard) -> str:
    if card.unit_number:
        return re.sub(r"[^A-Za-z0-9_-]", "_", card.unit_number)
    basis = f"{card.area_sqm}|{card.bedrooms}|{card.floor}"
    return "nounit_" + hashlib.sha1(basis.encode()).hexdigest()[:10]


def _unit_path(building_key: str, uid: str) -> Path:
    return Path(config.UNITS_DIR) / building_key / f"{uid}.json"


def _atomic_write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _read(path: Path) -> Optional[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _summary(est: Estimate, ts: str) -> dict:
    return {
        "ts": ts, "status": est.status, "method": est.method,
        "low_aed": est.low_aed, "mid_aed": est.mid_aed, "high_aed": est.high_aed,
        "wide_low_aed": est.wide_low_aed, "wide_high_aed": est.wide_high_aed,
        "comps": [c.transaction.transaction_number for c in est.comps],
        "period_from": est.period_from.isoformat() if est.period_from else None,
        "period_to": est.period_to.isoformat() if est.period_to else None,
        "period_months": est.period_months, "confidence": est.confidence,
        "data_fetched_at": est.data_fetched_at, "bedrooms_basis": est.bedrooms_basis,
    }


def record_estimate(card: UnitCard, est: Estimate, chat_id) -> None:
    ts = _now()
    entry = _summary(est, ts)
    with _lock:
        bk = card.building_key
        if bk:
            path = _unit_path(bk, unit_id(card))
            rec = _read(path) or {"building_key": bk, "unit_id": unit_id(card), "estimates": [], "sales": []}
            rec["card"] = _card_dict(card)
            rec["estimates"].append(entry)
            _atomic_write(path, rec)
        log_dir = Path(config.LOG_DIR)
        log_dir.mkdir(parents=True, exist_ok=True)
        line = {"ts": ts, "chat_id": chat_id, "card": _card_dict(card), **{k: v for k, v in entry.items() if k != "ts"}}
        with open(log_dir / "estimates.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")


def _find_unit(unit_number: str, building_key: Optional[str]) -> Optional[Path]:
    uid = re.sub(r"[^A-Za-z0-9_-]", "_", unit_number.strip().upper())
    root = Path(config.UNITS_DIR)
    dirs = [root / building_key] if building_key else sorted(p for p in root.glob("*") if p.is_dir())
    for d in dirs:
        if (d / f"{uid}.json").exists():
            return d / f"{uid}.json"
    return None


def record_sale(unit_number: str, price: float, sale_date: Optional[date] = None,
                building_key: Optional[str] = None) -> dict:
    """Attach the actual price; computes the error of the latest ok estimate."""
    if price <= 0:
        raise JournalError("Цена должна быть положительным числом.")
    with _lock:
        path = _find_unit(unit_number, building_key)
        if path is None:
            raise JournalError(f"По юниту {unit_number} оценок в журнале нет.")
        rec = _read(path)
        if rec is None:
            raise JournalError("Файл юнита повреждён.")
        ok = [e for e in rec.get("estimates", []) if e.get("status") == "ok"]
        sale = {"ts": _now(), "price_aed": price, "date": (sale_date or date.today()).isoformat()}
        if ok:
            est = ok[-1]
            sale.update(estimate_ts=est["ts"], mid_aed=est["mid_aed"],
                        error_pct=round((est["mid_aed"] - price) / price * 100, 2),
                        in_range=est["low_aed"] <= price <= est["high_aed"])
            if est.get("wide_low_aed") is not None and est.get("wide_high_aed") is not None:
                sale["in_wide_range"] = est["wide_low_aed"] <= price <= est["wide_high_aed"]
        rec.setdefault("sales", []).append(sale)
        _atomic_write(path, rec)
        log_dir = Path(config.LOG_DIR)
        log_dir.mkdir(parents=True, exist_ok=True)
        with open(log_dir / "sales.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"building_key": rec["building_key"], "unit_id": rec["unit_id"], **sale},
                               ensure_ascii=False) + "\n")
    return sale


def accuracy_report() -> dict:
    errs, in_range, in_wide, total_sales = [], [], [], 0
    for path in sorted(Path(config.UNITS_DIR).glob("*/*.json")):
        rec = _read(path) or {}
        for s in rec.get("sales", []):
            total_sales += 1
            if "error_pct" in s:
                errs.append(abs(s["error_pct"]))
                in_range.append(bool(s["in_range"]))
                if "in_wide_range" in s:
                    in_wide.append(bool(s["in_wide_range"]))
    n = len(errs)
    return {"sales": total_sales, "evaluated": n,
            "mean_abs_error_pct": round(sum(errs) / n, 2) if n else None,
            "median_abs_error_pct": round(statistics.median(errs), 2) if n else None,
            "in_range_pct": round(100 * sum(in_range) / n, 1) if n else None,
            "in_wide_pct": round(100 * sum(in_wide) / len(in_wide), 1) if in_wide else None}


def format_accuracy(r: dict) -> str:
    if not r["evaluated"]:
        return "Пока нет закрытых сделок для сверки. Добавляйте их командой /sold <юнит> <цена>."
    return (f"Сверка с реальными сделками: {r['evaluated']} шт.\n"
            f"Среднее отклонение середины от факта: {r['mean_abs_error_pct']}% (медиана {r['median_abs_error_pct']}%)\n"
            f"Цена попала в основной диапазон: {r['in_range_pct']}% случаев"
            + (f", в возможный: {r['in_wide_pct']}%" if r.get("in_wide_pct") is not None else ""))
