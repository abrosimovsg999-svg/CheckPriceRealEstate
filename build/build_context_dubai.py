#!/usr/bin/env python3
"""Подложка «весь Дубай вокруг башни» из выгрузки OpenStreetMap (.osm.pbf) -> site/context.json.

Запуск: python3 build/build_context_dubai.py <united_arab_emirates.osm.pbf>
Нужен пакет osmium (pip install osmium). Координаты в метрах от центра башни: x — восток, y — север.

Детализация по кольцам (чтобы файл оставался лёгким):
  до 1,8 км  — все здания, вся зелень, деревья, все дороги;
  до 6 км    — здания с указанной высотой от 30 м, зелень от 2 000 м², дороги от secondary;
  весь кадр  — море по береговой линии, острова, здания от 120 м, магистрали, крупные парки и вода,
               линии и станции метро, взлётные полосы, подписи районов и ориентиров.
Ничего не дорисовано: где у здания в OSM нет высоты, оно получает 10 м и пометку "e" (оценка).
"""
import json, math, os, sys
import osmium

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "site", "context.json")
LAT0, LON0 = 25.197197, 55.274376          # центр контура башни (OSM way 446646206)
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
X0, Y0, X1, Y1 = -24000, -17000, 15000, 15000      # кадр, м
R1, R2 = 1800, 6000
def xy(lon, lat): return ((lon - LON0) * KX, (lat - LAT0) * KY)
W, E = LON0 + X0 / KX, LON0 + X1 / KX; S, N = LAT0 + Y0 / KY, LAT0 + Y1 / KY
MARGIN = 0.06
def inll(lon, lat, m=0.0): return W - m <= lon <= E + m and S - m <= lat <= N + m
def inbox(p): return X0 - 1e-6 <= p[0] <= X1 + 1e-6 and Y0 - 1e-6 <= p[1] <= Y1 + 1e-6


