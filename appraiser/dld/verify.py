"""Source verification: do the stored transactions still match the live DLD API?

    python -m appraiser.dld.verify [--building KEY] [--n 5] [--seed 1]

Replaces the manual DXB Interact check (it blocks automated access and is built on the same DLD data).
For every building: N random stored transactions plus the 3 most recent ones are looked up again in the
live open-data API in a narrow date window around each sale, and compared field by field: price, area,
procedure area, rooms, procedure, date, project (and that the row still belongs to the building).

Exit code 0 = everything verifiable matched, 1 = any mismatch, missing row or API failure.
A sale registered in an earlier calendar year cannot be re-queried (the API serves only the current year):
it is reported as "не проверяемо" and is NOT a failure.
"""
from __future__ import annotations

import argparse
import random
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Callable, Optional

from appraiser import buildings
from appraiser.dld import fetch

WINDOW_DAYS = 3          # window = sale date -3 .. +3 days (the API "day" boundaries are not calendar days)
RECENT = 3               # always check the newest stored sales too
PRICE_TOL = 0.5          # AED
AREA_TOL = 0.006         # m2: stored values are rounded to 2 decimals

FIELD_RU = {"price": "цена", "area": "площадь", "procedure_area": "площадь процедуры", "rooms": "комнаты",
            "procedure": "процедура", "date": "дата", "project": "проект", "building": "здание"}


@dataclass
class Check:
    building: str
    transaction_number: str
    status: str                       # "ok" | "mismatch" | "missing" | "past_year"
    detail: str = ""
    diffs: list[tuple[str, str, str]] = field(default_factory=list)   # (field, stored, live)


def _num(v) -> Optional[float]:
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


def _same_num(a, b, tol: float) -> bool:
    x, y = _num(a), _num(b)
    if x is None or y is None:
        return x is None and y is None
    return abs(x - y) <= tol


def compare(stored: dict, live_row: dict, key: str) -> list[tuple[str, str, str]]:
    """Stored CSV row vs raw live API row -> list of (field, stored, live) that differ."""
    live = fetch.normalise(live_row, key)
    diffs: list[tuple[str, str, str]] = []
    if live is None:
        return [("price", str(stored.get("price_aed")), str(live_row.get("TRANS_VALUE")))]
    if not _same_num(stored.get("price_aed"), live["price_aed"], PRICE_TOL):
        diffs.append(("price", str(stored.get("price_aed")), str(live["price_aed"])))
    if not _same_num(stored.get("area_sqm"), live["area_sqm"], AREA_TOL):
        diffs.append(("area", str(stored.get("area_sqm")), str(live["area_sqm"])))
    if not _same_num(stored.get("procedure_area_sqm") or None, live["procedure_area_sqm"] or None, AREA_TOL):
        diffs.append(("procedure_area", str(stored.get("procedure_area_sqm")), str(live["procedure_area_sqm"])))
    for fld, col in (("rooms", "rooms_raw"), ("procedure", "procedure_en"), ("project", "project_en"), ("date", "date")):
        if str(stored.get(col) or "").strip() != str(live[col] or "").strip():
            diffs.append((fld, str(stored.get(col)), str(live[col])))
    if not buildings.row_matches(key, live_row.get("AREA_EN"), live_row.get("PROJECT_EN"), live_row.get("PARCEL_ID")):
        diffs.append(("building", key, f"{live_row.get('AREA_EN')} / {live_row.get('PROJECT_EN')}"))
    return diffs


def pick(rows: dict[str, dict], n: int, rng: random.Random) -> list[dict]:
    """The `RECENT` newest stored sales plus `n` random others (distinct), newest first."""
    ordered = sorted(rows.values(), key=lambda r: (r["date"], r["transaction_number"]), reverse=True)
    chosen = ordered[:RECENT]
    rest = ordered[RECENT:]
    chosen += rng.sample(rest, min(n, len(rest)))
    return sorted(chosen, key=lambda r: (r["date"], r["transaction_number"]), reverse=True)


def verify_building(key: str, n: int, today: date, data_dir, fetcher: Callable[[date, date], list[dict]],
                    rng: random.Random, cache: dict) -> list[Check]:
    rows = fetch.read_existing(key, data_dir)
    checks: list[Check] = []
    for r in pick(rows, n, rng):
        tn, d = r["transaction_number"], date.fromisoformat(r["date"])
        if d.year != today.year:
            checks.append(Check(key, tn, "past_year", f"{d.isoformat()}: API отдаёт только текущий год"))
            continue
        w = (d - timedelta(days=WINDOW_DAYS), min(d + timedelta(days=WINDOW_DAYS), today))
        if w not in cache:
            cache[w] = {x["TRANSACTION_NUMBER"]: x for x in fetcher(*w)}
        live = cache[w].get(tn)
        if live is None:
            checks.append(Check(key, tn, "missing",
                                f"{d.isoformat()}: в окне {w[0]}..{w[1]} API вернул {len(cache[w])} строк, этой сделки среди них нет"))
            continue
        diffs = compare(r, live, key)
        checks.append(Check(key, tn, "mismatch" if diffs else "ok", diffs=diffs))
    return checks


