#!/usr/bin/env python3
"""Проверка раскладки квартир по крыльям по фотографиям из объявлений.

Для каждой квартиры, где на фото из окна уверенно опознан ориентир, считаем, куда смотрит
её фасад в модели при каждой гипотезе (с какого крыла начинается нумерация, в какую сторону),
и сравниваем с направлением на ориентир. Результат: research_notes/.../listings/view_fit.json
"""
import json, glob, os, math, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RN = glob.glob(os.path.join(ROOT, "research_notes", "*"))[0]
D = json.load(open(os.path.join(ROOT, "site", "tower.json"), encoding="utf-8"))
U = {u["u"]: u for u in D["units"]}
LV = {l["k"]: l for l in D["levels"]}

# Что уверенно видно на фото из окна (прочитано по описаниям фотографий в result*.json).
# Сектор -> допустимый диапазон азимута нормали фасада (откуда такой вид возможен).
SECT = {
    "BLVD": ("Boulevard Plaza / Address Sky View / Sheikh Zayed Road (север — северо-восток)", 325, 85),
    "FOUNT": ("чаша Dubai Fountain, Souk Al Bahar, Address Downtown (юго-восток — юг)", 95, 200),
    "OPERA": ("Dubai Opera, остров Burj Park, башни Opera District (юго-запад — запад)", 200, 290),
    "SEA": ("береговая линия и море (северо-запад)", 275, 350),
}
EVID = {
    "BLVD": "1906 2207 2309 2505 2509 2704 2804 3004 3104 3404 3605 4408 4508 4709 4710 5809 6607 7705 1317",
    "FOUNT": "1408 2213 2512 3109 3209 3311 4401 4610 4814 5301 5812 5912 6001 6112 6710",
    "OPERA": "2002 2023 2121 2415 2713 3411 5004 5205 5704 5807 5906 6505 6807",
    "SEA": "6707",
}
BEAR = [66, 186, 306]
WN = ["E", "S", "W"]


def path(lv, start, d):
    hub = lv["hub"]; w = min(12, hub * 0.65); u0 = w * math.tan(math.pi / 6)
    R = [max(r, hub, u0 + w + 1.5) for r in lv["R"]]
    pts = []; s = 0.0; last = None
    def push(x, y, ix, iy):
        nonlocal s, last
        if last: s += math.hypot(x - last[0], y - last[1])
        last = (x, y); pts.append((x, y, ix, iy, s))
    for i in range(3):
        wi = (start + d * i) % 3
        b = math.radians(BEAR[wi]); ax, ay = math.sin(b), math.cos(b); cx, cy = math.cos(b) * d, -math.sin(b) * d; r = R[wi]
        n = max(2, math.ceil((r - w - u0) / 2.5))
        for k in range(n + 1):
            u = u0 + (r - w - u0) * k / n; push(ax * u - cx * w, ay * u - cy * w, ax * u, ay * u)
        for k in range(1, 10):
            t = math.pi * k / 10
            push(ax * (r - w) + w * (ax * math.sin(t) - cx * math.cos(t)), ay * (r - w) + w * (ay * math.sin(t) - cy * math.cos(t)), ax * (r - w), ay * (r - w))
        for k in range(n + 1):
            u = (r - w) - (r - w - u0) * k / n; push(ax * u + cx * w, ay * u + cy * w, ax * u, ay * u)
    return pts, s


def facing(unit, start, d):
    lv = LV[unit["f"]]; us = [U[n] for n in lv["units"]]
    pts, L = path(lv, start, d); net = sum(x["sqm"] for x in us)
    s0 = 0.0
    for x in us:
        if x["u"] == unit["u"]: break
        s0 += L * x["sqm"] / net
    sm = s0 + L * unit["sqm"] / net / 2
    for a, b in zip(pts, pts[1:]):
        if b[4] >= sm:
            t = (sm - a[4]) / (b[4] - a[4]) if b[4] > a[4] else 0
            x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t; ix = a[2] + (b[2] - a[2]) * t; iy = a[3] + (b[3] - a[3]) * t
            return math.degrees(math.atan2(x - ix, y - iy)) % 360
    return None