def simplify(pts, tol):
    if len(pts) < 4: return pts
    keep = {0, len(pts) - 1}; stack = []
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
def rnd(pts, nd=1): return [[round(x, nd), round(y, nd)] for x, y in pts]
def cen(r): return (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
def area(r): return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2
def dist(r): return math.hypot(*cen(r))
def bearing(x, y): return round(math.degrees(math.atan2(x, y)) % 360)
def tol_for(d): return 1.2 if d <= R1 else 3 if d <= R2 else 8
def height(t):
    for k, f in (("height", 1.0), ("building:levels", 3.6)):
        v = t.get(k)
        try:
            if v: return round(float(str(v).replace("m", "").strip().split()[0]) * f, 1), False
        except (ValueError, IndexError): pass
    return 10.0, True

GREEN_L = {"park", "garden", "golf_course", "pitch", "playground", "nature_reserve"}
GREEN_U = {"grass", "forest", "meadow", "recreation_ground", "village_green", "greenfield", "cemetery", "orchard", "plant_nursery", "flowerbed"}
GREEN_N = {"wood", "scrub", "grassland", "heath", "wetland"}
ROAD_K = {"motorway": 3, "trunk": 3, "primary": 2, "motorway_link": 2, "trunk_link": 2, "secondary": 1, "primary_link": 1, "tertiary": 1, "residential": 0, "unclassified": 0, "living_street": 0, "service": 0}
EDU = {"school": "школа", "kindergarten": "детский сад", "university": "университет", "college": "колледж"}


class H(osmium.SimpleHandler):
    def __init__(s):
        super().__init__()
        s.coast, s.roads, s.rail, s.runways = [], [], [], []
        s.blds, s.green, s.water, s.beach = [], [], [], []
        s.trees, s.stations, s.edu, s.places, s.named = [], [], [], [], []

    def node(s, n):
        if not n.tags or not n.location.valid(): return
        lon, lat = n.location.lon, n.location.lat
        if not inll(lon, lat): return
        t = n.tags; x, y = xy(lon, lat); d = math.hypot(x, y)
        if t.get("natural") == "tree" and d <= 1200: s.trees.append([round(x), round(y)])
        nm = t.get("name:en") or t.get("name")
        if not nm: return
        if t.get("railway") in ("station", "halt", "tram_stop") or t.get("public_transport") == "station":
            kind = "метро" if (t.get("station") == "subway" or t.get("subway") == "yes" or "Metro" in (t.get("network", "") + t.get("operator", ""))) else ("трамвай" if t.get("railway") == "tram_stop" or t.get("tram") == "yes" else ("монорельс" if t.get("monorail") == "yes" else None))
            if kind: s.stations.append({"t": nm, "kind": kind, "x": round(x), "y": round(y), "d": round(d), "b": bearing(x, y)})
        if t.get("amenity") in EDU: s.edu.append({"t": nm, "kind": EDU[t.get("amenity")], "x": round(x), "y": round(y), "d": round(d), "b": bearing(x, y)})
        if t.get("place") in ("suburb", "quarter", "neighbourhood", "island", "islet"): s.places.append({"t": nm, "x": round(x), "y": round(y), "d": round(d), "b": bearing(x, y), "p": t.get("place")})
        if t.get("tourism") in ("attraction", "museum", "viewpoint") or t.get("aeroway") == "aerodrome": s.named.append({"t": nm, "x": round(x), "y": round(y), "d": round(d), "b": bearing(x, y), "z": 0})

    def way(s, w):
        t = w.tags
        k = t.get("natural") == "coastline" or "highway" in t or "railway" in t or t.get("aeroway") == "runway"
        if not k: return
        try: pts = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
        except osmium.InvalidLocationError: return
        if len(pts) < 2 or not any(inll(lo, la, MARGIN) for lo, la in pts): return
        if t.get("natural") == "coastline":
            s.coast.append(([n.ref for n in w.nodes], [xy(lo, la) for lo, la in pts])); return
        p = [xy(lo, la) for lo, la in pts]; dmin = min(math.hypot(*q) for q in p)
        hw = t.get("highway")
        if hw in ROAD_K:
            kk = ROAD_K[hw]
            if hw == "service" and dmin > 900: return
            if (kk == 0 and dmin > R1) or (kk == 1 and dmin > R2): return
            if any(inbox(q) for q in p): s.roads.append({"k": kk, "p": rnd(simplify(p, 2 if dmin <= R1 else 6 if dmin <= R2 else 14), 0 if dmin > R1 else 1)})
        rw = t.get("railway")
        if rw in ("subway", "light_rail", "tram", "monorail") and t.get("service") is None and any(inbox(q) for q in p):
            s.rail.append({"k": rw, "n": t.get("name:en") or t.get("name") or "", "c": t.get("colour") or "", "p": rnd(simplify(p, 5), 0)})
        if t.get("aeroway") == "runway" and any(inbox(q) for q in p): s.runways.append(rnd(simplify(p, 10), 0))

    def area(s, a):
        t = a.tags
        isb = "building" in t and t.get("building") != "no"
        isg = t.get("leisure") in GREEN_L or t.get("landuse") in GREEN_U or t.get("natural") in GREEN_N
        isw = t.get("natural") == "water" or t.get("landuse") in ("reservoir", "basin") or t.get("leisure") == "swimming_pool"
        isbeach = t.get("natural") in ("beach", "sand") and t.get("natural") == "beach"
        isedu = t.get("amenity") in EDU
        if not (isb or isg or isw or isbeach or isedu): return
        try:
            rings = [[(n.lon, n.lat) for n in r if n.location.valid()] for r in a.outer_rings()]
        except osmium.InvalidLocationError: return
        nm = t.get("name:en") or t.get("name")
        for ll in rings:
            if len(ll) < 4 or not inll(*ll[0]): continue
            p = [xy(lo, la) for lo, la in ll]; c = cen(p); d = math.hypot(*c)
            if not inbox(c): continue
            ar = area(p)
            if isedu and nm: s.edu.append({"t": nm, "kind": EDU[t.get("amenity")], "x": round(c[0]), "y": round(c[1]), "d": round(d), "b": bearing(*c)})
            if isb:
                h, est = height(dict(t))
                if d <= R1 or (d <= R2 and not est and h >= 30) or (not est and h >= 120):
                    if d < 105: continue                      # сама башня и её подиум рисуются моделью
                    s.blds.append({"p": rnd(simplify(p, tol_for(d)), 1 if d <= R2 else 0), "h": h, "e": est, "n": nm, "d": d})
            elif isw:
                if (d <= R1 and ar > 15) or (d <= R2 and ar > 1500) or ar > 20000: s.water.append(rnd(simplify(p, tol_for(d)), 1 if d <= R2 else 0))
            elif isbeach:
                if ar > 1500: s.beach.append(rnd(simplify(p, 10), 0))
            elif isg:
                if (d <= R1 and ar > 8) or (d <= R2 and ar > 2000) or ar > 40000:
                    s.green.append({"p": rnd(simplify(p, tol_for(d)), 1 if d <= R2 else 0), "g": 2 if t.get("leisure") == "golf_course" else 1, "n": nm, "a": ar})


h = H()
h.apply_file(sys.argv[1], locations=True, idx="flex_mem")
print("read: coast %d roads %d rail %d blds %d green %d water %d trees %d stations %d edu %d" % (len(h.coast), len(h.roads), len(h.rail), len(h.blds), len(h.green), len(h.water), len(h.trees), len(h.stations), len(h.edu)), flush=True)

# ------------------------------------------------------------------ море
def join(segs):
    segs = list(segs); out = []
    starts = {}
    for i, (ids, pts) in enumerate(segs): starts.setdefault(ids[0], []).append(i)
    used = [False] * len(segs)
    ends = {ids[-1] for ids, _ in segs}
    order = [i for i, (ids, _) in enumerate(segs) if ids[0] not in ends] + list(range(len(segs)))
    for i in order:
        if used[i]: continue
        ids, pts = segs[i]; ids = list(ids); pts = list(pts); used[i] = True
        while ids[0] != ids[-1]:
            nx = next((j for j in starts.get(ids[-1], []) if not used[j]), None)
            if nx is None: break
            used[nx] = True; ids += segs[nx][0][1:]; pts += segs[nx][1][1:]
        out.append((ids, pts))
    return out
def clip_seg(p, q):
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
    x, y = p; w, hh = X1 - X0, Y1 - Y0
    if abs(y - Y1) < 0.5: return x - X0
    if abs(x - X1) < 0.5: return w + (Y1 - y)
    if abs(y - Y0) < 0.5: return w + hh + (X1 - x)
    return 2 * w + hh + (y - Y0)
PER = 2 * ((X1 - X0) + (Y1 - Y0))
CORN = [(0.0, (X0, Y1)), (X1 - X0, (X1, Y1)), ((X1 - X0) + (Y1 - Y0), (X1, Y0)), (2 * (X1 - X0) + (Y1 - Y0), (X0, Y0))]
onb = lambda p: abs(p[0] - X0) < 0.5 or abs(p[0] - X1) < 0.5 or abs(p[1] - Y0) < 0.5 or abs(p[1] - Y1) < 0.5
def pin(poly, x, y):
    c = False
    for i in range(len(poly) - 1):
        (x1, y1), (x2, y2) = poly[i], poly[i + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c

islands, opens = [], []
for ids, pts in join(h.coast):
    if ids[0] == ids[-1] and all(inbox(p) for p in pts):
        if area(pts) > 400: islands.append(pts)
        continue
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
        if math.hypot(c[1][0] - b[0], c[1][1] - b[1]) > 0.01:
            if len(cur) > 1: opens.append(cur)
            cur = []
    if len(cur) > 1: opens.append(cur)
# цепочки, оборванные из-за дублирующихся узлов: склеиваем по совпадению концов (до 2 м)
merged = True
while merged:
    merged = False
    for i, c in enumerate(opens):
        if onb(c[-1]): continue
        j = next((j for j, d2 in enumerate(opens) if j != i and math.hypot(d2[0][0] - c[-1][0], d2[0][1] - c[-1][1]) < 2), None)
        if j is not None:
            opens[i] = c + opens[j][1:]; opens.pop(j); merged = True; break
dropped = [c for c in opens if not (onb(c[0]) and onb(c[-1]))]
opens = [c for c in opens if onb(c[0]) and onb(c[-1])]
print("coast: %d open chains on the frame, %d islands, %d dangling chains ignored" % (len(opens), len(islands), len(dropped)), flush=True)

def assemble(direction):
    left = list(range(len(opens))); polys = []
    while left:
        i0 = left.pop(0); poly = list(opens[i0]); cur = i0
        for _ in range(len(opens) + 2):
            te = bparam(opens[cur][-1])
            d, nxt = min((((bparam(opens[j][0]) - te) * direction) % PER, j) for j in left + [i0])
            cs = sorted([(((tc - te) * direction) % PER, cp) for tc, cp in CORN if 0 < ((tc - te) * direction) % PER < d])
            poly += [cp for _, cp in cs]
            if nxt == i0: break
            left.remove(nxt); poly += opens[nxt]; cur = nxt
        poly.append(poly[0]); polys.append(poly)
    return polys
best = None
for d in (1, -1):
    ps = assemble(d)
    # башня стоит на «острове» между Creek и Dubai Water Canal: она может лежать внутри полигона моря, если её накрывает остров
    on_island = any(pin(p + [p[0]] if p[0] != p[-1] else p, 0, 0) for p in islands)
    if any(pin(p, X0 + 200, Y1 - 200) for p in ps) and (on_island or not any(pin(p, 0, 0) for p in ps)): best = ps; break
if best is None: raise SystemExit("не удалось собрать море: проверьте береговые линии")
sea = [rnd(simplify(p, 12), 0) for p in best if area(p) > 20000]
isl = [rnd(simplify(p, 8), 0) for p in islands]

# ------------------------------------------------------------------ сборка
blds = h.blds; seen = set(); ub = []
for b in blds:
    c = cen(b["p"]); k = (round(c[0]), round(c[1]), round(b["h"]))
    if k in seen or len(b["p"]) < 4: continue
    seen.add(k); ub.append(b)
blds = ub
def lab(b, short=None, far=False):
    x, y = cen(b["p"]); return {"t": short or b["n"], "x": round(x), "y": round(y), "z": b["h"], "d": round(math.hypot(x, y)), "b": bearing(x, y), "far": far}
labels = []
NEARW = [("The Dubai Mall", "Dubai Mall"), ("Dubai Opera", "Dubai Opera"), ("Souk Al Bahar", "Souk Al Bahar"), ("The Address - Downtown Dubai", "Address Downtown"),
         ("The Address - Sky View Tower 1", "Address Sky View"), ("Boulevard Plaza Tower 1", "Boulevard Plaza"), ("The Address - Dubai Mall", "Address Dubai Mall"),
         ("The Palace - Downtown Dubai", "The Palace"), ("Opera Grand", "Opera Grand"), ("Burj Vista Tower 1", "Burj Vista"), ("Grande Signature Residences", "Grande"),
         ("Address Residences Dubai Opera Tower 1", "Address Opera"), ("Il Primo", "Il Primo")]
for full, short in NEARW:
    c = [b for b in blds if b["n"] == full]
    if c: labels.append(lab(max(c, key=lambda b: b["h"]), short))
for g in h.green:
    if g["n"] == "برج بارك" or g["n"] == "Burj Park":
        x, y = cen(g["p"]); labels.append({"t": "Burj Park", "x": round(x), "y": round(y), "z": 0, "d": round(math.hypot(x, y)), "b": bearing(x, y)}); break
labels.append({"t": "Dubai Fountain", "x": 28, "y": -254, "z": 0, "d": 255, "b": 174})      # центр relation "Dubai Fountain" (OSM), измерен ранее
FARW = ["Burj Al Arab", "Jumeirah Emirates Towers Hotel", "Museum of the Future", "Dubai Frame", "Dubai World Trade Centre", "Ain Dubai", "Princess Tower", "Cayan Tower", "Marina 101",
        "Atlantis The Palm", "Atlantis The Royal", "The Address Beach Resort", "Dubai Creek Tower", "Gevora Hotel", "JW Marriott Marquis Hotel", "Burj Binghatti Jacob & Co Residences", "One Za'abeel", "Uptown Tower", "Almas Tower"]
have = {l["t"] for l in labels}
for nm in FARW:
    c = [b for b in blds if b["n"] and (b["n"] == nm or b["n"].startswith(nm))]
    pt = next((p for p in h.named if p["t"] == nm or p["t"].startswith(nm)), None)
    if c and nm not in have: labels.append(lab(max(c, key=lambda b: b["h"]), nm, True)); have.add(nm)
    elif pt and nm not in have: labels.append(dict(pt, t=nm, far=True)); have.add(nm)
for b in sorted([b for b in blds if b["n"] and b["d"] > 1200 and not b["e"] and b["h"] >= 300], key=lambda b: -b["h"])[:10]:
    if b["n"] not in have: labels.append(lab(b, None, True)); have.add(b["n"])
AREAW = {"Business Bay", "Jumeirah", "Al Wasl", "Al Satwa", "Trade Centre", "Zabeel", "Dubai Marina", "Palm Jumeirah", "Al Quoz", "Deira", "Bur Dubai", "Al Barsha", "Jumeirah Lake Towers", "Umm Suqeim", "Al Safa",
         "Dubai Creek Harbour", "Meydan", "Dubai Hills", "Al Karama", "Oud Metha", "Al Jaddaf", "Ras Al Khor", "Dubai Festival City", "Jumeirah Bay", "The World", "Bluewaters Island", "Dubai Design District", "City Walk", "Al Sufouh", "Mirdif", "Nad Al Sheba"}
areas = {}
for p in sorted(h.places, key=lambda p: p["d"]):
    if p["d"] > 800 and (p["t"] in AREAW or p["d"] < 4500) and p["t"] not in areas: areas[p["t"]] = {k: p[k] for k in ("t", "x", "y", "d", "b")}
areas = list(areas.values())[:40]

def uniq(items, r=120):
    out = []
    for it in sorted(items, key=lambda i: i["d"]):
        if not any(o["t"] == it["t"] and math.hypot(o["x"] - it["x"], o["y"] - it["y"]) < 900 for o in out) and not any(math.hypot(o["x"] - it["x"], o["y"] - it["y"]) < r and o["t"][:6] == it["t"][:6] for o in out): out.append(it)
    return out
stations = uniq(h.stations)
edu = [e for e in uniq(h.edu) if e["d"] <= 4000]
cpts = [p for c in opens + islands for p in c if p[0] < -1500 and p[1] > 1000 and math.hypot(*p) < 6000]
far = []
if cpts:
    x, y = min(cpts, key=lambda p: math.hypot(*p)); far.append({"t": "Море", "d": round(math.hypot(x, y)), "b": bearing(x, y), "x": round(x), "y": round(y), "src": "ближайшая точка открытого берега (natural=coastline, OSM) к северо-западу от башни"})
gate = [b for b in blds if b["n"] and "Gate building" in b["n"]] or [b for b in blds if b["n"] and b["n"].startswith("DIFC Gate")]
if gate:
    x = sum(cen(b["p"])[0] for b in gate) / len(gate); y = sum(cen(b["p"])[1] for b in gate) / len(gate)
    far.append({"t": "DIFC (Gate)", "d": round(math.hypot(x, y)), "b": bearing(x, y), "x": round(x), "y": round(y), "src": "DIFC Gate building, OSM"})

out = {"origin": {"lat": LAT0, "lon": LON0}, "box": [X0, Y0, X1, Y1], "radius": max(-X0, X1, -Y0, Y1), "rings_m": [R1, R2],
       "attribution": "© OpenStreetMap contributors, ODbL", "fetched": "2026-11-29",
       "sea": sea, "islands": isl, "beach": h.beach, "water": h.water,
       "parks": [g["p"] for g in h.green if g["g"] == 1], "golf": [g["p"] for g in h.green if g["g"] == 2], "trees": h.trees,
       "roads": h.roads, "runways": h.runways, "metro": {"lines": h.rail, "stations": stations}, "schools": edu,
       "buildings": [{"p": b["p"], "h": b["h"], "e": b["e"]} for b in blds], "labels": labels, "areas": areas, "far": far}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
nb = lambda lo, hi: sum(1 for b in blds if lo <= b["d"] < hi)
print("sea polys %d (%.0f km2) islands %d beach %d water %d green %d golf %d trees %d" % (len(sea), sum(area(s) for s in sea) / 1e6, len(isl), len(h.beach), len(h.water), len(out["parks"]), len(out["golf"]), len(h.trees)))
print("roads %d rail %d runways %d | buildings %d: <1.8km %d (est %d), 1.8-6km %d, far %d | size %.2f MB" % (len(h.roads), len(h.rail), len(h.runways), len(blds), nb(0, R1), sum(1 for b in blds if b["d"] < R1 and b["e"]), nb(R1, R2), nb(R2, 1e9), os.path.getsize(OUT) / 1e6))
print("stations", [(s["t"], s["kind"], s["d"]) for s in stations[:8]]); print("schools", [(e["t"], e["kind"], e["d"]) for e in edu[:10]], len(edu))
print("labels", [(l["t"], l["d"]) for l in labels]); print("areas", [a["t"] for a in areas]); print(far)
