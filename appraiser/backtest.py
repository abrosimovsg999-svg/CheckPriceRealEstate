"""Walk-forward leave-one-out backtest on real DLD sales.

    python -m appraiser.backtest [--building KEY] [--months 36] [--write]

Without --building every registry building is checked; --write regenerates docs/BACKTEST.md (one section per
building) and data/calibration.json ({building key: figures of the method the bot runs}). A building with no
scored estimate gets no calibration entry.

For every eligible sale in the window a UnitCard is built from its area and bedrooms and estimated
using ONLY transactions dated strictly before that sale (no leakage, same-day sales excluded).
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

from appraiser import buildings, estimate as est
from appraiser.comps import MIN_COMPS, is_eligible_sale, months_before
from appraiser.dld.store import load_meta, load_transactions
from appraiser.models import Transaction, UnitCard

ROOT = Path(__file__).resolve().parents[1]
SIMPLE = "v1_median_iqr"
CLEAR_GAIN_PP = 1.5
COMPLEXITY = ("v1_median_iqr", "v1_p20_p80", "v2_layout_priority", "v3_time_adjusted")


def history_before(transactions: list[Transaction], d: date) -> list[Transaction]:
    return [t for t in transactions if t.date < d]


def run_method(building_key: str, transactions: list[Transaction], method: str, months: int = 36,
               today: Optional[date] = None, variant: str = "document") -> list[dict]:
    """variant: "document" - the sale's own bedroom count is given (a document that states it);
    "blind" - bedrooms unknown, the estimator infers them from area and falls back to area only (what the
    bot does for a Title Deed); "area_only" - bedrooms unknown and never inferred (forced, for comparison).
    All three replay the same sales on the same history."""
    today = today or max(t.date for t in transactions)
    start = months_before(today, months)
    out = []
    for t in transactions:
        if t.date < start or not is_eligible_sale(t, building_key) or t.bedrooms is None:
            continue
        unit = UnitCard(building_key=building_key, building_raw=building_key, unit_number=None, floor=None,
                        area_sqm=t.area_sqm, bedrooms=t.bedrooms if variant == "document" else None,
                        property_type="apartment", doc_type="manual")
        kw = {"infer_missing_bedrooms": False} if variant == "area_only" else {}
        e = est.estimate_unit(unit, history_before(transactions, t.date), t.date, None, method=method, **kw)
        out.append({"tx": t.transaction_number, "bedrooms": t.bedrooms, "status": e.status, "actual": t.price_aed,
                    "basis": e.bedrooms_basis, "inferred_bedrooms": e.unit.bedrooms if variant != "document" else None,
                    "low": e.low_aed, "mid": e.mid_aed, "high": e.high_aed,
                    "wide_low": e.wide_low_aed, "wide_high": e.wide_high_aed, "n_comps": len(e.comps)})
    return out


def summarise(results: list[dict]) -> dict:
    """n_tested = sales replayed; n_ok = sales that got a number (the only ones the error and
    coverage figures are computed on)."""
    ok = [r for r in results if r["status"] == "ok"]
    n = len(results)
    ape = [abs(r["mid"] - r["actual"]) / r["actual"] * 100 for r in ok]
    wide = [r for r in ok if r.get("wide_low") is not None and r.get("wide_high") is not None]
    return {
        "n_tested": n, "n_ok": len(ok),
        "insufficient_pct": round(100 * (n - len(ok)) / n, 1) if n else None,
        "mdape_pct": round(statistics.median(ape), 2) if ape else None,
        "mape_pct": round(statistics.mean(ape), 2) if ape else None,
        "in_range_pct": round(100 * sum(r["low"] <= r["actual"] <= r["high"] for r in ok) / len(ok), 1) if ok else None,
        "median_range_width_pct": round(100 * statistics.median((r["high"] - r["low"]) / r["mid"] for r in ok), 1) if ok else None,
        "in_wide_pct": round(100 * sum(r["wide_low"] <= r["actual"] <= r["wide_high"] for r in wide) / len(wide), 1) if wide else None,
        "median_wide_width_pct": round(100 * statistics.median((r["wide_high"] - r["wide_low"]) / r["mid"] for r in wide), 1) if wide else None,
        "median_wide_down_pct": round(100 * statistics.median((r["mid"] - r["wide_low"]) / r["mid"] for r in wide), 1) if wide else None,
        "median_wide_up_pct": round(100 * statistics.median((r["wide_high"] - r["mid"]) / r["mid"] for r in wide), 1) if wide else None,
    }


def by_comp_count(results: list[dict]) -> dict:
    ok = [r for r in results if r["status"] == "ok"]
    few = est.FEW_COMPS
    return {f"lt{few}": summarise([r for r in ok if r["n_comps"] < few]),
            f"ge{few}": summarise([r for r in ok if r["n_comps"] >= few])}


def evaluate(building_key: str, transactions: list[Transaction], months: int = 36,
             methods=est.METHODS) -> dict:
    report = {}
    for m in methods:
        res = run_method(building_key, transactions, m, months)
        report[m] = {"all": summarise(res),
                     "by_bedrooms": {str(b): summarise([r for r in res if r["bedrooms"] == b])
                                     for b in sorted({r["bedrooms"] for r in res})},
                     "by_comp_count": by_comp_count(res)}
    return report


NO_BEDROOMS_METHOD = est.DEFAULT_METHOD


def evaluate_no_bedrooms(building_key: str, transactions: list[Transaction], months: int = 36) -> dict:
    """Bedroom-less variants of the working method on the same sales as the documented one.

    "inferred" / "area_only" (calibration of the bot's answers) are the parts of the "blind" run where the
    estimator did the one or the other; "forced_area_only" never infers (comparison only)."""
    m = NO_BEDROOMS_METHOD
    runs = {v: run_method(building_key, transactions, m, months, variant=v) for v in ("document", "blind", "area_only")}

    def full(res):
        return {**summarise(res), "by_comp_count": by_comp_count(res)}
    blind = runs["blind"]
    inf = [r for r in blind if r["basis"] == "inferred"]
    right = [r for r in inf if r["inferred_bedrooms"] == r["bedrooms"]]
    return {"method": m,
            "document": full(runs["document"]), "blind": full(blind),
            "inferred": full(inf), "area_only": full([r for r in blind if r["basis"] == "area_only"]),
            "forced_area_only": full(runs["area_only"]),
            "n_inferred": len(inf), "n_inferred_right": len(right), "n_blind": len(blind)}


def recommend(report: dict) -> tuple[str, str]:
    base = report[SIMPLE]["all"]
    best, why = SIMPLE, "ни один вариант не лучше базового более чем на 1.5 п.п. MdAPE при не худшем попадании в диапазон"
    if base["mdape_pct"] is None:
        return SIMPLE, "недостаточно данных для сравнения; оставлен базовый метод"
    cands = [(m, r["all"]) for m, r in report.items() if m != SIMPLE and r["all"]["mdape_pct"] is not None
             and r["all"]["in_range_pct"] >= base["in_range_pct"]]
    cands.sort(key=lambda x: x[1]["mdape_pct"])
    if cands and base["mdape_pct"] - cands[0][1]["mdape_pct"] > CLEAR_GAIN_PP:
        top = cands[0][1]["mdape_pct"]
        # prefer the simplest variant whose MdAPE is within 1.5 pp of the best one
        order = {m: i for i, m in enumerate(COMPLEXITY)}
        best = min((c for c in cands if c[1]["mdape_pct"] - top <= CLEAR_GAIN_PP), key=lambda c: order.get(c[0], 99))[0]
        gain = base["mdape_pct"] - report[best]["all"]["mdape_pct"]
        why = f"MdAPE ниже базового на {gain:.1f} п.п. при не худшем попадании в диапазон (из подходящих взят самый простой)"
    return best, why


def _fmt(v, suf=""):
    return "—" if v is None else f"{v}{suf}"


def _building_section(key: str, report: dict, rec: str, why: str, meta: dict, nb: Optional[dict] = None) -> list[str]:
    name = buildings.BUILDINGS[key]["name_ru"]
    method = est.DEFAULT_METHOD
    note = buildings.comp_pool(key).get("method_note")
    L = [f"## {name} (`{key}`)", "",
         f"Данные DLD: {meta.get('min_date')} — {meta.get('max_date')}, сделок в файле: {meta.get('row_count')}.", ""]
    if note:
        L += [f"Особенность выборки: {note}", ""]
    if report[method]["all"]["n_ok"] == 0:
        L += ["**Бэктест не дал ни одной оценки с цифрой** (слишком мало сделок для порога аналогов): калибровки по этому "
              "зданию нет, а ответ бота прямо пишет, что точность метода для него не проверена.", ""]
    L += ["### Результаты по методам", "",
          "| Метод | Проверено | С цифрой | Мало данных | MdAPE | Средняя ошибка | В основном диапазоне | Его ширина | В возможном диапазоне | Его ширина |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m, r in report.items():
        a = r["all"]
        L.append(f"| {m} | {a['n_tested']} | {a['n_ok']} | {_fmt(a['insufficient_pct'], '%')} | {_fmt(a['mdape_pct'], '%')} | "
                 f"{_fmt(a['mape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['median_range_width_pct'], '%')} | "
                 f"{_fmt(a['in_wide_pct'], '%')} | {_fmt(a['median_wide_width_pct'], '%')} |")
    L += ["", f"### По спальням (метод {method})", "",
          "| Спальни | Проверено | С цифрой | Мало данных | MdAPE | В основном | В возможном |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for b, a in report[method]["by_bedrooms"].items():
        L.append(f"| {'студия' if b == '0' else b} | {a['n_tested']} | {a['n_ok']} | {_fmt(a['insufficient_pct'], '%')} | "
                 f"{_fmt(a['mdape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['in_wide_pct'], '%')} |")
    few = est.FEW_COMPS
    L += ["", f"### По числу аналогов (метод {method})", "",
          "| Аналогов | Оценок | MdAPE | В основном | В возможном |", "| --- | --- | --- | --- | --- |"]
    for k, label in ((f"lt{few}", f"{MIN_COMPS}–{few - 1}"), (f"ge{few}", f"{few} и больше")):
        a = report[method]["by_comp_count"][k]
        L.append(f"| {label} | {a['n_ok']} | {_fmt(a['mdape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['in_wide_pct'], '%')} |")
    base, cur = report[SIMPLE]["all"]["mdape_pct"], report[method]["all"]["mdape_pct"]
    if rec == method:
        verdict = f"Рабочий метод `{method}` совпадает с рекомендацией."
    elif base is not None and cur is not None:
        verdict = (f"Правило выбора (новый метод должен обыграть базовый больше чем на {CLEAR_GAIN_PP} п.п. MdAPE) "
                   f"рабочий `{method}` не подтверждает: его выигрыш у `{SIMPLE}` {base - cur:+.1f} п.п. — в пределах шума. "
                   "Рабочий метод не менялся (он общий для всех зданий; смена — решение владельца).")
    else:
        verdict = f"Рабочий метод `{method}` не менялся."
    lt, ge = report[method]["by_comp_count"][f"lt{few}"], report[method]["by_comp_count"][f"ge{few}"]
    if lt["mdape_pct"] is None or ge["mdape_pct"] is None:
        grp = f"Для сравнения групп {MIN_COMPS}–{few - 1} и {few}+ аналогов оценок не хватает."
    elif lt["mdape_pct"] - ge["mdape_pct"] > CLEAR_GAIN_PP:
        grp = f"Оценки на {MIN_COMPS}–{few - 1} аналогах заметно хуже, чем на {few}+."
    else:
        grp = (f"Оценки на {MIN_COMPS}–{few - 1} аналогах по точности от {few}+ на этих данных не отличаются "
               f"(выборки малы): уверенность не выше C при меньше {few} аналогов — осторожность, а не вывод бэктеста.")
    L += ["", grp, "", f"Рекомендация по этому зданию: `{rec}`. Причина: {why}. {verdict}", ""]
    if nb:
        L += _no_bedrooms_section(nb)
    return L


def _no_bedrooms_section(nb: dict) -> list[str]:
    L = [f"### Документ без числа спален (метод {nb['method']})", "",
         "Title Deed число спален не указывает, и брокера об этом не спрашивают. Те же продажи прогнаны в трёх вариантах: "
         "спальни известны (как если бы они были в документе); спальни неизвестны, и бот определяет их по площади "
         "сделок здания, а если не получается — подбирает аналоги только по площади; принудительно только по площади "
         "(для сравнения).", "",
         "| Вариант | Проверено | С цифрой | Мало данных | MdAPE | В основном | В возможном |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    rows = (("Спальни известны (в документе есть)", "document"),
            ("Спальни неизвестны: как работает бот (определение по площади, иначе по площади)", "blind"),
            ("— из них число спален определено по площади", "inferred"),
            ("— из них определить не удалось, аналоги только по площади", "area_only"),
            ("Только по площади, принудительно (для сравнения)", "forced_area_only"))
    for label, k in rows:
        a = nb[k]
        L.append(f"| {label} | {a['n_tested']} | {a['n_ok']} | {_fmt(a['insufficient_pct'], '%')} | {_fmt(a['mdape_pct'], '%')} | "
                 f"{_fmt(a['in_range_pct'], '%')} | {_fmt(a['in_wide_pct'], '%')} |")
    L.append("")
    if nb["n_inferred"]:
        L.append(f"Число спален определено по площади в {nb['n_inferred']} из {nb['n_blind']} проверенных продаж; "
                 f"совпало с записанным в сделке в {nb['n_inferred_right']} из них "
                 f"({100 * nb['n_inferred_right'] / nb['n_inferred']:.0f}%).")
    else:
        L.append(f"Число спален по площади не удалось определить ни в одной из {nb['n_blind']} проверенных продаж.")
    doc, blind, forced = nb["document"], nb["blind"], nb["forced_area_only"]
    notes = []
    if doc["mdape_pct"] is not None and blind["mdape_pct"] is not None:
        d = blind["mdape_pct"] - doc["mdape_pct"]
        if d > CLEAR_GAIN_PP:
            notes.append(f"Без числа спален середина ошибается заметно сильнее (MdAPE {blind['mdape_pct']}% против "
                         f"{doc['mdape_pct']}%, разница {d:+.1f} п.п.).")
        else:
            notes.append(f"По MdAPE бот без числа спален от варианта со спальнями на этих данных не отличается "
                         f"({blind['mdape_pct']}% против {doc['mdape_pct']}%, разница {d:+.1f} п.п. — в пределах шума).")
    if doc["insufficient_pct"] is not None and blind["insufficient_pct"] is not None:
        d = blind["insufficient_pct"] - doc["insufficient_pct"]
        if d > 10:
            notes.append(f"«Мало данных» без числа спален случается заметно чаще: {blind['insufficient_pct']}% против "
                         f"{doc['insufficient_pct']}% — по этим юнитам бот чаще ответит «данных недостаточно».")
    if forced["mdape_pct"] is not None and doc["mdape_pct"] is not None and forced["mdape_pct"] - doc["mdape_pct"] > CLEAR_GAIN_PP:
        notes.append(f"Подбор только по площади заметно хуже варианта со спальнями (MdAPE {forced['mdape_pct']}% против "
                     f"{doc['mdape_pct']}%): в смешанном потоке разные планировки одной площади тянут цену в разные стороны.")
    if blind["n_ok"] == 0:
        notes.append("Ни одной оценки с цифрой: точность без числа спален не проверена, ответ бота это так и пишет.")
    L += ["", " ".join(notes), "",
          "В ответе бот цитирует точность того варианта, который реально использовал; если у варианта нет проверенных "
          "оценок, пишет, что точность не проверена. Выборки малы: различия в пределах 1–2 п.п. не значимы.", ""]
    return L


def render_doc(sections: list[tuple], months: int) -> str:
    """sections: [(key, report, rec, why, meta[, no_bedrooms])] -> docs/BACKTEST.md"""
    few = est.FEW_COMPS
    L = ["# Бэктест оценщика", "",
         f"Сгенерировано: {datetime.now(timezone.utc).date().isoformat()}. "
         f"Каждая продажа за последние {months} мес. оценивалась только по сделкам, зарегистрированным строго до неё. "
         "Площадь и спальни берутся из самой сделки; цена скрыта. Каждое здание проверяется отдельно, по его собственным сделкам.", "",
         "## Почему минимум аналогов — 10", "",
         f"Решение владельца. Бэктест по Бурдж-Халифе при прежнем пороге 5 показал: оценки на 5–9 аналогах ошибались "
         f"на ~24% (медиана), на 10 и больше — на ~9%, а основной диапазон на 5–9 аналогах содержал цену сделки "
         f"лишь в ~12% случаев. Поэтому цифра называется только при {MIN_COMPS}+ аналогах (сначала за 12 месяцев, "
         f"затем за 24); иначе — «данных недостаточно». Между {MIN_COMPS} и {few - 1} аналогами уверенность не выше C.", ""]
    for sec in sections:
        L += _building_section(*sec)
    L += ["## Диапазоны", "",
          "Бот показывает два диапазона вокруг середины (медианы цены за фт² по аналогам × площадь):", "",
          "- **основной** — P25–P75 цен аналогов (средняя половина похожих сделок);",
          f"- **возможный** — P{est.WIDE_Q[0]}–P{est.WIDE_Q[1]} цен аналогов.", "",
          "Один только основной диапазон «ошибается» чаще, чем попадает (см. таблицы), поэтому показывать его одного "
          "собственнику нельзя. Один только возможный слишком широк, чтобы быть ориентиром. Вместе они честно говорят: "
          "вот где обычно закрываются похожие сделки, и вот насколько цена может уйти из-за этажа, вида и состояния. "
          f"Нижние ограничения ширины (основной не уже ±{est.MIN_CORE_HALF_WIDTH:.0%}, возможный не уже "
          f"±{est.MIN_WIDE_HALF_WIDTH:.0%} от середины) — защита от ложной точности на нескольких одинаковых сделках, "
          "а не подгонка. Квантили под выборку не подбирались: проверенных сделок слишком мало (погрешность доли "
          "попаданий около ±6 п.п.).", "",
          "## Что означают числа", "",
          "- MdAPE — медианное отклонение середины оценки от фактической цены сделки, в процентах.",
          "- «Проверено» — сколько прошлых продаж прогнано; «С цифрой» — по скольким из них бот назвал бы цену. "
          "Ошибка и попадания считаются только по сделкам «с цифрой».",
          "- «В основном / возможном диапазоне» — доля сделок, чья цена попала в соответствующий диапазон.",
          f"- «Мало данных» — доля случаев, где аналогов меньше {MIN_COMPS} даже за 24 месяца: бот в этих случаях цифру не называет.",
          "- Ширина диапазона — медиана (верх−низ)/середина.",
          "- Продажи доли в юните (PROCEDURE_AREA заметно меньше площади юнита) и сделки с ценой за фт² вне "
          "допустимых границ в аналоги и в проверку не входят.", "",
          "## Ограничения", "",
          "- В открытом API DLD доступны сделки только текущего календарного года, поэтому история короткая "
          "(не 60 месяцев), и в начале года аналогов мало. Метрики по ранним месяцам хуже, чем будут на длинной истории.",
          "- В данных DLD нет этажа, вида и номера юнита: цена за фут в одной планировке отличается почти вдвое. "
          "Диапазон это отражает, а точнее оценить без этих полей нельзя.",
          "- Сделок в здании мало, выборки по спальням малы; различия между методами "
          "в пределах 1–2 п.п. статистически не значимы.",
          "- Это сверка с прошлыми регистрациями, а не гарантия будущей точности. Цены предложения не используются.", ""]
    return "\n".join(L)


def calibration_entry(report: dict, meta: dict, nb: Optional[dict] = None) -> dict:
    """What the bot quotes for ONE building: always the method the bot actually runs (est.DEFAULT_METHOD)."""
    method = est.DEFAULT_METHOD
    r = report[method]
    return {"method": method, "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "n_tested": r["all"]["n_tested"], "n_ok": r["all"]["n_ok"], "mdape_pct": r["all"]["mdape_pct"],
            "in_range_pct": r["all"]["in_range_pct"], "in_wide_pct": r["all"]["in_wide_pct"],
            "core_quantiles": [25, 75], "wide_quantiles": list(est.WIDE_Q),
            "median_range_width_pct": r["all"]["median_range_width_pct"],
            "median_wide_width_pct": r["all"]["median_wide_width_pct"],
            "insufficient_pct": r["all"]["insufficient_pct"],
            "by_bedrooms": r["by_bedrooms"], "by_comp_count": r["by_comp_count"],
            "data_range": [meta.get("min_date"), meta.get("max_date")],
            # the two ways an answer is built when the document has no bedroom count; a variant with no scored
            # estimate has no entry, and the answer then says its accuracy was not checked
            "no_bedrooms": {k: nb[k] for k in ("inferred", "area_only") if nb and nb[k]["n_ok"] > 0}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--building", default=None, help="registry key; default: all buildings")
    ap.add_argument("--months", type=int, default=36)
    ap.add_argument("--write", action="store_true", help="write docs/BACKTEST.md and data/calibration.json (keyed by building)")
    a = ap.parse_args(argv)
    if a.write and a.building:
        ap.error("--write пишет общий BACKTEST.md и calibration.json по всем зданиям: запускайте без --building")
    keys = [a.building] if a.building else list(buildings.BUILDINGS)
    sections, cal, out = [], {}, {}
    for key in keys:
        tx = load_transactions(key)
        report = evaluate(key, tx, a.months) if tx else None
        nb = evaluate_no_bedrooms(key, tx, a.months) if tx else None
        if not report or report[est.DEFAULT_METHOD]["all"]["n_ok"] == 0:
            # too little history for any estimate: no calibration line for this building, honestly
            print(f"{key}: сделок {len(tx)}, оценок с цифрой в бэктесте нет — калибровки не будет")
            if report:
                sections.append((key, report, *recommend(report), load_meta(key), nb))
            continue
        rec, why = recommend(report)
        sections.append((key, report, rec, why, load_meta(key), nb))
        cal[key] = calibration_entry(report, load_meta(key), nb)
        out[key] = {"recommended": rec, "why": why, "report": report, "no_bedrooms": nb}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if not sections and not cal:
        print("нет данных")
        return 1
    if a.write:
        (ROOT / "docs").mkdir(exist_ok=True)
        (ROOT / "docs" / "BACKTEST.md").write_text(render_doc(sections, a.months), encoding="utf-8")
        path = ROOT / "data" / "calibration.json"
        path.write_text(json.dumps(cal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
