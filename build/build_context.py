#!/usr/bin/env python3
"""Подложка района вокруг башни из OpenStreetMap -> site/context.json.

Вход: выгрузки OSM API (map.json по Downtown, coast.json по побережью, difc.json по DIFC).
Запуск: python3 build/build_context.py <каталог с map.json, coast.json, difc.json>
Координаты в метрах от центра башни: x — на восток, y — на север.
"""
import json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1]
OUT = os.path.join(ROOT, "site", "context.json")


def load(name):
    els = json.load(open(os.path.join(SRC, name), encoding="utf-8"))["elements"]
    nodes = {e["id"]: (e["lat"], e["lon"]) for e in els if e["type"] == "node"}
    ways = {e["id"]: e for e in els if e["type"] == "way"}
    rels = [e for e in els if e["type"] == "relation"]
    return nodes, ways, rels


nodes, ways, rels = load("map.json")
T = lambda e, k: e.get("tags", {}).get(k)
NAME = lambda e: T(e, "name:en") or T(e, "name")

tower = next(w for w in ways.values() if NAME(w) == "Burj Khalifa" and T(w, "building"))
tl = [nodes[n] for n in tower["nodes"]]
LAT0 = sum(p[0] for p in tl) / len(tl); LON0 = sum(p[1] for p in tl) / len(tl)
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574


def xy(p):
    return ((p[1] - LON0) * KX, (p[0] - LAT0) * KY)


def simplify(pts, tol):
    if len(pts) < 3:
        return pts
    def dp(a, b):
        if b <= a + 1:
            return []
        ax, ay = pts[a]; bx, by = pts[b]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-9
        best, bi = 0, None
        for i in range(a + 1, b):
            d = abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L
            if d > best:
                best, bi = d, i
        if best <= tol:
            return []
        return dp(a, bi) + [bi] + dp(bi, b)
    if pts[0] == pts[-1]:                      # замкнутое кольцо: режем по самой дальней от начала точке
        far_i = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
        keep = [0] + dp(0, far_i) + [far_i] + dp(far_i, len(pts) - 1) + [len(pts) - 1]
    else:
        keep = [0] + dp(0, len(pts) - 1) + [len(pts) - 1]
    return [pts[i] for i in keep]


def ring(w, nd=nodes, tol=1.5):
    pts = [xy(nd[n]) for n in w["nodes"] if n in nd]
    pts = simplify(pts, tol)
    return [[round(x, 1), round(y, 1)] for x, y in pts]


def rel_rings(r, role="outer"):
    """Собирает внешние кольца мультиполигона из его линий."""
    segs = [list(ways[m["ref"]]["nodes"]) for m in r["members"] if m["type"] == "way" and m.get("role", "outer") in (role, "") and m["ref"] in ways]
    out = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while cur[0] != cur[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[-2::-1]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                elif s[0] == cur[0]: cur = s[::-1][:-1] + cur
                else: continue
                segs.pop(i); changed = True; break
        if len(cur) >= 4:
            pts = simplify([xy(nodes[n]) for n in cur if n in nodes], 1.5)
            out.append([[round(x, 1), round(y, 1)] for x, y in pts])
    return out


def centroid(r):
    return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))


def height(e):
    h = T(e, "height")
    try:
        if h: return round(float(str(h).replace("m", "").strip()), 1), "height"
    except ValueError:
        pass
    lv = T(e, "building:levels")
    try:
        if lv: return round(float(lv) * 3.6, 1), "levels"
    except ValueError:
        pass
    return 10.0, "default"


water, parks, roads, bld, labels = [], [], [], [], []
for w in ways.values():
    if w["nodes"][0] == w["nodes"][-1]:
        if T(w, "natural") == "water": water.append(ring(w))
        if T(w, "leisure") in ("park", "garden"): parks.append(ring(w))
    hw = T(w, "highway")
    if hw in ("motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link", "secondary_link"):
        roads.append({"k": 2 if hw in ("motorway", "trunk", "primary") else 1, "p": ring(w, tol=2.5)})
for r in rels:
    if T(r, "natural") == "water": water += rel_rings(r)
    if T(r, "leisure") in ("park", "garden"): parks += rel_rings(r)

