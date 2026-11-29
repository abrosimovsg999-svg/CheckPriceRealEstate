#!/usr/bin/env python3
"""Собирает site/tower.json из исследовательских файлов.

Правило: ни одно значение не придумывается. Каждое поле либо взято из источника
(тогда у него есть ссылка), либо помечено как производное (derived) с объяснением.
"""
import json, glob, os, re, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RN = glob.glob(os.path.join(ROOT, "research_notes", "*"))[0]
OUT = os.path.join(ROOT, "site", "tower.json")


def load(name):
    with open(os.path.join(RN, name), encoding="utf-8") as f:
        return json.load(f)


SQFT = 10.7639104

# ---------------------------------------------------------------- высоты уровней
# Опорные отметки (м над землёй). Между ними высота уровня получена линейной
# интерполяцией: опубликованных поэтажных высот нет.
ANCHORS = [
    (0, 0.0, "земля", None),
    (43, 162.3, "de.wikipedia (таблица без ссылки на первоисточник)", "https://de.wikipedia.org/wiki/Burj_Khalifa"),
    (76, 271.3, "de.wikipedia (таблица без ссылки на первоисточник)", "https://de.wikipedia.org/wiki/Burj_Khalifa"),
    (123, 446.1, "de.wikipedia (таблица без ссылки на первоисточник)", "https://de.wikipedia.org/wiki/Burj_Khalifa"),
    (124, 452.0, "en.wikipedia At the Top", "https://en.wikipedia.org/wiki/At_the_Top_(Burj_Khalifa)"),
    (125, 456.0, "en.wikipedia At the Top", "https://en.wikipedia.org/wiki/At_the_Top_(Burj_Khalifa)"),
    (148, 555.0, "en.wikipedia At the Top; CTBUH 555,7 м", "https://www.skyscrapercenter.com/building/burj-khalifa/3"),
    (154, 584.5, "CTBUH: highest occupied floor", "https://www.skyscrapercenter.com/building/burj-khalifa/3"),
    (155, 589.3, "de.wikipedia (таблица без ссылки на первоисточник)", "https://de.wikipedia.org/wiki/Burj_Khalifa"),
    (160, 621.3, "de.wikipedia (таблица без ссылки на первоисточник)", "https://de.wikipedia.org/wiki/Burj_Khalifa"),
]
TOP = 828.0


def elev(level):
    """Отметка пола уровня. Ниже земли — условные 4 м на уровень (не опубликовано)."""
    if level <= 0:
        return level * 4.0
    for (a, za, *_), (b, zb, *_) in zip(ANCHORS, ANCHORS[1:]):
        if a <= level <= b:
            return za + (zb - za) * (level - a) / (b - a)
    a, za = ANCHORS[-1][0], ANCHORS[-1][1]
    step = (ANCHORS[-1][1] - ANCHORS[-2][1]) / (ANCHORS[-1][0] - ANCHORS[-2][0])
    return za + step * (level - a)


# ---------------------------------------------------------------- форма этажа
# Массинг OpenStreetMap (building:part, оценка картографов, высоты округлены до 5 м).
# Для каждого крыла: до какой высоты крыло доходит на какой радиус от центра.
OSM_WINGS = {
    "E": {"bearing": 66, "steps": [(15, 91.7), (35, 63.3), (105, 52.9), (200, 43.8), (315, 35.4), (460, 26.2)]},
    "S": {"bearing": 186, "steps": [(15, 94.5), (35, 62.2), (130, 51.9), (235, 42.8), (360, 34.4), (520, 25.3)]},
    "W": {"bearing": 306, "steps": [(15, 90.7), (35, 62.6), (70, 52.3), (160, 43.1), (270, 34.8), (405, 25.5)]},
}
# Ядро/верхние ярусы (OSM): до какой высоты какой радиус.
OSM_HUB = [(580, 18.5), (645, 15.5), (700, 11.5), (710, 9.3), (760, 5.0), (828, 0.6)]


def wing_r(steps, z):
    for h, r in steps:
        if h >= z:
            return r
    return 0.0


