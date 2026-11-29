#!/usr/bin/env python3
"""Quality control for site/model.json. Writes the results into the model (the viewer shows them).

  python3 qa.py site/model.json --units work/units.csv [--expected-total 900] [--private-dir path/to/broker/files]

Checks are independent of build_model.py: the registry CSV is re-read here.
Exit code 1 if any check fails. Add building-specific checks with --extra checks.json
([{"name": "...", "ok": true, "result": "..."}]).
"""
import argparse, csv, datetime, glob, json, os, re, sys

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("--units", required=True); ap.add_argument("--expected-total", type=int)
ap.add_argument("--private-dir"); ap.add_argument("--extra")
ap.add_argument("--allow-on-service", default="", help="comma-separated units the registry itself places on a mechanical/parking level")
a = ap.parse_args()
M = json.load(open(a.model, encoding="utf-8")); M.pop("qa", None)
checks = []
def check(name, ok, result):
    checks.append({"name": name, "ok": bool(ok), "result": result}); print(("OK   " if ok else "FAIL ") + name + " - " + result)

K = 10.7639104; unit = M["meta"]["area_unit"]
raw = {}
with open(a.units, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f): raw[(r.get("unit") or "").strip()] = r
U = {u["u"]: u for u in M["units"]}
bad = []
for n, u in U.items():
    r = raw.get(n)
    if not r: bad.append(n + ": not in registry file"); continue
    ar = float(r["area"]); sqm = ar if unit == "sqm" else ar / K
    if abs(sqm - u["sqm"]) > 0.02: bad.append(n + ": area")
    if int(r["floor"]) != u["f"]: bad.append(n + ": floor")
check("Every unit equals its registry row (area, floor)", not bad and set(raw) - {""} == set(U), "%d units compared, %d differences, %d registry rows missing from the model" % (len(U), len(bad), len(set(raw) - {""} - set(U))))
check("Unit numbers are unique", len(U) == len(M["units"]), "%d units" % len(U))
if a.expected_total is not None:
    check("Unit total matches the published count", len(U) == a.expected_total, "%d in the model, %d published" % (len(U), a.expected_total))
L = M["levels"]; ks = [l["k"] for l in L]
check("Levels are contiguous and elevations increase", ks == list(range(ks[0], ks[-1] + 1)) and all(l["z1"] > l["z0"] for l in L), "%d levels, %s to %s, top at %.0f m" % (len(L), L[0]["label"], L[-1]["label"], L[-1]["z1"]))
lk = {l["k"]: l for l in L}
allow = {x.strip() for x in a.allow_on_service.split(",") if x.strip()}
mech = sorted(n for n, u in U.items() if lk[u["f"]]["cat"] in ("mechanical", "parking"))
unexpl = [n for n in mech if n not in allow]
check("No units on mechanical or parking levels (except those the registry itself places there)", not unexpl,
      ("none" if not mech else "registry places %s there" % ", ".join(mech[:12])) + ("" if not unexpl else "; unexplained: " + ", ".join(unexpl[:12]) + " - fix the level table or pass --allow-on-service with a note in config"))
listed = {n for l in L for n in l["units"]}
check("Every unit is placed on exactly one level", listed == set(U) and sum(len(l["units"]) for l in L) == len(U), "%d placed of %d" % (len(listed), len(U)))
nosrc = [l["label"] for l in L if not l["src"]]
check("Every level's use has a source", not nosrc, "%d levels without a source%s" % (len(nosrc), (": " + ", ".join(nosrc[:10])) if nosrc else ""))
lay = M["meta"]["layout"]
check("Layout basis is declared for every level range", all(z.get("basis") in ("document", "reconstruction", "schematic") and z.get("evidence") for z in lay), "; ".join("%s-%s: %s" % (z["from"], z["to"], z.get("basis")) for z in lay))
check("Sources are listed", len(M["meta"]["sources"]) > 0, "%d sources" % len(M["meta"]["sources"]))
text = json.dumps(M, ensure_ascii=False)
emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", text)
phones = re.findall(r"(?<![\w.])(?:\+|00)\d[\d\s().-]{8,15}\d(?![\d.])", text)
hits, n_names = [], 0
if a.private_dir:
    names = set()
    for p in glob.glob(os.path.join(a.private_dir, "**", "*.csv"), recursive=True):
        with open(p, encoding="utf-8-sig", errors="ignore", newline="") as f:
            for r in csv.DictReader(f):
                for k, v in r.items():
                    if k and re.search(r"owner|name|buyer|seller|landlord|tenant", k, re.I) and not re.search(r"building|project|area|procedure|unit", k, re.I) and v and len(v.strip()) >= 8 and " " in v.strip():
                        names.add(v.strip().upper())
    n_names = len(names); up = text.upper(); hits = [n for n in names if n in up]
check("No emails, phone numbers or owner names in the published model", not emails and not phones and not hits, "emails %d, phone numbers %d, owner names matched %d of %d checked" % (len(emails), len(phones), len(hits), n_names))
if a.extra:
    for c in json.load(open(a.extra, encoding="utf-8")): check(c["name"], c["ok"], c["result"])
M["qa"] = {"date": datetime.date.today().isoformat(), "checks": checks, "passed": sum(c["ok"] for c in checks), "total": len(checks)}
json.dump(M, open(a.model, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("TOTAL %d/%d" % (M["qa"]["passed"], M["qa"]["total"]))
sys.exit(0 if M["qa"]["passed"] == M["qa"]["total"] else 1)
