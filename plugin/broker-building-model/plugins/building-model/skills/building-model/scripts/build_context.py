#!/usr/bin/env python3
"""District layer and building footprint from an OSM extract.

  python3 build_context.py work/map.json --lat <lat> --lon <lon> --out site/context.json --footprint work/footprint.json
      [--building-name "Exact OSM name"] [--radius 900] [--landmark "Name=Short label" ...]

Coordinates are metres from the building centre: x east, y north.
Landmarks: every named building taller than 80 m, every named park/water, plus any --landmark you pass.
Building heights come from the OSM `height` tag or `building:levels` x 3.6 m; where neither exists the
building gets 10 m and "e": true (estimate) - the viewer draws those fainter. Say this in the model.
"""
import argparse, json, math, os, sys

ap = argparse.ArgumentParser()
ap.add_argument("map"); ap.add_argument("--lat", type=float, required=True); ap.add_argument("--lon", type=float, required=True)
ap.add_argument("--out", required=True); ap.add_argument("--footprint", required=True)
ap.add_argument("--building-name"); ap.add_argument("--radius", type=float, default=900)
ap.add_argument("--landmark", action="append", default=[])
a = ap.parse_args()

els = json.load(open(a.map, encoding="utf-8"))["elements"]
nodes = {e["id"]: (e["lat"], e["lon"]) for e in els if e["type"] == "node"}
ways = {e["id"]: e for e in els if e["type"] == "way"}
rels = [e for e in els if e["type"] == "relation"]
T = lambda e, k: e.get("tags", {}).get(k)
NAME = lambda e: T(e, "name:en") or T(e, "name")
KX = 111320 * math.cos(math.radians(a.lat)); KY = 110574
LAT0, LON0 = a.lat, a.lon
def xy(p): return ((p[1] - LON0) * KX, (p[0] - LAT0) * KY)

def simplify(pts, tol):
    if len(pts) < 4: return pts
    def dp(i, j):
        if j <= i + 1: return []
        ax, ay = pts[i]; bx, by = pts[j]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-9
        best, bi = 0, None
        for k in range(i + 1, j):
            d = abs((pts[k][0] - ax) * dy - (pts[k][1] - ay) * dx) / L
            if d > best: best, bi = d, k
        return [] if best <= tol else dp(i, bi) + [bi] + dp(bi, j)
    if pts[0] == pts[-1]:
        f = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
        keep = [0] + dp(0, f) + [f] + dp(f, len(pts) - 1) + [len(pts) - 1]
    else:
        keep = [0] + dp(0, len(pts) - 1) + [len(pts) - 1]
    return [pts[i] for i in keep]

def ring(nids, tol=1.5):
    return [[round(x, 1), round(y, 1)] for x, y in simplify([xy(nodes[n]) for n in nids if n in nodes], tol)]

def rel_rings(r):
    segs = [list(ways[m["ref"]]["nodes"]) for m in r.get("members", []) if m["type"] == "way" and m.get("role", "outer") in ("outer", "") and m["ref"] in ways]
    out = []
    while segs:
        cur = segs.pop(0); changed = True
        while cur[0] != cur[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[-2::-1]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                elif s[0] == cur[0]: cur = s[::-1][:-1] + cur
                else: continue
                segs.pop(i); changed = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]: out.append(ring(cur))
    return out