def inrange(b, lo, hi):
    return lo <= b <= hi if lo <= hi else (b >= lo or b <= hi)


def zone(f):
    return "9-16" if f <= 16 else "19-37" if f <= 37 else "43-72" if f <= 72 else "76-107"


ev = []
for sec, lst in EVID.items():
    for n in lst.split():
        if n in U: ev.append((n, sec))
fit = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, []]))
for n, sec in ev:
    u = U[n]; z = zone(u["f"])
    for start in range(3):
        for d in (1, -1):
            b = facing(u, start, d); ok = inrange(b, SECT[sec][1], SECT[sec][2])
            c = fit[z]["%s%s" % (WN[start], "+" if d == 1 else "-")]; c[1] += 1; c[0] += ok
            if not ok: c[2].append(n)
# --- объявления без номера: сторона по фото + возможные квартиры по площади
mk = {}
for fn in glob.glob(os.path.join(RN, "listings", "market_cards.json")): mk = {c["id"]: c for c in json.load(open(fn, encoding="utf-8"))}
sqft_idx = collections.defaultdict(list)
for u in D["units"]:
    if u["kind"] == "flat": sqft_idx[u["sqft"]].append(u)
mev, seen = [], set()
EXCLUDE = {"m588", "m543", "m375", "m352", "m432", "m028"}   # фото другого здания, ИИ-рендеры, чужие проекты
for fn in sorted(glob.glob(os.path.join(RN, "listings", "[mpz]result*.json"))):
    for r in json.load(open(fn, encoding="utf-8")):
        sec = r.get("photo_sector")
        if sec not in SECT or r.get("photo_confidence") not in ("high", "medium") or r["id"] not in mk or r["id"] in EXCLUDE: continue
        sq = round(mk[r["id"]]["size_sqft"] if "size_sqft" in mk[r["id"]] else mk[r["id"]]["sqft"])
        cands = [u for k in (sq - 1, sq, sq + 1) for u in sqft_idx.get(k, [])]
        if not cands: continue
        key = (sq, sec, tuple(sorted(set(u["p"] for u in cands))))
        if key in seen: continue          # одна и та же квартира у нескольких брокеров считается один раз
        seen.add(key); mev.append((r["id"], sec, cands, r.get("floor_number")))
mfit = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for mid, sec, cands, fl in mev:
    byz = collections.defaultdict(list)
    for u in cands: byz[zone(u["f"])].append(u)
    for z, us in byz.items():
        if len(us) > 60: continue
        for start in range(3):
            c = mfit[z]["%s+" % WN[start]]; c[1] += 1
            c[0] += any(inrange(facing(u, start, 1), SECT[sec][1], SECT[sec][2]) for u in us)
for z in sorted(mfit, key=lambda z: int(z.split("-")[0])):
    print("market", z, {k: "%d/%d" % tuple(v) for k, v in sorted(mfit[z].items(), key=lambda kv: -kv[1][0])})
out = {"sectors": {k: {"what": v[0], "from": v[1], "to": v[2]} for k, v in SECT.items()},
       "evidence": [{"unit": n, "sector": s} for n, s in sorted(ev, key=lambda e: int(e[0]))], "zones": {}}
for z in sorted(fit, key=lambda z: int(z.split("-")[0])):
    rows = sorted(fit[z].items(), key=lambda kv: -kv[1][0])
    best = rows[0]
    out["zones"][z] = {"n": best[1][1], "best": best[0], "best_ok": best[1][0], "best_miss": best[1][2],
                       "all": {k: v[0] for k, v in rows}}
    print(z, "n=%d" % best[1][1], {k: v[0] for k, v in rows}, "miss(best):", best[1][2])
out["market"] = {z: {k: v for k, v in d.items()} for z, d in mfit.items()}
out["market_n"] = len(mev)
json.dump(out, open(os.path.join(RN, "listings", "view_fit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
