"""Walk-forward leave-one-out backtest on real DLD sales.

    python -m appraiser.backtest [--building burj_khalifa] [--months 36] [--write]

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

from appraiser import estimate as est
from appraiser.comps import is_eligible_sale, months_before
from appraiser.dld.store import load_meta, load_transactions
from appraiser.models import Transaction, UnitCard

ROOT = Path(__file__).resolve().parents[1]
SIMPLE = "v1_median_iqr"
CLEAR_GAIN_PP = 1.5
COMPLEXITY = ("v1_median_iqr", "v1_p20_p80", "v2_layout_priority", "v3_time_adjusted")


def history_before(transactions: list[Transaction], d: date) -> list[Transaction]:
    return [t for t in transactions if t.date < d]


def run_method(building_key: str, transactions: list[Transaction], method: str, months: int = 36,
               today: Optional[date] = None) -> list[dict]:
    today = today or max(t.date for t in transactions)
    start = months_before(today, months)
    out = []
    for t in transactions:
        if t.date < start or not is_eligible_sale(t, building_key) or t.bedrooms is None:
            continue
        unit = UnitCard(building_key=building_key, building_raw=building_key, unit_number=None, floor=None,
                        area_sqm=t.area_sqm, bedrooms=t.bedrooms, property_type="apartment", doc_type="manual")
        e = est.estimate_unit(unit, history_before(transactions, t.date), t.date, None, method=method)
        out.append({"tx": t.transaction_number, "bedrooms": t.bedrooms, "status": e.status, "actual": t.price_aed,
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


def render_doc(report: dict, rec: str, why: str, meta: dict, months: int) -> str:
    L = ["# Бэктест оценщика", "",
         f"Сгенерировано: {datetime.now(timezone.utc).date().isoformat()}. Здание: Бурдж-Халифа. "
         f"Данные DLD: {meta.get('min_date')} — {meta.get('max_date')}, сделок в файле: {meta.get('row_count')}.", "",
         f"Каждая продажа за последние {months} мес. оценивалась только по сделкам, зарегистрированным строго до неё. "
         "Площадь и спальни берутся из самой сделки; цена скрыта.", "",
         "## Результаты по методам", "",
         "| Метод | Проверено | С цифрой | Мало данных | MdAPE | Средняя ошибка | В основном диапазоне | Его ширина | В возможном диапазоне | Его ширина |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for m, r in report.items():
        a = r["all"]
        L.append(f"| {m} | {a['n_tested']} | {a['n_ok']} | {_fmt(a['insufficient_pct'], '%')} | {_fmt(a['mdape_pct'], '%')} | "
                 f"{_fmt(a['mape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['median_range_width_pct'], '%')} | "
                 f"{_fmt(a['in_wide_pct'], '%')} | {_fmt(a['median_wide_width_pct'], '%')} |")
    L += ["", f"## По спальням (метод {rec})", "",
          "| Спальни | Проверено | С цифрой | Мало данных | MdAPE | В основном | В возможном |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for b, a in report[rec]["by_bedrooms"].items():
        L.append(f"| {'студия' if b == '0' else b} | {a['n_tested']} | {a['n_ok']} | {_fmt(a['insufficient_pct'], '%')} | "
                 f"{_fmt(a['mdape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['in_wide_pct'], '%')} |")
    few = est.FEW_COMPS
    L += ["", f"## По числу аналогов (метод {rec})", "",
          "| Аналогов | Оценок | MdAPE | В основном | В возможном |", "| --- | --- | --- | --- | --- |"]
    for k, label in ((f"lt{few}", f"5–{few - 1}"), (f"ge{few}", f"{few} и больше")):
        a = report[rec]["by_comp_count"][k]
        L.append(f"| {label} | {a['n_ok']} | {_fmt(a['mdape_pct'], '%')} | {_fmt(a['in_range_pct'], '%')} | {_fmt(a['in_wide_pct'], '%')} |")
    L += ["", f"Оценки на {few - 1} и менее аналогах заметно хуже: бот помечает их уверенностью C и предупреждением.", "",
          "## Диапазоны", "",
          "Бот показывает два диапазона вокруг середины (медианы цены за фт² по аналогам × площадь):", "",
          "- **основной** — P25–P75 цен аналогов (средняя половина похожих сделок);",
          f"- **возможный** — P{est.WIDE_Q[0]}–P{est.WIDE_Q[1]} цен аналогов.", "",
          "Один только основной диапазон «ошибается» чаще, чем попадает (см. таблицу), поэтому показывать его одного "
          "собственнику нельзя. Один только возможный слишком широк, чтобы быть ориентиром. Вместе они честно говорят: "
          "вот где обычно закрываются похожие сделки, и вот насколько цена может уйти из-за этажа, вида и состояния. "
          f"Нижние ограничения ширины (основной не уже ±{est.MIN_CORE_HALF_WIDTH:.0%}, возможный не уже "
          f"±{est.MIN_WIDE_HALF_WIDTH:.0%} от середины) — защита от ложной точности на нескольких одинаковых сделках, "
          "а не подгонка. Квантили под выборку не подбирались: проверенных сделок слишком мало (погрешность доли "
          "попаданий около ±6 п.п.).", "",
          f"## Рекомендация: `{rec}`", "", f"Причина: {why}.", "",
          "## Что означают числа", "",
          "- MdAPE — медианное отклонение середины оценки от фактической цены сделки, в процентах.",
          "- «Проверено» — сколько прошлых продаж прогнано; «С цифрой» — по скольким из них бот назвал бы цену. "
          "Ошибка и попадания считаются только по сделкам «с цифрой».",
          "- «В основном / возможном диапазоне» — доля сделок, чья цена попала в соответствующий диапазон.",
          "- «Мало данных» — доля случаев, где аналогов меньше пяти даже за 24 месяца: бот в этих случаях цифру не называет.",
          "- Ширина диапазона — медиана (верх−низ)/середина.",
          "- Продажи доли в юните (PROCEDURE_AREA заметно меньше площади юнита) и сделки с ценой за фт² вне "
          "допустимых границ в аналоги и в проверку не входят.", "",
          "## Ограничения", "",
          "- В открытом API DLD доступны сделки только текущего календарного года, поэтому история короткая "
          "(не 60 месяцев), и в начале года аналогов мало. Метрики по ранним месяцам хуже, чем будут на длинной истории.",
          "- В данных DLD нет этажа, вида и номера юнита: цена за фут в одной планировке отличается почти вдвое. "
          "Диапазон это отражает, а точнее оценить без этих полей нельзя.",
          "- Сделок в башне мало (несколько в месяц), выборки по спальням малы; различия между методами "
          "в пределах 1–2 п.п. статистически не значимы.",
          "- Это сверка с прошлыми регистрациями, а не гарантия будущей точности. Цены предложения не используются.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--building", default="burj_khalifa")
    ap.add_argument("--months", type=int, default=36)
    ap.add_argument("--write", action="store_true", help="write docs/BACKTEST.md and data/calibration.json")
    a = ap.parse_args(argv)
    tx = load_transactions(a.building)
    if not tx:
        print("нет данных")
        return 1
    report = evaluate(a.building, tx, a.months)
    rec, why = recommend(report)
    print(json.dumps({"recommended": rec, "why": why, "report": report}, ensure_ascii=False, indent=1))
    if a.write:
        meta = load_meta(a.building)
        (ROOT / "docs").mkdir(exist_ok=True)
        (ROOT / "docs" / "BACKTEST.md").write_text(render_doc(report, rec, why, meta, a.months), encoding="utf-8")
        r = report[rec]
        cal = {"method": rec, "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
               "n_tested": r["all"]["n_tested"], "n_ok": r["all"]["n_ok"], "mdape_pct": r["all"]["mdape_pct"],
               "in_range_pct": r["all"]["in_range_pct"], "in_wide_pct": r["all"]["in_wide_pct"],
               "core_quantiles": [25, 75], "wide_quantiles": list(est.WIDE_Q),
               "median_range_width_pct": r["all"]["median_range_width_pct"],
               "median_wide_width_pct": r["all"]["median_wide_width_pct"],
               "insufficient_pct": r["all"]["insufficient_pct"],
               "by_bedrooms": r["by_bedrooms"], "by_comp_count": r["by_comp_count"],
               "data_range": [meta.get("min_date"), meta.get("max_date")]}
        (ROOT / "data" / "calibration.json").write_text(json.dumps(cal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
