#!/usr/bin/env python3
"""Широкая подложка: район башни до побережья из плиток OpenStreetMap -> site/context.json.

Запуск: python3 build/build_context_wide.py <каталог с t_*.json>
Координаты в метрах от центра башни: x — на восток, y — на север.
Море строится из линий natural=coastline по правилу OSM «вода справа от направления линии».
"""
import glob, json, math, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1]
OUT = os.path.join(ROOT, "site", "context.json")
W, E, S, N = 55.232, 55.300, 25.170, 25.236          # границы выгрузки
NEAR = 1600                                          # ближе — все здания; дальше — только высотные

nodes, ways, rels, tagged_nodes = {}, {}, {}, []
for fn in sorted(glob.glob(os.path.join(SRC, "t_*.json"))):
    for e in json.load(open(fn, encoding="utf-8"))["elements"]:
        if e["type"] == "node":
            if e["id"] not in nodes and e.get("tags"): tagged_nodes.append(e)
            nodes[e["id"]] = (e["lat"], e["lon"])
        elif e["type"] == "way": ways[e["id"]] = e
        else: rels[e["id"]] = e
T = lambda e, k: e.get("tags", {}).get(k)
NAME = lambda e: T(e, "name:en") or T(e, "name")
tower = next(w for w in ways.values() if NAME(w) == "Burj Khalifa" and T(w, "building"))
tl = [nodes[n] for n in tower["nodes"]]
LAT0 = sum(p[0] for p in tl) / len(tl); LON0 = sum(p[1] for p in tl) / len(tl)
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
def xy(p): return ((p[1] - LON0) * KX, (p[0] - LAT0) * KY)
X0, Y0 = xy((S, W)); X1, Y1 = xy((N, E))             # прямоугольник выгрузки в метрах


def simplify(pts, tol):
    if len(pts) < 4: return pts
    keep = set([0, len(pts) - 1]); stack = []
    if pts[0] == pts[-1]:
        f = max(range(len(pts)), key=lambda i: (pts[i][0] - pts[0][0]) ** 2 + (pts[i][1] - pts[0][1]) ** 2)
        keep.add(f); stack += [(0, f), (f, len(pts) - 1)]
    else: stack.append((0, len(pts) - 1))
    while stack:
        a, b = stack.pop()
        if b <= a + 1: continue
        ax, ay = pts[a]; bx, by = pts[b]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1e-9
        best, bi = 0, None
        for i in range(a + 1, b):
            d = abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L
            if d > best: best, bi = d, i
        if best > tol: keep.add(bi); stack += [(a, bi), (bi, b)]
    return [pts[i] for i in sorted(keep)]
def rnd(pts): return [[round(x, 1), round(y, 1)] for x, y in pts]
def ring(nids, tol=1.5): return rnd(simplify([xy(nodes[n]) for n in nids if n in nodes], tol))
def join(segs):
    """Склеивает линии по общим концевым узлам, сохраняя направление."""
    segs = [list(s) for s in segs]; out = []
    while segs:
        cur = segs.pop(0); ch = True
        while ch and cur[0] != cur[-1]:
            ch = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                else: continue
                segs.pop(i); ch = True; break
        out.append(cur)
    return out
def rel_rings(r):
    segs = [list(ways[m["ref"]]["nodes"]) for m in r.get("members", []) if m["type"] == "way" and m.get("role", "outer") in ("outer", "") and m["ref"] in ways]
    res = []
    while segs:
        cur = segs.pop(0); ch = True
        while cur[0] != cur[-1] and ch:
            ch = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[-2::-1]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                elif s[0] == cur[0]: cur = s[::-1][:-1] + cur
                else: continue
                segs.pop(i); ch = True; break
        if len(cur) >= 4 and cur[0] == cur[-1]: res.append(ring(cur))
    return res
def cen(r): return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
def area(r): return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2
def inbox(p): return X0 - 1e-6 <= p[0] <= X1 + 1e-6 and Y0 - 1e-6 <= p[1] <= Y1 + 1e-6
def pin(poly, x, y):
    c = False
    for i in range(len(poly) - 1):
        (x1, y1), (x2, y2) = poly[i], poly[i + 1]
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

