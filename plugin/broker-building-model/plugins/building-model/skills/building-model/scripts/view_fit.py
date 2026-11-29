#!/usr/bin/env python3
"""Score unit-numbering hypotheses against what listing photos show through the windows.

  python3 view_fit.py site/model.json site/context.json work/view_evidence.csv [--from 19 --to 37] [--tolerance 50]

view_evidence.csv columns: unit, landmark   (landmark = a label from context.json that is clearly
visible through the unit's window in a photo; one row per observation; photo evidence only, never
the broker's text). For every hypothesis (start point every 15 degrees around the footprint x two
directions) the script counts the units whose facade faces the landmark within the tolerance.
It prints the best hypotheses AND the runner-up: report both, and say the choice was fitted to this data.
"""
import argparse, csv, json, math

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("context"); ap.add_argument("evidence")
ap.add_argument("--from", dest="lo", type=int); ap.add_argument("--to", dest="hi", type=int); ap.add_argument("--tolerance", type=float, default=50)
a = ap.parse_args()
M = json.load(open(a.model, encoding="utf-8")); C = json.load(open(a.context, encoding="utf-8"))
U = {u["u"]: u for u in M["units"]}; LV = {l["k"]: l for l in M["levels"]}
LM = {l["t"]: l["b"] for l in C["labels"] + C.get("far", [])}
foot = M["footprint"]

def path(scale, start_bearing, d):
    pts = [(p[0] * scale, p[1] * scale) for p in foot]
    if pts[0] == pts[-1]: pts = pts[:-1]
    area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if (area2 > 0) == (d > 0): pts = pts[::-1]            # d=+1 -> clockwise (bearing increases)
    i0 = min(range(len(pts)), key=lambda i: abs(((math.degrees(math.atan2(pts[i][0], pts[i][1])) - start_bearing + 540) % 360) - 180))
    pts = pts[i0:] + pts[:i0] + [pts[i0]]
    out, s = [], 0.0
    for i, p in enumerate(pts):
        if i: s += math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1])
        out.append((p[0], p[1], s))
    return out, s

def facing(u, start_bearing, d):
    lv = LV[u["f"]]; us = [U[n] for n in lv["units"]]; P, L = path(lv.get("scale", 1.0), start_bearing, d)
    net = sum(x["sqm"] for x in us); s0 = 0.0
    for x in us:
        if x["u"] == u["u"]: break
        s0 += L * x["sqm"] / net
    sm = s0 + L * u["sqm"] / net / 2
    for p, q in zip(P, P[1:]):
        if q[2] >= sm:
            t = (sm - p[2]) / (q[2] - p[2]) if q[2] > p[2] else 0
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            ex, ey = q[0] - p[0], q[1] - p[1]                    # outward normal of this edge
            nx, ny = (-ey, ex) if d > 0 else (ey, -ex)
            if nx * x + ny * y < 0: nx, ny = -nx, -ny
            return math.degrees(math.atan2(nx, ny)) % 360
    return None

ev = []
with open(a.evidence, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        u = U.get((r.get("unit") or "").strip()); lm = (r.get("landmark") or "").strip()
        if u and lm in LM and (a.lo is None or u["f"] >= a.lo) and (a.hi is None or u["f"] <= a.hi): ev.append((u, lm))
        elif u and lm not in LM: print("skipped: landmark %r is not in context.json labels" % lm)
if not ev: raise SystemExit("no usable evidence rows")
res = []
for sb in range(0, 360, 15):
    for d in (1, -1):
        ok = sum(1 for u, lm in ev if abs(((facing(u, sb, d) - LM[lm] + 540) % 360) - 180) <= a.tolerance)
        res.append((ok, sb, d))
res.sort(reverse=True)
print("%d observations, tolerance +/-%d deg" % (len(ev), a.tolerance))
for ok, sb, d in res[:6]: print("  start bearing %3d, %s: %d of %d" % (sb, "clockwise" if d > 0 else "counter-clockwise", ok, len(ev)))
best = res[0]; alt = next((r for r in res if abs(((r[1] - best[1] + 540) % 360) - 180) > 45 or r[2] != best[2]), None)
print("best: %d of %d; nearest different hypothesis: %s" % (best[0], len(ev), ("%d of %d (start %d, %s)" % (alt[0], len(ev), alt[1], "cw" if alt[2] > 0 else "ccw")) if alt else "none"))
print("Fewer than ~10 observations, or a small gap between best and runner-up, is weak evidence: say so.")
