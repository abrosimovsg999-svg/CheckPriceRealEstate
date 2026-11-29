"""Pull Dubai Land Department sales and keep the ones that belong to a registered building.

    python -m appraiser.dld.fetch [--building KEY] [--months 60] [--full] [--merge-from old.csv]

Without --building ALL buildings of the registry (appraiser/buildings.py) are updated from ONE pull.
The open-data endpoint cannot filter by project (P_AREA_ID is not discoverable and AREA_EN is a whole
district), so every month of all-Dubai sales is pulled page by page (~145k rows, minutes) and filtered
client-side, once, for every building. Re-runs are incremental per building: the last 60 days after the
building's newest stored sale are re-pulled (the pull starts at the earliest of these) and merged by
transaction number (`--full` re-pulls the whole period). The data gate below applies to each building
separately: one failing building leaves its own files untouched, the others are still written, exit code 1.

Facts about the API checked live (2026-11-29), which the code relies on:
  * It serves ONLY the current calendar year. A window in a previous year returns HTTP 200 with zero
    rows. So rows already stored are never dropped: the file is the only copy of past years, and every
    run writes old + new merged by transaction number. In January the pull legitimately brings almost
    nothing and that is not an error.
  * The date filter is not INSTANCE_DATE: a "day" runs from the previous working day's close (~15:15,
    Friday ~11:45) to this day's close, and a window that STARTS on a non-working day silently loses
    the sales registered between the last close and that day (seen: a window starting Sat 2026-08-01
    lost a Burj Khalifa sale of Fri 2026-07-31 18:43). Windows therefore overlap by OVERLAP_DAYS so
    every boundary lies inside a neighbouring window.

DATA GATE (exit code 1 on any failure, the old file is never touched):
  * every raw row must carry the expected schema, and a window must return as many rows as it announced,
  * no stored row may disappear (merged = old + new),
  * written to a temp file then atomically renamed; <key>.meta.json written the same way.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional

from appraiser import buildings
from appraiser.dld.store import parse_bedrooms

API_URL = "https://gateway.dubailand.gov.ae/open-data/transactions"
PAGE = 2000
REFETCH_DAYS = 60
OVERLAP_DAYS = 7
DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "dld"

HEADERS = {
    "Content-Type": "application/json; charset=utf-8",
    "Origin": "https://dubailand.gov.ae",
    "Referer": "https://dubailand.gov.ae/",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
}

REQUIRED_FIELDS = (
    "TRANSACTION_NUMBER", "INSTANCE_DATE", "PROCEDURE_EN", "TRANS_VALUE", "ACTUAL_AREA",
    "ROOMS_EN", "PROP_TYPE_EN", "PROP_SB_TYPE_EN", "USAGE_ID", "IS_OFFPLAN", "AREA_EN",
    "PROJECT_EN", "PARCEL_ID", "TOTAL",
)

CSV_COLUMNS = [
    "transaction_number", "date", "building_key", "project_en", "procedure_en", "price_aed",
    "area_sqm", "bedrooms", "rooms_raw", "is_offplan", "prop_type_en", "prop_sub_type_en",
    "usage_id", "parcel_id", "area_en", "procedure_area_sqm", "parking", "instance_datetime",
]


class DataGateError(Exception):
    pass


# ---------------------------------------------------------------- HTTP

def _post(body: dict, retries: int = 5, timeout: int = 120) -> list[dict]:
    data = json.dumps(body).encode()
    last: Optional[Exception] = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(API_URL, data=data, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                payload = json.load(r)
            resp = payload.get("response") if isinstance(payload, dict) else None
            if not isinstance(resp, dict) or not isinstance(resp.get("result"), list):
                raise DataGateError(f"unexpected response shape: {str(payload)[:200]}")
            return resp["result"]
        except DataGateError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError, OSError) as e:
            last = e
            time.sleep(min(60, 2 ** attempt * 2))
    raise DataGateError(f"DLD API failed after {retries} attempts: {last}")


def fetch_window(d_from: date, d_to: date, pace: float = 1.0,
                 post: Callable[[dict], list[dict]] = _post) -> list[dict]:
    """All sales rows (all of Dubai) between two dates inclusive."""
    rows: list[dict] = []
    skip = 0
    announced: Optional[int] = None
    while True:
        body = {
            "P_FROM_DATE": d_from.strftime("%m/%d/%Y"), "P_TO_DATE": d_to.strftime("%m/%d/%Y"),
            "P_GROUP_ID": "1", "P_IS_OFFPLAN": "", "P_IS_FREE_HOLD": "", "P_AREA_ID": "",
            "P_USAGE_ID": "", "P_PROP_TYPE_ID": "", "P_TAKE": str(PAGE), "P_SKIP": str(skip),
            "P_SORT": "TRANSACTION_NUMBER_ASC",
        }
        page = post(body)
        validate_rows(page)
        if announced is None and page:
            try:
                announced = int(page[0]["TOTAL"])
            except (TypeError, ValueError):
                announced = None
        rows.extend(page)
        if len(page) < PAGE:
            break
        skip += PAGE
        time.sleep(pace)
    if announced is not None and len(rows) < announced:
        raise DataGateError(f"window {d_from}..{d_to}: got {len(rows)} rows, API announced {announced}")
    return rows


def month_windows(start: date, end: date, overlap_days: int = 0) -> list[tuple[date, date]]:
    """Calendar-month windows; with overlap_days each window starts that many days early."""
    out = []
    cur = date(start.year, start.month, 1)
    while cur <= end:
        nxt = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
        out.append((max(cur, start) - timedelta(days=overlap_days), min(nxt - timedelta(days=1), end)))
        cur = nxt
    return out


# ---------------------------------------------------------------- validation / normalisation

def validate_rows(rows: Iterable[dict]) -> None:
    for r in rows:
        if not isinstance(r, dict):
            raise DataGateError("row is not an object")
        missing = [f for f in REQUIRED_FIELDS if f not in r]
        if missing:
            raise DataGateError(f"schema changed, missing fields {missing}")


def _f(v) -> Optional[float]:
    try:
        x = float(v)
        return x if x == x else None
    except (TypeError, ValueError):
        return None


def normalise(row: dict, building_key: str) -> Optional[dict]:
    """Raw API row -> CSV dict, or None if unusable (missing date/price/area)."""
    price, area = _f(row.get("TRANS_VALUE")), _f(row.get("ACTUAL_AREA"))
    try:
        dt = datetime.fromisoformat(str(row["INSTANCE_DATE"])[:19])
    except ValueError:
        return None
    if not price or price <= 0 or not area or area <= 0:
        return None
    rooms = row.get("ROOMS_EN") or ""
    bed = parse_bedrooms(rooms)
    return {
        "transaction_number": str(row["TRANSACTION_NUMBER"]),
        "date": dt.date().isoformat(),
        "building_key": building_key,
        "project_en": row.get("PROJECT_EN") or "",
        "procedure_en": row.get("PROCEDURE_EN") or "",
        "price_aed": f"{price:.2f}".rstrip("0").rstrip("."),
        "area_sqm": f"{area:.2f}".rstrip("0").rstrip("."),
        "bedrooms": "" if bed is None else bed,
        "rooms_raw": rooms,
        "is_offplan": 1 if row.get("IS_OFFPLAN") in (1, "1", True) else 0,
        "prop_type_en": row.get("PROP_TYPE_EN") or "",
        "prop_sub_type_en": row.get("PROP_SB_TYPE_EN") or "",
        "usage_id": "" if row.get("USAGE_ID") is None else row.get("USAGE_ID"),
        "parcel_id": "" if row.get("PARCEL_ID") is None else row.get("PARCEL_ID"),
        "area_en": row.get("AREA_EN") or "",
        "procedure_area_sqm": row.get("PROCEDURE_AREA") if row.get("PROCEDURE_AREA") is not None else "",
        "parking": row.get("PARKING") or "",
        "instance_datetime": str(row["INSTANCE_DATE"]),
    }


def select_building_rows(raw: Iterable[dict], building_key: str) -> list[dict]:
    out = []
    for r in raw:
        if buildings.row_matches(building_key, r.get("AREA_EN"), r.get("PROJECT_EN"), r.get("PARCEL_ID")):
            n = normalise(r, building_key)
            if n:
                out.append(n)
    return out


def merge(old: dict[str, dict], new: Iterable[dict]) -> dict[str, dict]:
    """Merge by transaction_number; the newer pull wins."""
    merged = dict(old)
    for r in new:
        merged[r["transaction_number"]] = {k: str(r.get(k, "")) for k in CSV_COLUMNS}
    return merged


# ---------------------------------------------------------------- files

def csv_path(key: str, data_dir: Path = DATA_DIR) -> Path:
    return data_dir / f"{key}.csv"


def read_existing(key: str, data_dir: Path = DATA_DIR) -> dict[str, dict]:
    p = csv_path(key, data_dir)
    if not p.exists():
        return {}
    with p.open(newline="", encoding="utf-8") as f:
        return {r["transaction_number"]: r for r in csv.DictReader(f)}


def _atomic_write(path: Path, writer: Callable) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer(f)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_dataset(key: str, merged: dict[str, dict], old_count: int, data_dir: Path = DATA_DIR,
                  now: Optional[datetime] = None, required_ids: Optional[Iterable[str]] = None) -> dict:
    """Gate + atomic replace. Raises DataGateError and leaves the old files alone."""
    if len(merged) < old_count:
        raise DataGateError(f"new dataset has fewer rows ({len(merged)}) than existing ({old_count}); refusing to replace")
    if required_ids is not None and not set(required_ids) <= set(merged):
        lost = sorted(set(required_ids) - set(merged))
        raise DataGateError(f"{len(lost)} stored transactions would disappear (e.g. {lost[:3]}); refusing to replace")
    if not merged:
        raise DataGateError("no rows for building; refusing to write an empty dataset")
    rows = sorted(merged.values(), key=lambda r: (r["date"], r["transaction_number"]))
    for r in rows:
        if not r["date"] or not r["price_aed"] or not r["area_sqm"]:
            raise DataGateError(f"invalid row {r.get('transaction_number')}")

    def w(f):
        wr = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        wr.writeheader()
        wr.writerows(rows)

    _atomic_write(csv_path(key, data_dir), w)
    meta = {
        "building_key": key,
        "fetched_at": (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat(),
        "row_count": len(rows),
        "min_date": rows[0]["date"],
        "max_date": rows[-1]["date"],
        "source": API_URL,
    }
    _atomic_write(data_dir / f"{key}.meta.json", lambda f: f.write(json.dumps(meta, indent=2) + "\n"))
    return meta


# ---------------------------------------------------------------- driver

def classify_rows(raw: Iterable[dict], keys: Iterable[str]) -> dict[str, list[dict]]:
    """Raw all-Dubai rows -> {building key: normalised CSV rows}. A row that two registry entries both claim
    is a registry error (their matchers must be disjoint): the gate stops instead of guessing."""
    keys = list(keys)
    out: dict[str, list[dict]] = {k: [] for k in keys}
    for r in raw:
        hit = [k for k in keys if buildings.row_matches(k, r.get("AREA_EN"), r.get("PROJECT_EN"), r.get("PARCEL_ID"))]
        if len(hit) > 1:
            raise DataGateError(f"row {r.get('TRANSACTION_NUMBER')} matches several buildings {hit}: fix the registry")
        if hit:
            n = normalise(r, hit[0])
            if n:
                out[hit[0]].append(n)
    return out


def run_many(keys: Iterable[str], months: int = 60, today: Optional[date] = None, data_dir: Path = DATA_DIR,
             fetcher: Callable[[date, date], list[dict]] = fetch_window, workers: int = 3,
             dump_area_rows: Optional[Path] = None, log=print, full: bool = False) -> tuple[dict, dict]:
    """One pull of the all-Dubai windows for all `keys`; the gate and the write are per building.
    Returns ({key: meta}, {key: error message}). A failed pull raises before anything is written."""
    keys = list(keys)
    for key in keys:
        if key not in buildings.BUILDINGS:
            raise DataGateError(f"unknown building {key}")
    today = today or date.today()
    full_start = today - timedelta(days=months * 31)
    year_start = max(full_start, date(today.year, 1, 1))   # nothing before 1 January can be served
    old: dict[str, dict] = {}
    starts = []
    for key in keys:
        old[key] = read_existing(key, data_dir)
        if old[key] and not full:
            # incremental: re-pull the tail. (The API has no history before 1 January of this year, so a
            # "shallow" file is normal and must not trigger a full pull on every run.)
            st = max(date.fromisoformat(max(r["date"] for r in old[key].values())) - timedelta(days=REFETCH_DAYS), full_start)
            starts.append(min(st, today))
        else:
            starts.append(year_start)
    start = min(starts)
    windows = month_windows(start, today, OVERLAP_DAYS)
    log(f"pulling {len(windows)} windows {windows[0][0]}..{today} for {len(keys)} building(s): "
        + ", ".join(f"{k} ({len(old[k])} rows)" for k in keys))

    def one(w):
        raw = fetcher(*w)
        log(f"  {w[0]}..{w[1]}: {len(raw)} rows")
        return raw

    new: dict[str, list[dict]] = {k: [] for k in keys}
    area_rows: list[dict] = []
    areas = {a for k in keys for a in buildings.BUILDINGS[k]["dld"]["area_en"]}
    with ThreadPoolExecutor(workers) as ex:
        for raw in ex.map(one, windows):
            for k, rows in classify_rows(raw, keys).items():
                new[k].extend(rows)
            if dump_area_rows:
                area_rows.extend(r for r in raw if str(r.get("AREA_EN") or "").upper() in areas)
    if dump_area_rows:
        dump_area_rows.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in area_rows))
    metas: dict[str, dict] = {}
    errors: dict[str, str] = {}
    for key in keys:
        try:
            merged = merge(old[key], new[key])
            meta = write_dataset(key, merged, len(old[key]), data_dir, required_ids=old[key].keys())
        except DataGateError as e:
            errors[key] = str(e)
            log(f"{key}: DATA GATE FAILED: {e}")
            continue
        metas[key] = meta
        log(f"{key}: wrote {meta['row_count']} rows {meta['min_date']}..{meta['max_date']} "
            f"(new: {len(merged) - len(old[key])}, pulled for the building: {len(new[key])})")
    return metas, errors


def run(key: str, months: int = 60, today: Optional[date] = None, data_dir: Path = DATA_DIR,
        fetcher: Callable[[date, date], list[dict]] = fetch_window, workers: int = 3,
        dump_area_rows: Optional[Path] = None, log=print, full: bool = False) -> dict:
    """One building (a pull is still one all-Dubai pull). Raises DataGateError if the gate fails."""
    metas, errors = run_many([key], months, today, data_dir, fetcher, workers, dump_area_rows, log, full)
    if errors:
        raise DataGateError(errors[key])
    return metas[key]


def merge_from(key: str, other_csv: Path, data_dir: Path = DATA_DIR, log=print) -> dict:
    """Union the current file with another copy (e.g. a backup taken before `git pull` replaced it).
    Rows present in both keep the current file's version. Nothing is ever dropped."""
    cur = read_existing(key, data_dir)
    with Path(other_csv).open(newline="", encoding="utf-8") as f:
        other = {r["transaction_number"]: {k: r.get(k, "") or "" for k in CSV_COLUMNS} for r in csv.DictReader(f)
                 if r.get("transaction_number") and r.get("building_key") == key}
    merged = {**other, **cur}
    fetched = None   # a merge is not a fetch: keep the recorded refresh time
    try:
        fetched = datetime.fromisoformat(json.loads((data_dir / f"{key}.meta.json").read_text())["fetched_at"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    meta = write_dataset(key, merged, len(cur), data_dir, now=fetched, required_ids=set(cur) | set(other))
    log(f"merged {other_csv}: {len(cur)} + {len(set(other) - set(cur))} restored = {meta['row_count']} rows")
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--building", default=None, help="registry key; default: all buildings of the registry")
    ap.add_argument("--months", type=int, default=60)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--dump-area-rows", type=Path, default=None, help="debug: save all raw rows of the DLD area")
    ap.add_argument("--full", action="store_true", help="re-pull everything the API still serves (this calendar year)")
    ap.add_argument("--merge-from", type=Path, default=None,
                    help="no network: union the current file with another copy of the CSV, then exit")
    a = ap.parse_args(argv)
    try:
        if a.merge_from:
            if not a.building:
                ap.error("--merge-from needs --building")
            merge_from(a.building, a.merge_from)
            return 0
        keys = [a.building] if a.building else list(buildings.BUILDINGS)
        _, errors = run_many(keys, a.months, workers=a.workers, dump_area_rows=a.dump_area_rows, full=a.full)
        if errors:
            for k, msg in errors.items():
                print(f"DATA GATE FAILED [{k}]: {msg}", file=sys.stderr)
            return 1
    except DataGateError as e:
        print(f"DATA GATE FAILED: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001 - any failure must surface as non-zero exit
        print(f"FETCH FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