# ------------------------------------------------------------------ море из береговых линий
def clip_seg(p, q):
    """Отрезок, обрезанный прямоугольником (Лианг — Барски)."""
    dx, dy = q[0] - p[0], q[1] - p[1]; t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - X0), (dx, X1 - p[0]), (-dy, p[1] - Y0), (dy, Y1 - p[1])):
        if abs(pp) < 1e-12:
            if qq < 0: return None
        else:
            t = qq / pp
            if pp < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
    if t0 > t1: return None
    return (p[0] + dx * t0, p[1] + dy * t0), (p[0] + dx * t1, p[1] + dy * t1)
def bparam(p):
    """Положение точки на границе прямоугольника: по часовой стрелке от северо-западного угла."""
    x, y = p; w, h = X1 - X0, Y1 - Y0
    if abs(y - Y1) < 0.5: return x - X0
    if abs(x - X1) < 0.5: return w + (Y1 - y)
    if abs(y - Y0) < 0.5: return w + h + (X1 - x)
    return 2 * w + h + (y - Y0)
PER = 2 * ((X1 - X0) + (Y1 - Y0))
CORN = [(0.0, (X0, Y1)), (X1 - X0, (X1, Y1)), ((X1 - X0) + (Y1 - Y0), (X1, Y0)), (2 * (X1 - X0) + (Y1 - Y0), (X0, Y0))]

coast = join([w["nodes"] for w in ways.values() if T(w, "natural") == "coastline"])
islands, opens = [], []
for ch in coast:
    pts = [xy(nodes[n]) for n in ch if n in nodes]
    if len(pts) < 2: continue
    if ch[0] == ch[-1] and all(inbox(p) for p in pts):
        islands.append(pts); continue
    cur = []
    for a, b in zip(pts, pts[1:]):
        c = clip_seg(a, b)
        if not c:
            if len(cur) > 1: opens.append(cur)
            cur = []; continue
        if not cur: cur = [c[0]]
        elif math.hypot(cur[-1][0] - c[0][0], cur[-1][1] - c[0][1]) > 0.01:
            if len(cur) > 1: opens.append(cur)
            cur = [c[0]]
        cur.append(c[1])
        if math.hypot(c[1][0] - b[0], c[1][1] - b[1]) > 0.01:      # вышли за границу
            if len(cur) > 1: opens.append(cur)
            cur = []
    if len(cur) > 1: opens.append(cur)
onb = lambda p: abs(p[0] - X0) < 0.5 or abs(p[0] - X1) < 0.5 or abs(p[1] - Y0) < 0.5 or abs(p[1] - Y1) < 0.5
opens = [c for c in opens if onb(c[0]) and onb(c[-1])]

def assemble(direction):
    """direction=+1: от конца линии идём по границе по часовой стрелке до начала следующей линии."""
    left = list(range(len(opens))); polys = []
    while left:
        i0 = left.pop(0); poly = list(opens[i0]); cur = i0
        for _ in range(len(opens) + 2):
            te = bparam(opens[cur][-1])
            cand = [(((bparam(opens[j][0]) - te) * direction) % PER, j) for j in left + [i0]]
            d, nxt = min(cand)
            for tc, cp in (CORN if direction > 0 else CORN[::-1]):
                dc = ((tc - te) * direction) % PER
                if 0 < dc < d: poly.append(cp)
            if direction < 0:
                tail = [cp for tc, cp in CORN if 0 < ((tc - te) * direction) % PER < d]
                tail.sort(key=lambda cp: ((bparam(cp) - te) * direction) % PER)
                poly = poly[:len(poly) - len(tail)] + tail
            if nxt == i0: break
            left.remove(nxt); poly += opens[nxt]; cur = nxt
        poly.append(poly[0]); polys.append(poly)
    return polys