def run(keys: list[str], n: int = 5, today: Optional[date] = None, data_dir=fetch.DATA_DIR,
        fetcher: Callable[[date, date], list[dict]] = fetch.fetch_window, seed: Optional[int] = None) -> list[Check]:
    today = today or date.today()
    rng = random.Random(seed)
    cache: dict = {}
    out: list[Check] = []
    for k in keys:
        out += verify_building(k, n, today, data_dir, fetcher, rng, cache)
    return out


def format_report(checks: list[Check], keys: list[str], today: date) -> str:
    L = [f"Сверка с живым API DLD, {today.isoformat()}"]
    for k in keys:
        cs = [c for c in checks if c.building == k]
        name = buildings.BUILDINGS[k]["name_ru"]
        cnt = {s: sum(c.status == s for c in cs) for s in ("ok", "mismatch", "missing", "past_year")}
        L += ["", f"{name} ({k}): проверено {len(cs)}, совпало {cnt['ok']}, расхождений {cnt['mismatch']}, "
                  f"не найдено {cnt['missing']}, не проверяемо {cnt['past_year']}"]
        if not cs:
            L.append("  • в файле нет сделок")
        for c in cs:
            if c.status == "ok":
                L.append(f"  ✓ {c.transaction_number}: все поля совпали")
            elif c.status == "past_year":
                L.append(f"  – {c.transaction_number}: не проверяемо: API отдаёт только текущий год ({c.detail.split(':')[0]})")
            elif c.status == "missing":
                L.append(f"  ✗ {c.transaction_number}: СДЕЛКА НЕ НАЙДЕНА — {c.detail}")
            else:
                L.append(f"  ✗ {c.transaction_number}: РАСХОЖДЕНИЕ — "
                         + "; ".join(f"{FIELD_RU.get(f, f)}: у нас {a}, в API {b}" for f, a, b in c.diffs))
    bad = [c for c in checks if c.status in ("mismatch", "missing")]
    verified = sum(c.status == "ok" for c in checks)
    L.append("")
    if bad:
        L.append(f"ИТОГ: ПРОВЕРКА НЕ ПРОЙДЕНА — проблемных сделок: {len(bad)}. Не запускайте бота на этих данных, пока не разберётесь.")
    elif verified == 0:
        L.append("ИТОГ: расхождений нет, но ни одной сделки проверить не удалось (все из прошлых лет) — это не ошибка.")
    else:
        L.append(f"ИТОГ: проверка пройдена — сверено с API {verified}, расхождений нет.")
    return "\n".join(L)


def _store_result(path, rc: int, summary: str) -> None:
    """Remember the last verdict for the bot's /status. Best effort: never changes the exit code."""
    if path is None:
        return
    try:
        from datetime import datetime, timezone
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        path.write_text(f"{stamp} rc={rc} {summary[:300]}\n", encoding="utf-8")
    except OSError:
        pass


def main(argv=None, fetcher: Callable[[date, date], list[dict]] = fetch.fetch_window,
         today: Optional[date] = None, data_dir=fetch.DATA_DIR, result_path=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--building", default=None, help="registry key; default: all buildings")
    ap.add_argument("--n", type=int, default=5, help="random sales per building (the 3 newest are always added)")
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    keys = [a.building] if a.building else list(buildings.BUILDINGS)
    unknown = [k for k in keys if k not in buildings.BUILDINGS]
    if unknown:
        print(f"Неизвестное здание: {unknown[0]}", file=sys.stderr)
        return 1
    today = today or date.today()
    try:
        checks = run(keys, a.n, today, data_dir, fetcher, a.seed)
    except Exception as e:  # noqa: BLE001 - an unreachable API must be a visible failure, not a silent pass
        print(f"СВЕРКА НЕ ВЫПОЛНЕНА: не удалось получить данные API DLD ({type(e).__name__}: {e})", file=sys.stderr)
        _store_result(result_path, 1, f"не выполнена: {type(e).__name__}")
        return 1
    print(format_report(checks, keys, today))
    bad = [c for c in checks if c.status in ("mismatch", "missing")]
    _store_result(result_path, 1 if bad else 0, f"расхождений: {len(bad)} из {len(checks)} проверок")
    return 1 if bad else 0


if __name__ == "__main__":
    from appraiser import config
    sys.exit(main(result_path=config.LOG_DIR / "verify.last"))