# Уровень, с которого начинается каждый ярус крыла на этажах 19-111, уточнён по реестру DLD:
# это этаж, на котором меняется число зарегистрированных квартир (26, 34, 43/44, 53, 64, 76/77, 87, 99).
# Какое именно крыло отступает и на какой радиус - из массинга OSM (совпадает по высоте в пределах 1-2 этажей).
REG_TIERS = {
    "E": [(19, 52.9), (26, 43.8), (53, 35.4), (87, 26.2)],
    "S": [(19, 51.9), (34, 42.8), (64, 34.4), (99, 25.3)],
    "W": [(19, 43.1), (43, 34.8), (76, 25.5)],
}


def wing_r_level(w, k, zm):
    if 19 <= k <= 111:
        r = 0.0
        for frm, rad in REG_TIERS[w]:
            if k >= frm:
                r = rad
        return r
    return wing_r(OSM_WINGS[w]["steps"], zm)


def hub_r(z):
    for h, r in OSM_HUB:
        if h >= z:
            return r
    return 0.6


LABELS = {-3: "B2", -2: "B1", -1: "C", 0: "G"}
CAT_RU = {
    "parking": "Паркинг", "hotel": "Armani Hotel", "armani_residence": "Armani Residences",
    "residence": "The Residences", "mechanical": "Технический этаж", "sky_lobby": "Sky lobby",
    "corporate": "Corporate Suites", "observation": "Смотровая / лаунж", "restaurant": "Ресторан",
    "broadcast": "Связь и вещание", "spire": "Шпиль", "unknown": "Неизвестно", "other": "Другое",
}