SEA_PROBE = (X0 + 30, Y1 - 30)                       # северо-западный угол выгрузки лежит в заливе
best = None
for d in (1, -1):
    ps = assemble(d)
    ok = any(pin(p, *SEA_PROBE) for p in ps) and not any(pin(p, 0, 0) for p in ps)
    if ok: best = ps; break
if best is None: raise SystemExit("не удалось собрать полигон моря: проверьте береговые линии")
sea = [rnd(simplify(p, 4)) for p in best if area(p) > 2000]
isl = [rnd(simplify(p + [p[0]] if p[0] != p[-1] else p, 3)) for p in islands if len(p) > 3]

# ------------------------------------------------------------------ остальное
water, parks, beach, roads, blds = [], [], [], [], []
for w in ways.values():
    closed = w["nodes"][0] == w["nodes"][-1]
    if closed and T(w, "natural") == "water": water.append(ring(w["nodes"], 2))
    if closed and T(w, "leisure") in ("park", "garden"): parks.append(ring(w["nodes"], 2))
    if closed and T(w, "natural") == "beach": beach.append(ring(w["nodes"], 3))
    hw = T(w, "highway")
    if hw in ("motorway", "trunk", "primary", "secondary", "tertiary", "motorway_link", "trunk_link", "primary_link"):
        roads.append({"k": 2 if hw in ("motorway", "trunk", "primary") else 1, "p": ring(w["nodes"], 3), "n": NAME(w)})
    if closed and T(w, "building") and T(w, "building") != "no":
        h, est = height(w); blds.append({"p": ring(w["nodes"]), "h": h, "e": est, "n": NAME(w)})
for r in rels.values():
    for rg in rel_rings(r):
        if T(r, "natural") == "water": water.append(rg)
        if T(r, "leisure") in ("park", "garden"): parks.append(rg)
        if T(r, "building") and T(r, "building") != "no":
            h, est = height(r); blds.append({"p": rg, "h": h, "e": est, "n": NAME(r)})
def dist(r): return math.hypot(*cen(r))
blds = [b for b in blds if len(b["p"]) >= 4 and b["p"] != ring(tower["nodes"]) and dist(b["p"]) >= 105 and inbox(cen(b["p"]))]
blds = [b for b in blds if dist(b["p"]) <= NEAR or (not b["e"] and b["h"] >= 45)]
seen_b = set(); uniq = []
for b in blds:
    k = (round(cen(b["p"])[0]), round(cen(b["p"])[1]), len(b["p"]))
    if k not in seen_b: seen_b.add(k); uniq.append(b)
blds = uniq
roads = [r for r in roads if any(inbox(p) for p in r["p"]) and (r["k"] == 2 or min(math.hypot(*p) for p in r["p"]) <= NEAR)]
water = [w for w in water if inbox(cen(w)) and (area(w) > 400 or dist(w) < 700)]
parks = [p for p in parks if inbox(cen(p)) and (dist(p) <= 2200 or area(p) > 8000)]
beach = [b for b in beach if inbox(cen(b))]

labels = []
WANT = [("The Dubai Mall", "Dubai Mall"), ("Dubai Opera", "Dubai Opera"), ("Souk Al Bahar", "Souk Al Bahar"), ("The Address - Downtown Dubai", "Address Downtown"),
        ("The Address - Sky View Tower 1", "Address Sky View"), ("Boulevard Plaza Tower 1", "Boulevard Plaza"), ("The Address - Dubai Mall", "Address Dubai Mall"),
        ("The Palace - Downtown Dubai", "The Palace"), ("Opera Grand", "Opera Grand"), ("Burj Vista Tower 1", "Burj Vista"), ("Grande Signature Residences", "Grande"),
        ("Address Residences Dubai Opera Tower 1", "Address Opera"), ("Il Primo", "Il Primo")]
for full, short in WANT:
    c = [b for b in blds if b["n"] == full]
    if c:
        b = max(c, key=lambda b: b["h"]); x, y = cen(b["p"])
        labels.append({"t": short, "x": round(x), "y": round(y), "z": b["h"], "d": round(math.hypot(x, y)), "b": bearing(x, y)})
