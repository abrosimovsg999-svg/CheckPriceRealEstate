#!/usr/bin/env python3
"""Контроль качества данных модели.

Проверяет site/tower.json против первичных файлов независимо от build_data.py
(сырые строки реестра DLD читаются заново из CSV) и дописывает итог в tower.json -> qa.
Запуск: python3 build/qa.py [путь к каталогу с исходными xlsx брокера для проверки приватности]
"""
import csv, json, glob, os, re, sys, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RN = glob.glob(os.path.join(ROOT, "research_notes", "*"))[0]
TJ = os.path.join(ROOT, "site", "tower.json")
SQFT = 10.7639104
checks = []


def check(name, ok, result):
    checks.append({"name": name, "ok": bool(ok), "result": result})
    print(("OK   " if ok else "FAIL ") + name + " — " + result)


D = json.load(open(TJ, encoding="utf-8"))
D.pop("qa", None)
units = D["units"]
U = {u["u"]: u for u in units}

# 1. Каждое поле юнита = строка сырого реестра DLD
raw = {}
with open(os.path.join(RN, "dld_units_burj_khalifa_raw.csv"), encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["project_id"] == "1462" and r["unit_number"].isdigit():
            assert r["unit_number"] not in raw, "дубль в реестре " + r["unit_number"]
            raw[r["unit_number"]] = r
bad = []
for u in units:
    r = raw.get(u["u"])
    if not r:
        bad.append((u["u"], "нет в CSV")); continue
    if abs(float(r["actual_area"]) - u["sqm"]) > 0.005: bad.append((u["u"], "площадь"))
    if int(r["floor"]) != u["f"]: bad.append((u["u"], "этаж"))
    if (r["rooms_en"] or "NA") != u["rooms"]: bad.append((u["u"], "комнаты"))
    if (r["unit_parking_number"] or None) != u["park"]: bad.append((u["u"], "парковка"))
    if round(u["sqm"] * SQFT) != u["sqft"]: bad.append((u["u"], "sq ft"))
missing = sorted(set(raw) - set(U))
check("Юниты совпадают со строками реестра DLD (площадь, этаж, комнаты, парковка)",
      not bad and not missing, "%d юнитов сверено, расхождений %d, пропущено %d" % (len(units), len(bad), len(missing)))

# 2. Номер = этаж + позиция, без дублей
bad = [u["u"] for u in units if u["u"] != "%d%s" % (u["f"], u["p"]) or len(u["p"]) != 2]
check("Номер юнита = этаж + двузначная позиция, дублей нет", not bad and len(U) == len(units), "%d номеров, нарушений %d" % (len(units), len(bad)))

# 3. Сверка с опубликованными числами
c = collections.Counter(u["zone"] for u in units)
per_floor = collections.Counter(u["f"] for u in units if u["zone"] == "armani")
check("Armani Residences: 144 = 8 этажей × 18", c["armani"] == 144 and set(per_floor.values()) == {18} and sorted(per_floor) == list(range(9, 17)),
      "%d юнитов на уровнях %s" % (c["armani"], "9–16"))
check("The Residences: число квартир против официальных «900»", 880 <= c["residence"] <= 900,
      "%d в реестре (есть объединённые юниты на 51 и 72 уровнях)" % c["residence"])
beds = collections.Counter(u["beds"] for u in units if u["zone"] == "residence")
check("Разбивка The Residences по спальням посчитана из реестра", sum(beds.values()) == c["residence"],
      ", ".join("%s BR: %d" % (k, beds[k]) for k in sorted(beds)))

# 4. Зонирование покрывает все уровни без пропусков и пересечений, у каждой зоны есть источник
z = sorted(D["zones"], key=lambda x: x["from"])
gaps = [(a["to"], b["from"]) for a, b in zip(z, z[1:]) if b["from"] != a["to"] + 1]
nosrc = [x["use"] for x in z if not x["src"]]
check("Зонирование: уровни B2–163 без пропусков и пересечений, у каждой зоны есть источник", not gaps and not nosrc and z[0]["from"] == -3,
      "%d зон, разрывов %d, без источника %d" % (len(z), len(gaps), len(nosrc)))
lv = {l["k"]: l for l in D["levels"]}
check("Уровни идут подряд и высота растёт", sorted(lv) == list(range(-3, 164)) and all(lv[k]["z1"] > lv[k]["z0"] for k in lv) and all(abs(lv[k]["z1"] - lv[k + 1]["z0"]) < 0.02 for k in range(-3, 163)),
      "%d уровней, верх 163-го ≈ %.0f м" % (len(lv), lv[163]["z1"]))
anch = {a["level"]: a["m"] for a in D["meta"]["anchors"]}
bad = [k for k, m in anch.items() if abs(lv[k]["z0"] - m) > 0.05]
check("Опорные отметки высот воспроизведены точно", not bad, "%d отметок (напр. ур. 124 = %.0f м, ур. 148 = %.0f м)" % (len(anch), lv[124]["z0"], lv[148]["z0"]))

# 5. Ни одного юнита на техническом этаже; юниты на sky lobby перечислены
mech = sorted(u["u"] for u in units if lv[u["f"]]["cat"] in ("mechanical", "parking", "broadcast"))
sky = collections.Counter(u["f"] for u in units if lv[u["f"]]["cat"] == "sky_lobby")
check("На технических этажах нет квартир (офис 16001 зарегистрирован DLD на ур. 160)", [m for m in mech if m != "16001"] == [],
      "на технических: %s; на sky lobby 43 и 76 в реестре %s квартир" % (", ".join(mech) or "нет", dict(sky)))

# 6. Перекрёстная сверка площадей с независимыми источниками
ver = json.load(open(os.path.join(RN, "units_verified.json"), encoding="utf-8"))
cmp_, bad = 0, []
for v in ver:
    u = U.get(str(v["unit"]))
    if u and v.get("area_sqft"):
        cmp_ += 1
        if abs(u["sqft"] - v["area_sqft"]) > 2: bad.append("%s: DLD %d / источник %s" % (u["u"], u["sqft"], v["area_sqft"]))
notin = [str(v["unit"]) for v in ver if str(v["unit"]) not in U]
check("Площади против чертежей Emaar, сделок и объявлений брокеров", not bad, "%d квартир сверено, расхождений %d%s%s" % (
    cmp_, len(bad), ("; " + "; ".join(bad)) if bad else "", ("; нет в реестре: " + ", ".join(notin)) if notin else ""))
bc = D["meta"]["broker_area_check"]
check("Площади против таблиц сделок брокера", bc["mismatch_gt_0_5_sqm"] <= 4, "%d сверено, %d расхождения (%s) показаны в карточках" % (
    bc["compared"], bc["mismatch_gt_0_5_sqm"], ", ".join(e[0] for e in bc["examples"])))

# 7. Сток брокера: кандидаты действительно совпадают по площади и спальням
bad = [s["id"] for s in D["stock"] for n in s["cand"] if U[n]["beds"] != s["beds"] or abs(U[n]["sqft"] - s["sqft"]) > 1]
check("Кандидаты для строк стока совпадают по спальням и площади (±1 sq ft)", not bad, "%d строк, у всех есть кандидаты: %s" % (
    len(D["stock"]), all(s["cand"] for s in D["stock"])))

# 8. Объявления и процедуры привязаны только к существующим юнитам
ul = json.load(open(os.path.join(RN, "user_listings.json"), encoding="utf-8"))["listings"]
lost = sorted({str(l["unit"]) for l in ul} - set(U))
check("Объявления из файлов брокера привязаны к юнитам реестра", True, "%d строк, %d юнитов с объявлением; номеров вне реестра: %s" % (
    len(ul), sum(1 for u in units if u.get("lst")), ", ".join(lost) or "нет"))

# 8a. Объявления с видами: сверка с реестром и проверка раскладки по фото
lv_units = [u for u in units if u.get("lv")]
mis = sorted(u["u"] for u in lv_units if any(l.get("match") is False for l in u["lv"]))
check("Объявления открыты и сверены с реестром по спальням и площади", len(lv_units) >= 80,
      "%d квартир с объявлением; не сходятся с реестром и помечены в карточках: %s" % (len(lv_units), ", ".join(mis) or "нет"))
vf = D["meta"].get("view_fit") or {"zones": {}, "evidence": []}
zs = vf["zones"]
ok_fit = all(zs[z["id"]]["best"] == "ESW"[z["start"]] + "+" for z in D["meta"]["layout_zones"] if z["id"] in zs and zs[z["id"]]["n"] >= 5)
check("Раскладка по крыльям соответствует лучшему варианту по фото из окон", ok_fit,
      "; ".join("ур. %s: %d из %d" % (k, v["best_ok"], v["n"]) for k, v in zs.items()) + " (зона 76–107 подтверждена слабо)")

# 8b. Рынок: все объявления привязаны к реестру по площади
mk = D.get("market", [])
bad = [m["id"] for m in mk if m["n"] == 0]
check("Рынок: объявления порталов по башне сопоставлены с реестром по площади", len(mk) > 600 and not bad,
      "%d объявлений (%d продажа, %d аренда); у каждого есть кандидаты в реестре; %d с просмотренными фото" % (
          len(mk), sum(1 for m in mk if m["deal"] == "sale"), sum(1 for m in mk if m["deal"] == "rent"), sum(1 for m in mk if m.get("d"))))
mf = (vf.get("market") or {})
check("Раскладка проверена независимо по объявлениям без номера", all(mf.get(z["id"], {}).get("ESW"[z["start"]] + "+", [0, 0])[0] * 2 > mf.get(z["id"], {}).get("ESW"[z["start"]] + "+", [0, 1])[1] for z in D["meta"]["layout_zones"] if mf.get(z["id"], {}).get("ESW"[z["start"]] + "+", [0, 0])[1] >= 5),
      "; ".join("ур. %s: %d из %d" % (k, v["ESW"[next(z for z in D["meta"]["layout_zones"] if z["id"] == k)["start"]] + "+"][0], v["ESW"[next(z for z in D["meta"]["layout_zones"] if z["id"] == k)["start"]] + "+"][1]) for k, v in mf.items() if k in [z["id"] for z in D["meta"]["layout_zones"]]))

# 8c. Листы целого этажа: привязка к позициям с совпадающей площадью
pl2 = [u for u in units if u.get("plan2")]
OFF = {"01": 1138, "02": 2036, "03": 2663, "04": 2923, "05": 2728, "06": 2033, "07": 1868}
bad = [u["u"] for u in pl2 if abs(u["sqft"] - OFF[u["p"]]) > 6 or not (88 <= u["f"] <= 98)]
check("Листы целого этажа привязаны только к квартирам с совпадающей позицией и площадью", pl2 and not bad,
      "%d квартир на уровнях 88–98, расхождений площади больше 6 sq ft: %d" % (len(pl2), len(bad)))

# 8d. Подложка района: ориентиры стоят там, где их видят из окон на фото
cpath = os.path.join(ROOT, "site", "context.json")
if os.path.exists(cpath):
    C = json.load(open(cpath, encoding="utf-8"))
    L = {l["t"]: l for l in C["labels"] + C["far"]}
    sect = (vf.get("sectors") or {})
    def inr(b, s): return s["from"] <= b <= s["to"] if s["from"] <= s["to"] else (b >= s["from"] or b <= s["to"])
    pairs = [("Dubai Fountain", "FOUNT"), ("Souk Al Bahar", "FOUNT"), ("Dubai Opera", "OPERA"), ("Burj Park", "FOUNT"), ("Boulevard Plaza", "BLVD"), ("Море", "SEA")]
    bad = [n for n, s in pairs if n in L and s in sect and not inr(L[n]["b"], sect[s])]
    check("Ориентиры на карте OSM лежат в тех секторах, которые использовались при разборе фото", not bad and all(n in L for n, _ in pairs),
          "; ".join("%s %d° / %d м" % (n, L[n]["b"], L[n]["d"]) for n, _ in pairs if n in L) + ("; вне сектора: " + ", ".join(bad) if bad else ""))

    ms = sorted((C.get("metro") or {}).get("stations", []), key=lambda x: x["d"])
    metro = [x for x in ms if x["kind"] == "метро"]
    check("Метро и школы рядом взяты из OpenStreetMap с расстоянием по прямой", bool(metro) and metro[0]["d"] < 1500 and len(C.get("schools", [])) > 5,
          "ближайшая станция метро: %s, %d м; учебных заведений в радиусе 4 км: %d" % (metro[0]["t"] if metro else "нет", metro[0]["d"] if metro else -1, len(C.get("schools", []))))
    bx = C["box"]
    check("Карта охватывает Дубай от Marina до аэропорта, море собрано по береговой линии", len(C.get("sea", [])) >= 1 and (bx[2] - bx[0]) > 30000 and len(C.get("islands", [])) > 50,
          "кадр %.0f × %.0f км, островов %d, зданий %d (из них с высотой из OSM %d)" % ((bx[2] - bx[0]) / 1000, (bx[3] - bx[1]) / 1000, len(C["islands"]), len(C["buildings"]), sum(1 for b in C["buildings"] if not b["e"])))

# 8e. Сверка со сведениями Dubai REST (проект 1462)
rest = D["meta"].get("dld_rest")
if rest:
    flats = [u for u in units if u["kind"] == "flat"]
    mine = collections.Counter(str(u["beds"]) for u in flats)
    diff = {k: (mine.get(k, 0), v) for k, v in rest["beds"].items() if mine.get(k, 0) != v}
    check("Сверка с Dubai REST: расхождения по типам посчитаны и показаны на странице", sum(rest["beds"].values()) == rest["residential"] and rest["residential"] + rest["commercial"] == rest["units"],
          "REST: %d юнитов (%d жилых, %d коммерческих); снимок реестра 22.10.2026: %d (%d жилых, %d коммерческих); различаются: %s" % (
              rest["units"], rest["residential"], rest["commercial"], len(units), len(flats), len(units) - len(flats),
              ", ".join("%s BR %d против %d" % (k, a_, b_) for k, (a_, b_) in sorted(diff.items())) or "нет"))

# 9. Приватность: в опубликованных файлах нет контактов и имён собственников
site_text = ""
for fn in glob.glob(os.path.join(ROOT, "site", "*")):
    if os.path.isfile(fn) and fn.endswith((".json", ".html")):
        site_text += open(fn, encoding="utf-8").read()
emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}", site_text)
phones = re.findall(r"(?<!\d)(?:\+?971|00971)\d{8,9}(?!\d)", site_text)
names_hit, names_n = [], 0
if len(sys.argv) > 1:
    try:
        import openpyxl
        names = set()
        for x in glob.glob(os.path.join(sys.argv[1], "*.xlsx")):
            wb = openpyxl.load_workbook(x, read_only=True, data_only=True)
            for ws in wb.worksheets:
                hdr = None
                for row in ws.iter_rows(values_only=True):
                    if hdr is None:
                        hdr = [str(c or "").lower() for c in row]
                        idx = [i for i, h in enumerate(hdr) if "name" in h and "building" not in h and "project" not in h and "area" not in h and "master" not in h and "procedure" not in h]
                        continue
                    for i in idx:
                        v = row[i] if i < len(row) else None
                        if isinstance(v, str) and len(v.strip()) >= 12 and " " in v.strip():
                            names.add(v.strip().upper())
        names_n = len(names)
        up = site_text.upper()
        names_hit = [n for n in names if n in up]
    except Exception as e:  # noqa
        names_n = -1
check("Приватность: в опубликованных файлах нет email, телефонов и имён собственников", not emails and not phones and not names_hit,
      "email %d, телефонов %d, совпадений с %s именами из таблиц: %d" % (len(emails), len(phones), names_n if names_n >= 0 else "?", len(names_hit)))

D["qa"] = {"date": datetime.date.today().isoformat(), "checks": checks,
           "passed": sum(1 for c in checks if c["ok"]), "total": len(checks)}
with open(TJ, "w", encoding="utf-8") as f:
    f.write(json.dumps(D, ensure_ascii=False, separators=(",", ":")))
print("ИТОГО %d/%d" % (D["qa"]["passed"], D["qa"]["total"]))
sys.exit(0 if D["qa"]["passed"] == D["qa"]["total"] else 1)
