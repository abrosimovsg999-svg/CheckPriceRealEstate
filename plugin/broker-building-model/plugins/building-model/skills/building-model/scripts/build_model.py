#!/usr/bin/env python3
"""Assemble site/model.json from the unit registry, the level table and the footprint.

  python3 build_model.py --units work/units.csv --levels work/levels.csv --footprint work/footprint.json \
      --config work/config.json --out site/model.json [--listings work/listings.csv] [--stock work/stock.csv]

Column definitions: references/schemas.md. The script copies values; it never fills gaps.
Empty cells stay empty (null in the model) and the viewer shows them as "not stated".
"""
import argparse, csv, datetime, json, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("--units", required=True); ap.add_argument("--levels", required=True)
ap.add_argument("--footprint", required=True); ap.add_argument("--config", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--listings"); ap.add_argument("--stock")
a = ap.parse_args()

def rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
def num(v):
    try: return float(v) if v not in ("", None) else None
    except (ValueError, TypeError): return None
def die(m): print("ERROR:", m, file=sys.stderr); sys.exit(1)

cfg = json.load(open(a.config, encoding="utf-8"))
foot = json.load(open(a.footprint, encoding="utf-8"))
unit = cfg.get("area_unit", "sqm")
if unit not in ("sqm", "sqft"): die("config.area_unit must be sqm or sqft")
K = 10.7639104

levels = []
for r in rows(a.levels):
    if r.get("level", "") == "": die("levels.csv: empty level")
    try: k = int(r["level"])
    except ValueError: die("levels.csv: level must be an integer (use the label column for names like G or B1): %r" % r["level"])
    levels.append({"k": k, "label": r.get("label") or str(k), "cat": r.get("category") or "unknown", "use": r.get("use") or "",
                   "z0": num(r.get("elevation_m")), "zsrc": r.get("elevation_source") or "", "scale": num(r.get("scale")) or 1.0,
                   "conf": r.get("confidence") or "", "src": [s for s in (r.get("source") or "").split(" | ") if s], "notes": r.get("notes") or "", "units": []})
levels.sort(key=lambda l: l["k"])
if [l["k"] for l in levels] != list(range(levels[0]["k"], levels[-1]["k"] + 1)): die("levels.csv: levels must be contiguous integers without gaps")
# elevations: published anchors stay, gaps are interpolated and flagged
known = [(i, l["z0"]) for i, l in enumerate(levels) if l["z0"] is not None]
default_h = float(cfg.get("default_floor_height_m", 3.3))
if not known: known = [(next(i for i, l in enumerate(levels) if l["k"] >= 0) if any(l["k"] >= 0 for l in levels) else 0, 0.0)]
for i, l in enumerate(levels):
    if l["z0"] is not None: l["zi"] = False; continue
    lo = max([p for p in known if p[0] < i], default=None); hi = min([p for p in known if p[0] > i], default=None)
    if lo and hi: l["z0"] = lo[1] + (hi[1] - lo[1]) * (i - lo[0]) / (hi[0] - lo[0])
    elif lo: l["z0"] = lo[1] + default_h * (i - lo[0])
    else: l["z0"] = hi[1] - default_h * (hi[0] - i)
    l["zi"] = True
for i, l in enumerate(levels):
    l["z0"] = round(l["z0"], 2); l["z1"] = round(levels[i + 1]["z0"] if i + 1 < len(levels) else l["z0"] + default_h, 2)
    if l["z1"] <= l["z0"]: die("levels.csv: elevation does not increase at level %s" % l["label"])
by_k = {l["k"]: l for l in levels}

units, seen = [], set()
for r in rows(a.units):
    u = r.get("unit")
    if not u: die("units.csv: empty unit")
    if u in seen: die("units.csv: duplicate unit %s (key units by building id + number before this step)" % u)
    seen.add(u)
    try: f = int(r["floor"])
    except (KeyError, ValueError): die("units.csv: unit %s has no integer floor" % u)
    if f not in by_k: die("units.csv: unit %s is on level %s which is not in levels.csv" % (u, f))
    ar = num(r.get("area"))
    if ar is None or ar <= 0: die("units.csv: unit %s has no area; an area is required to draw the cell" % u)
    sqm = ar if unit == "sqm" else ar / K
    rec = {"u": u, "f": f, "p": r.get("position") or "", "kind": r.get("kind") or "flat", "beds": (int(num(r["bedrooms"])) if num(r.get("bedrooms", "")) is not None else None),
           "sqm": round(sqm, 2), "sqft": round(sqm * K), "src": r.get("source") or "", "extra": {}}
    for k, v in r.items():
        if k not in ("unit", "floor", "position", "kind", "bedrooms", "area", "source", "order") and v != "": rec["extra"][k] = v
    rec["_o"] = num(r.get("order"))
    units.append(rec); by_k[f]["units"].append(rec)
for l in levels:
    l["units"].sort(key=lambda x: (x["_o"] if x["_o"] is not None else 1e9, x["p"], x["u"]))
    l["units"] = [x["u"] for x in l["units"]]
for x in units: x.pop("_o")
units.sort(key=lambda x: (x["f"], x["p"], x["u"]))
ids = {x["u"] for x in units}

def attach(path, key, keep):
    if not path: return 0
    n = 0
    for r in rows(path):
        if r.get("unit") in ids:
            next(x for x in units if x["u"] == r["unit"]).setdefault(key, []).append({k: r[k] for k in keep if r.get(k)}); n += 1
    return n
nl = attach(a.listings, "lst", ("url", "title", "deal", "price", "view_text", "photo_observation", "photo_sector", "matches_registry"))
stock = []
if a.stock:
    for i, r in enumerate(rows(a.stock)):
        stock.append({"id": "s%02d" % (i + 1), "unit": r.get("unit") or None, "beds": r.get("bedrooms") or "", "area": num(r.get("area")), "price": num(r.get("price")), "note": r.get("note") or ""})

model = {"meta": {"name": cfg["name"], "city": cfg.get("city", ""), "generated": datetime.date.today().isoformat(), "area_unit": unit,
                  "currency": cfg.get("currency", ""), "sources": cfg.get("sources", []), "notes": cfg.get("notes", []),
                  "layout": cfg.get("layout", [{"from": levels[0]["k"], "to": levels[-1]["k"], "start_bearing": 0, "dir": 1, "basis": "schematic", "evidence": "Units are laid out in number order; position on the floor is not known."}]),
                  "footprint_source": foot.get("source", ""), "units_total": len(units), "listings_attached": nl},
         "categories": cfg.get("categories", {}), "footprint": foot["polygon"], "levels": levels, "units": units, "stock": stock}
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
json.dump(model, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("model: %d units on %d levels (%d levels with units), %d listings attached, %d stock rows -> %s" % (len(units), len(levels), sum(1 for l in levels if l["units"]), nl, len(stock), a.out))
print("interpolated elevations: %d of %d levels" % (sum(1 for l in levels if l["zi"]), len(levels)))