for e in list(ways.values()) + list(rels.values()):
    if NAME(e) == "Dubai Fountain" or T(e, "name") == "برج بارك":
        rg = (rel_rings(e) or [None])[0] if e["type"] == "relation" else ring(e["nodes"])
        if rg:
            x, y = cen(rg); labels.append({"t": "Dubai Fountain" if NAME(e) == "Dubai Fountain" else "Burj Park", "x": round(x), "y": round(y), "z": 0, "d": round(math.hypot(x, y)), "b": bearing(x, y)})
# дальние высотки с названием — ориентиры на горизонте
far_named = sorted([b for b in blds if b["n"] and dist(b["p"]) > 1000 and not b["e"] and b["h"] >= 200], key=lambda b: -b["h"])[:12]
have = {l["t"] for l in labels}
for b in far_named:
    if b["n"] in have: continue
    have.add(b["n"]); x, y = cen(b["p"])
    labels.append({"t": b["n"], "x": round(x), "y": round(y), "z": b["h"], "d": round(math.hypot(x, y)), "b": bearing(x, y), "far": True})
# районы (узлы place=*) — подписи на земле
areas = []
for n in tagged_nodes:
    if T(n, "place") in ("suburb", "quarter", "neighbourhood") and NAME(n):
        x, y = xy((n["lat"], n["lon"]))
        if inbox((x, y)) and math.hypot(x, y) > 700: areas.append({"t": NAME(n), "x": round(x), "y": round(y), "d": round(math.hypot(x, y)), "b": bearing(x, y)})
areas = sorted(areas, key=lambda a: a["d"])[:14]

far = []
cpts = [p for c in opens for p in c if X0 + 5 < p[0] and p[1] > 1000 and p[0] < -1500]     # открытый берег Джумейры (северо-запад), без канала
if cpts:
    x, y = min(cpts, key=lambda p: math.hypot(*p))
    far.append({"t": "Море (Персидский залив)", "d": round(math.hypot(x, y)), "b": bearing(x, y), "x": round(x), "y": round(y), "drawn": True,
                "src": "ближайшая точка открытого берега (natural=coastline, OSM) к северо-западу от башни"})
g = [w for w in ways.values() if "Gate building" in str(NAME(w))]
if g:
    pts = [xy(nodes[n]) for w in g for n in w["nodes"] if n in nodes]; x = sum(p[0] for p in pts) / len(pts); y = sum(p[1] for p in pts) / len(pts)
    far.append({"t": "DIFC (Gate)", "d": round(math.hypot(x, y)), "b": bearing(x, y), "x": round(x), "y": round(y), "drawn": True, "src": "DIFC Gate building, OSM"})

out = {"origin": {"lat": round(LAT0, 6), "lon": round(LON0, 6)}, "radius": round(max(-X0, X1, -Y0, Y1)), "box": [round(X0), round(Y0), round(X1), round(Y1)],
       "attribution": "© OpenStreetMap contributors, ODbL", "fetched": "2026-11-29", "near_m": NEAR,
       "sea": sea, "islands": isl, "beach": beach, "water": water, "parks": parks,
       "roads": [{"k": r["k"], "p": r["p"]} for r in roads],
       "buildings": [{"p": b["p"], "h": b["h"], "e": b["e"]} for b in blds], "labels": labels, "areas": areas, "far": far}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("box m", out["box"], "| sea polys", len(sea), [round(area(s) / 1e6, 2) for s in sea], "islands", len(isl), "beach", len(beach))
print("water", len(water), "parks", len(parks), "roads", len(roads), "buildings", len(blds), "near", sum(1 for b in blds if dist(b["p"]) <= NEAR),
      "est-height", sum(b["e"] for b in blds), "size", os.path.getsize(OUT))
for l in labels: print(" ", l["t"], l["d"], l["b"], l.get("z"))
print("areas", [(a["t"], a["d"], a["b"]) for a in areas]); print(far)