def cen(r): return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
def area(r): return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2
def inside(r, x=0.0, y=0.0):
    c = False
    for i in range(len(r) - 1):
        (x1, y1), (x2, y2) = r[i], r[i + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def height(e):
    for k, f in (("height", 1.0), ("building:levels", 3.6)):
        v = T(e, k)
        try:
            if v: return round(float(str(v).replace("m", "").strip()) * f, 1), False
        except ValueError: pass
    return 10.0, True
def bearing(x, y): return round(math.degrees(math.atan2(x, y)) % 360)

water, parks, roads, blds = [], [], [], []
for w in ways.values():
    closed = w["nodes"][0] == w["nodes"][-1]
    if closed and T(w, "natural") == "water": water.append((ring(w["nodes"]), NAME(w)))
    if closed and T(w, "leisure") in ("park", "garden"): parks.append((ring(w["nodes"]), NAME(w)))
    hw = T(w, "highway")
    if hw in ("motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link"):
        roads.append({"k": 2 if hw in ("motorway", "trunk", "primary") else 1, "p": ring(w["nodes"], 2.5)})
    if closed and T(w, "building") and T(w, "building") != "no":
        h, est = height(w); blds.append({"p": ring(w["nodes"]), "h": h, "e": est, "n": NAME(w)})
for r in rels:
    for rg in rel_rings(r):
        if T(r, "natural") == "water": water.append((rg, NAME(r)))
        if T(r, "leisure") in ("park", "garden"): parks.append((rg, NAME(r)))
        if T(r, "building") and T(r, "building") != "no":
            h, est = height(r); blds.append({"p": rg, "h": h, "e": est, "n": NAME(r)})
blds = [b for b in blds if len(b["p"]) >= 4]

# the subject building: by name if given, else the footprint containing the pin, else the nearest
subj = None
if a.building_name:
    c = [b for b in blds if b["n"] == a.building_name]
    subj = max(c, key=lambda b: area(b["p"])) if c else None
    if not subj: print("WARNING: no building named %r in the extract; falling back to the pin" % a.building_name, file=sys.stderr)
if not subj:
    c = [b for b in blds if inside(b["p"])]
    subj = min(c, key=lambda b: area(b["p"])) if c else min(blds, key=lambda b: math.hypot(*cen(b["p"])))
cx, cy = cen(subj["p"])
foot = [[round(p[0] - cx, 1), round(p[1] - cy, 1)] for p in subj["p"]]
def shift(r): return [[round(p[0] - cx, 1), round(p[1] - cy, 1)] for p in r]
R = a.radius
near = lambda r: any(math.hypot(p[0], p[1]) < R for p in r)
others = [dict(b, p=shift(b["p"])) for b in blds if b is not subj and not inside(subj["p"], *cen(b["p"]))]
others = [b for b in others if near(b["p"])]
labels, seen = [], set()
want = dict(x.split("=", 1) if "=" in x else (x, x) for x in a.landmark)
for b in sorted(others, key=lambda b: -b["h"]):
    if b["n"] and b["n"] not in seen and (b["n"] in want or (b["h"] >= 80 and not b["e"])):
        seen.add(b["n"]); x, y = cen(b["p"])
        labels.append({"t": want.get(b["n"], b["n"]), "x": round(x), "y": round(y), "z": b["h"], "d": round(math.hypot(x, y)), "b": bearing(x, y)})
for rg, n in water + parks:
    if n and n not in seen:
        seen.add(n); x, y = cen(shift(rg))
        if math.hypot(x, y) < R: labels.append({"t": want.get(n, n), "x": round(x), "y": round(y), "z": 0, "d": round(math.hypot(x, y)), "b": bearing(x, y)})
out = {"origin": {"lat": LAT0, "lon": LON0}, "radius": R, "attribution": "(c) OpenStreetMap contributors, ODbL",
       "water": [shift(r) for r, _ in water if near(shift(r))], "parks": [shift(r) for r, _ in parks if near(shift(r))],
       "roads": [dict(r, p=shift(r["p"])) for r in roads if near(shift(r["p"]))],
       "buildings": [{"p": b["p"], "h": b["h"], "e": b["e"]} for b in others],
       "labels": ([l for l in labels if l["t"] in want.values()] + [l for l in labels if l["t"] not in want.values()])[:24], "far": []}
missing = [k for k in want if k not in seen]
if missing: print("WARNING: --landmark names not found in the extract (check exact OSM names): %s" % ", ".join(missing), file=sys.stderr)
for p in (a.out, a.footprint): os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump({"name": subj["n"], "osm_height_m": None if subj["e"] else subj["h"], "area_m2": round(area(foot)), "polygon": foot,
           "source": "OpenStreetMap building outline (volunteer-mapped, not surveyed)"}, open(a.footprint, "w", encoding="utf-8"), ensure_ascii=False)
print("subject:", subj["n"], "| footprint %d m2, %d points" % (area(foot), len(foot)))
print("context: %d buildings (%d with estimated height), %d water, %d parks, %d roads, %d landmarks" % (len(others), sum(b["e"] for b in others), len(out["water"]), len(out["parks"]), len(out["roads"]), len(out["labels"])))
for l in out["labels"]: print("  %-40s %4d m  bearing %3d" % (l["t"], l["d"], l["b"]))