seen = 0
for e in list(ways.values()) + rels:
    if not T(e, "building") or T(e, "building") == "no": continue
    if e["type"] == "way" and e["nodes"][0] != e["nodes"][-1]: continue
    rings = [ring(e)] if e["type"] == "way" else rel_rings(e)
    for rg in rings:
        if len(rg) < 3: continue
        cx, cy = centroid(rg); dist = math.hypot(cx, cy)
        if e is tower or dist < 105: continue          # сама башня и её подиум рисуются моделью
        h, hs = height(e)
        bld.append({"p": rg, "h": h, "hs": hs, "n": NAME(e)}); seen += 1

WANT = [("The Dubai Mall", "Dubai Mall"), ("Dubai Opera", "Dubai Opera"), ("Souk Al Bahar", "Souk Al Bahar"), ("The Address - Downtown Dubai", "Address Downtown"),
        ("The Address - Sky View Tower 1", "Address Sky View"), ("Boulevard Plaza Tower 1", "Boulevard Plaza"), ("The Address - Dubai Mall", "Address Dubai Mall"),
        ("The Palace - Downtown Dubai", "The Palace"), ("Opera Grand", "Opera Grand"), ("Burj Vista Tower 1", "Burj Vista"), ("Grande Signature Residences", "Grande"),
        ("Address Residences Dubai Opera Tower 1", "Address Opera"), ("Il Primo", "Il Primo")]
for full, short in WANT:
    c = [b for b in bld if b["n"] == full]
    if c:
        b = max(c, key=lambda b: b["h"]); cx, cy = centroid(b["p"])
        labels.append({"t": short, "x": round(cx), "y": round(cy), "z": b["h"], "d": round(math.hypot(cx, cy)), "b": round(math.degrees(math.atan2(cx, cy)) % 360)})
for e in list(ways.values()) + rels:
    if NAME(e) == "Dubai Fountain" or (T(e, "name") == "برج بارك"):
        rg = (rel_rings(e) or [None])[0] if e["type"] == "relation" else ring(e)
        if rg:
            cx, cy = centroid(rg)
            labels.append({"t": "Dubai Fountain" if NAME(e) == "Dubai Fountain" else "Burj Park", "x": round(cx), "y": round(cy), "z": 0, "d": round(math.hypot(cx, cy)), "b": round(math.degrees(math.atan2(cx, cy)) % 360)})

# дальние ориентиры: направление и расстояние
far = []
cn, cw, _ = load("coast.json")
best = None
for w in cw.values():
    if T(w, "natural") == "coastline":
        for n in w["nodes"]:
            if n in cn and 25.205 <= cn[n][0] <= 25.233 and 55.230 <= cn[n][1] <= 55.264:
                x, y = xy(cn[n]); d = math.hypot(x, y)
                if best is None or d < best[0]: best = (d, x, y)
if best:
    far.append({"t": "Море (Персидский залив)", "d": round(best[0]), "b": round(math.degrees(math.atan2(best[1], best[2])) % 360), "src": "ближайшая точка береговой линии OSM в выгруженном участке"})
dn, dw, _ = load("difc.json")
g = [w for w in dw.values() if "Gate building" in str(NAME(w))]
if g:
    pts = [xy(dn[n]) for w in g for n in w["nodes"] if n in dn]
    x = sum(p[0] for p in pts) / len(pts); y = sum(p[1] for p in pts) / len(pts)
    far.append({"t": "DIFC (Gate)", "d": round(math.hypot(x, y)), "b": round(math.degrees(math.atan2(x, y)) % 360), "src": "DIFC Gate building, OSM"})

R = 1000
def clip(items, key=lambda i: i):
    return [i for i in items if any(math.hypot(p[0], p[1]) < R for p in key(i))]
out = {"origin": {"lat": round(LAT0, 6), "lon": round(LON0, 6)}, "radius": R,
       "attribution": "© OpenStreetMap contributors, ODbL", "fetched": "2026-11-29",
       "water": clip(water), "parks": clip(parks), "roads": clip(roads, key=lambda r: r["p"]),
       "buildings": [{"p": b["p"], "h": b["h"], "e": b["hs"] == "default"} for b in clip(bld, key=lambda b: b["p"])],
       "labels": [l for l in labels if l["d"] < R + 200], "far": far}
with open(OUT, "w", encoding="utf-8") as f:
    f.write(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print("water", len(out["water"]), "parks", len(out["parks"]), "roads", len(out["roads"]), "buildings", len(out["buildings"]),
      "default-height", sum(1 for b in out["buildings"] if b["e"]), "size", os.path.getsize(OUT))
for l in out["labels"]: print(l)
print(far)
