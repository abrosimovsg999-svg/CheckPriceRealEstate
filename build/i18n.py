#!/usr/bin/env python3
"""Собирает двуязычную страницу: site/index.src.html (русский исходник) -> site/index.html + site/i18n_en.json.

Каждый строковый литерал JS с кириллицей, для которого есть перевод (build/i18n_strings.json <-> build/i18n_en.json),
оборачивается в L(n, "…"): в английском режиме берётся перевод с номером n. Ключи объектов и литералы в сравнениях не трогаются.
Статические тексты разметки и строки из данных переводятся по словарям hmap / dmap.
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "site", "index.src.html"), encoding="utf-8").read()
S = json.load(open(os.path.join(ROOT, "build", "i18n_strings.json"), encoding="utf-8"))
E = json.load(open(os.path.join(ROOT, "build", "i18n_en.json"), encoding="utf-8"))
assert all(len(S[k]) == len(E[k]) for k in ("js", "html", "data")), "длины списков не совпадают"
idx = {s: i for i, s in enumerate(S["js"])}
cut = src.index("<script>\n(function(){")
html, js = src[:cut], src[cut:]
CY = re.compile("[А-Яа-яЁё]")
LIT = re.compile(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"")
out, pos, wrapped, skipped, missing = [], 0, 0, [], []
for m in LIT.finditer(js):
    lit = m.group(0)
    if not CY.search(lit): continue
    before = js[max(0, m.start() - 12):m.start()].rstrip(); after = js[m.end():m.end() + 4].lstrip()
    is_key = after.startswith(":") and before[-1:] in "{,"
    is_cmp = before.endswith(("===", "==", "!==", "!=", "indexOf(", "case")) or after.startswith(("===", "==", "!=="))
    if is_key or is_cmp: skipped.append(lit[:40]); continue
    inner = lit[1:-1]
    if inner not in idx:
        if not before.endswith(("B(", ",")) : missing.append(lit[:70])
        continue
    out.append(js[pos:m.start()]); out.append("TR(%d,%s)" % (idx[inner], lit)); pos = m.end(); wrapped += 1
out.append(js[pos:])
open(os.path.join(ROOT, "site", "index.html"), "w", encoding="utf-8").write(html + "".join(out))
hmap = {r.strip(): e.strip() for r, e in zip(S["html"], E["html"]) if r.strip() and not r.strip().startswith("/*") and "{" not in r}
dmap = {r: e for r, e in zip(S["data"], E["data"])}
dmap.update({"Сверка с Dubai REST: расхождения по типам посчитаны и показаны на странице": "Reconciliation with Dubai REST: differences by type are computed and shown on the page",
             "Море": "Sea", "метро": "metro", "трамвай": "tram", "монорельс": "monorail", "школа": "school", "детский сад": "nursery", "университет": "university", "колледж": "college"})
dmap.update(json.load(open(os.path.join(ROOT, "build", "i18n_extra.json"), encoding="utf-8")))
tw = json.load(open(os.path.join(ROOT, "site", "tower.json"), encoding="utf-8"))
left = [c["name"] for c in tw.get("qa", {}).get("checks", []) if CY.search(c["name"]) and c["name"] not in dmap]
if left: print("QA names without English:", left)
json.dump({"js": E["js"], "hmap": hmap, "dmap": dmap}, open(os.path.join(ROOT, "site", "i18n_en.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("wrapped %d literals, skipped %d (keys/comparisons), untranslated new literals: %d" % (wrapped, len(skipped), len(missing)))
for x in missing[:40]: print("  MISSING", x)