def main():
    zoning = load("zoning.json")
    reg = load("units_from_records.json")
    verified = load("units_verified.json")
    types = load("unit_types.json")
    uunits = load("user_units.json")
    ulist = load("user_listings.json")["listings"]
    ustock = load("user_stock.json")
    plates = load("floor_plates.json")
    charges = load("service_charges_mollak.json")
    ac = load("armani_corporate_units.json")
    docfacts = load("user_doc_facts.json")

    # ------------------------------------------------------------ уровни
    levels = []
    for z in zoning:
        if z["from"] > 163:
            continue
        for k in range(z["from"], min(z["to"], 163) + 1):
            z0, z1 = elev(k), elev(k + 1)
            zm = (z0 + z1) / 2
            levels.append({
                "k": k, "label": LABELS.get(k, str(k)),
                "z0": round(z0, 2), "z1": round(z1, 2),
                "cat": z["category"], "zi": zoning.index(z),
                "R": [round(wing_r_level(w, k, zm), 1) if k >= 0 else 0 for w in "ESW"],
                "hub": round(hub_r(zm), 1),
                "units": [],
            })
    lv = {l["k"]: l for l in levels}

    # ------------------------------------------------------------ юниты (реестр DLD)
    tower = [x for x in reg if x.get("dld_project_id") == "1462" and x.get("dld_building_number") in ("1", "3")]
    excluded_other_building = [x["unit"] for x in reg if x not in tower]

    ver = collections.defaultdict(list)
    for v in verified:
        ver[str(v["unit"])].append(v)
    uu = {str(x["unit"]): x for x in uunits if x.get("usage") != "other_large_units_low_floors"}
    lst = collections.defaultdict(list)
    for l in ulist:
        lst[str(l["unit"])].append({"url": l["listing_url"], "date": l.get("date"), "file": l["source_file"]})

    # каталог планировок: совпадение по числу спален и площади (±1 sq ft)
    cat = []
    for t in types:
        if t.get("area_sqft_min") is None or not t.get("type_code"):
            continue
        cat.append({"code": t["type_code"], "beds": t["bedrooms"], "a0": t["area_sqft_min"], "a1": t["area_sqft_max"],
                    "src": [s for s in t.get("sources", []) if "bayut.com" in s][:2] or t.get("sources", [])[:1]})

    armani_pos = {}
    for p in plates:
        if p.get("floors") == "9-16":
            for q in p["positions"]:
                armani_pos[q["suffix"]] = q
            armani_plate = {k: p.get(k) for k in ("numbering_direction", "orientation_note", "sources", "units_per_floor_basis")}

    pimg = json.load(open(os.path.join(ROOT, "build", "plan_images.json")))
    # объявления с видами (собраны по ссылкам из файлов брокера) и проверка раскладки по фото
    lres = collections.defaultdict(list)
    for fn in sorted(glob.glob(os.path.join(RN, "listings", "result*.json"))):
        for r in json.load(open(fn, encoding="utf-8")):
            lres[str(r["unit"])].append(r)
    vf_path = os.path.join(RN, "listings", "view_fit.json")
    vfit = json.load(open(vf_path, encoding="utf-8")) if os.path.exists(vf_path) else None
    sect = {e["unit"]: e["sector"] for e in vfit["evidence"]} if vfit else {}
    units, specials = [], []
    area_checks = []
    for x in tower:
        un = x["unit"]
        sub = x["dld_property_sub_type"]
        if not un.isdigit():
            specials.append({"unit": un, "floor_dld": x["floor"], "type": sub, "sqm": x["area_sqm"],
                             "sqft": round(x["area_sqm"] * SQFT), "src": x["source_url"]})
            continue
        f = int(x["floor"])
        assert un.startswith(str(f)) and len(un) == len(str(f)) + 2, un
        pos = un[-2:]
        sqft = round(x["area_sqm"] * SQFT)
        kind = {"Flat": "flat", "Office": "office", "Shop": "shop"}.get(sub, sub.lower())
        zone = "armani" if (kind == "flat" and 9 <= f <= 16) else ("residence" if kind == "flat" else kind)
        u = {"u": un, "f": f, "p": pos, "kind": kind, "zone": zone,
             "beds": x["bedrooms"], "rooms": x["rooms_dld"],
             "sqm": x["area_sqm"], "sqft": sqft,
             "balc": float(x["balcony_sqm"] or 0), "park": x["parking"] or None,
             "created": x.get("registry_creation_date") or None, "pid": x["dld_property_id"]}
        # каталог
        if kind == "flat" and zone == "residence" and x["bedrooms"] is not None:
            m = [c for c in cat if c["beds"] == x["bedrooms"] and c["a0"] - 1 <= sqft <= c["a1"] + 1
                 and not c["code"].lower().startswith("armani")]
            exact = [c for c in m if c["a0"] <= sqft <= c["a1"]]
            m = exact or m
            if m:
                u["type"] = []
                for c in m[:3]:
                    t = {"code": c["code"], "src": c["src"]}
                    ids = [i for i in re.findall(r"details-(\d+)", " ".join(c["src"])) if i in pimg["bayut"]]
                    if ids:
                        t["img"] = "plans/bayut/fp%s.jpg" % ids[0]
                    u["type"].append(t)
        # подтверждения из открытых источников
        if un in ver:
            u["ver"] = [{"view": v.get("view"), "note": v.get("note"), "src": v.get("source"),
                         "conf": v.get("confidence"), "sqft": v.get("area_sqft")} for v in ver[un]]
        # Armani key plan
        if zone == "armani" and pos in armani_pos:
            q = armani_pos[pos]
            u["kp"] = {"wing": q.get("wing")}
            if pos in pimg["armani"]:
                u["kp"]["img"] = "plans/armani/suite%s.jpg" % pos
        OFFER = {"01": 1138, "02": 2036, "03": 2663, "04": 2923, "05": 2728, "06": 2033, "07": 1868}
        if kind == "flat" and 88 <= f <= 98 and pos in OFFER and abs(sqft - OFFER[pos]) <= 6:
            u["plan2"] = "plans/offer/Unit_%s.jpg" % pos
        if un in pimg["emaar"]:
            u["plan"] = "plans/emaar/%s.jpg" % un
        # данные брокера
        if un in uu:
            b = uu[un]
            tx = [{"d": t["date"], "t": t["type"], "aed": t["amount_aed"]} for t in b["transactions"]]
            if tx:
                u["tx"] = sorted(tx, key=lambda t: t["d"] or "")
            if b.get("area_sqm"):
                area_checks.append((un, x["area_sqm"], b["area_sqm"]))
                if abs(x["area_sqm"] - b["area_sqm"]) > 0.5:
                    u["bk_sqm"] = b["area_sqm"]
        if un in lst:
            u["lst"] = lst[un]
        if un in lres:
            u["lv"] = [{"url": r["url"], "ok": bool(r.get("fetched")), "live": r.get("live"), "title": r.get("title"),
                        "deal": r.get("deal"), "aed": r.get("price_aed") if isinstance(r.get("price_aed"), (int, float)) else None,
                        "sqft": r.get("size_sqft") if isinstance(r.get("size_sqft"), (int, float)) else None,
                        "views": [str(v)[:160] for v in (r.get("view_phrases") or [])[:4]], "vf": r.get("view_field"),
                        "photo": r.get("photo_view_observation"), "furn": r.get("furnishing"), "occ": r.get("occupancy"),
                        "match": r.get("matches_registry")} for r in lres[un]]
        if un in sect:
            u["vs"] = sect[un]
        units.append(u)
        if f in lv:
            lv[f]["units"].append(un)
    units.sort(key=lambda u: (u["f"], u["p"]))
    for l in levels:
        l["units"].sort()

    # ------------------------------------------------------------ сток брокера
    bed_map = {"Studio": 0, "1 B/R": 1, "2 B/R": 2, "2 B/R + M": 2, "3 B/R+ M": 3, "3 B/R + M": 3}
    stock = []
    for i, s in enumerate(ustock):
        beds = bed_map.get(s["bedrooms"].strip())
        cand = [u["u"] for u in units if u["kind"] == "flat" and u["beds"] == beds and abs(u["sqft"] - s["size_sqft"]) <= 1]
        stock.append({"id": "s%02d" % (i + 1), "beds_text": s["bedrooms"].strip(), "beds": beds,
                      "avail": s["availability"], "furn": s["furnishing_status"], "view": s["view"],
                      "sqft": s["size_sqft"], "price_text": s["price_text"], "aed": s["price_aed"],
                      "cand": cand})

    # ------------------------------------------------------------ рынок: все объявления порталов по башне
    market = []
    mc_path = os.path.join(RN, "listings", "market_cards.json")
    mres = {}
    for fn in sorted(glob.glob(os.path.join(RN, "listings", "[mpz]result*.json"))):
        for r in json.load(open(fn, encoding="utf-8")):
            mres[r["id"]] = r
    flat_sq = collections.defaultdict(list)
    for u in units:
        if u["kind"] == "flat":
            flat_sq[u["sqft"]].append(u["u"])
    if os.path.exists(mc_path):
        for c in json.load(open(mc_path, encoding="utf-8")):
            sq = round(c["sqft"])
            cand = sorted(set(n for k in (sq - 1, sq, sq + 1) for n in flat_sq.get(k, [])), key=int)
            if not cand:
                continue
            m = {"id": c["id"], "site": "PF" if c["site"] == "propertyfinder" else "Bayut", "deal": c["deal"], "url": c["url"],
                 "title": c.get("title"), "beds": c.get("beds"), "sqft": sq, "aed": c.get("aed"), "n": len(cand),
                 "st": len(set(x.split("/")[1] for x in c["stacks"]))}
            r = mres.get(c["id"])
            if r and r.get("fetched"):
                m["d"] = {"live": r.get("live"), "views": [str(v)[:140] for v in (r.get("view_phrases") or [])[:3]],
                          "floor": [str(v)[:80] for v in (r.get("floor_phrases") or [])[:2]], "fl": r.get("floor_number") if isinstance(r.get("floor_number"), int) else None,
                          "photo": r.get("photo_view_observation"), "sec": r.get("photo_sector") if r.get("photo_confidence") in ("high", "medium") else None}
            market.append(m)

    # ------------------------------------------------------------ сверки
    counts = collections.Counter()
    for u in units:
        if u["zone"] == "armani":
            counts["armani"] += 1
        elif u["zone"] == "residence":
            counts["residence"] += 1
            counts["res_%s" % u["beds"]] += 1
        else:
            counts[u["kind"]] += 1
    mism = [(a, r, b) for a, r, b in area_checks if abs(r - b) > 0.5]

    data = {
        "meta": {
            "generated": datetime.date.today().isoformat(),
            "registry": {
                "name": "DLD Units (Dubai Pulse dld_units-open), снимок 2026-10-22, через зеркало на GitHub",
                "url": "https://www.dubaipulse.gov.ae/data/dld-registration/dld_units-open",
                "check": "147 сделок 2026 года с официального шлюза DLD совпали с зеркалом по площади и парковочным местам",
            },
            "counts": dict(counts),
            "units_total": len(units),
            "excluded_other_building": len(excluded_other_building),
            "broker_area_check": {"compared": len(area_checks), "mismatch_gt_0_5_sqm": len(mism), "examples": mism[:10]},
            "anchors": [{"level": a, "m": z, "what": w, "url": s} for a, z, w, s in ANCHORS],
            "top_m": TOP,
            "wings": {k: {"bearing": v["bearing"], "steps": v["steps"]} for k, v in OSM_WINGS.items()},
            "hub_steps": OSM_HUB,
            "reg_tiers": REG_TIERS,
            "geometry_sources": [
                {"t": "OpenStreetMap, контур башни way 446646206 и 37 building:part (ODbL)", "u": "https://www.openstreetmap.org/way/446646206"},
                {"t": "Abdelrazaq (Samsung/SOM): три крыла под 120°, шестиугольное ядро, 4 пролёта на крыло, модуль 9 м", "u": "https://global.ctbuh.org/resources/papers/download/1968-validating-the-structural-behavior-and-response-of-burj-khalifa.pdf"},
                {"t": "CTBUH Skyscraper Center: 828 м, 163 этажа", "u": "https://www.skyscrapercenter.com/building/burj-khalifa/3"},
            ],
            "armani_plate": armani_plate,
            # Сведения приложения Dubai REST (DLD) по проекту 1462 — со скриншотов брокера; сейчас в приложении этих экранов нет
            "dld_rest": {"project_no": 1462, "name": "Burj Khalifa Towers", "status": "Finished", "area_sqm": 332636.57, "units": 1080,
                         "registered": "26-01-2014", "started": "01-01-2004", "completion": "01-01-2012",
                         "commercial": 40, "residential": 1040, "beds": {"0": 28, "1": 362, "2": 515, "3": 109, "4": 24, "5": 2},
                         "manager": "EMAAR COMMUNITY MANAGEMENT (L.L.C)", "manager_no": "556074"},
            "usd_rate": 3.6725,
            "view_fit": vfit,
            "layout_zones": [
                {"id": "9-16", "from": 0, "to": 18, "start": 0, "fixed": True, "basis": "key plan Emaar с номерами сьютов и стрелкой севера"},
                {"id": "19-37", "from": 19, "to": 42, "start": 2, "basis": "фото из окон в объявлениях + группы площадей в реестре DLD"},
                {"id": "43-72", "from": 43, "to": 75, "start": 1, "basis": "фото из окон в объявлениях"},
                {"id": "76-107", "from": 76, "to": 163, "start": 1, "basis": "фото из объявлений без номера квартиры (по площади и стояку), своих объявлений с номером почти нет"},
            ],
            "service_charges": [{"group": c["property_group"], "usage": c["usage"], "year": c["year"], "aed_sqft": c["total_aed_per_sqft"]}
                                for c in charges],
            "service_charges_src": "https://dubailand.gov.ae/en/eservices/service-charge-index-overview/",
        },
        "zones": [{"from": z["from"], "to": z["to"], "cat": z["category"], "use": z["use"], "conf": z["confidence"],
                   "notes": re.sub(r"^Integer key:.*?\(numbering not published\)\.\s*", "", z.get("notes", "")), "src": z["sources"]}
                  for z in zoning],
        "levels": levels,
        "units": units,
        "specials": specials,
        "stock": stock,
        "market": market,
        "hotel": {k: ac["armani_hotel"].get(k) for k in ("total_keys", "levels", "room_categories", "status_note", "sources")},
        "corporate": {k: ac["corporate_suites"].get(k) for k in ("official_statements", "count_conflict", "sold_as", "shell_spec", "sources")},
        "venues": ac["venues"],
        "docfacts": [d for d in docfacts if "13101" in json.dumps(d, ensure_ascii=False) or "13301" in json.dumps(d, ensure_ascii=False)],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print("units", len(units), dict(counts))
    print("specials", specials)
    print("area check", len(area_checks), "mismatch", len(mism), mism[:8])
    print("stock candidates", [(s["id"], s["sqft"], len(s["cand"])) for s in stock])
    print("size", os.path.getsize(OUT))


if __name__ == "__main__":
    main()
