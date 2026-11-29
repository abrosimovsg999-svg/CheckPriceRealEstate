"""CLI: prints exactly what the bot would send.

  python -m appraiser.cli --area-sqm 101.82 --bedrooms 1 [--building "Burj Khalifa"] [--unit 4506] [--floor 45]
  python -m appraiser.cli --file doc.pdf|photo|docx|pack.zip [--bedrooms 1]   (the file is deleted after reading)
  python -m appraiser.cli sold --unit 4506 --price 3100000 [--date 2026-11-01]
  python -m appraiser.cli accuracy
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date
from pathlib import Path

from . import journal, pipeline
from .extract import ExtractError, card_from_manual


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.WARNING)
    if argv and argv[0] == "accuracy":
        print(journal.format_accuracy(journal.accuracy_report()))
        return 0
    if argv and argv[0] == "sold":
        ap = argparse.ArgumentParser(prog="appraiser.cli sold")
        ap.add_argument("--unit", required=True)
        ap.add_argument("--price", type=float, required=True)
        ap.add_argument("--date", type=date.fromisoformat, default=None)
        a = ap.parse_args(argv[1:])
        try:
            s = journal.record_sale(a.unit, a.price, a.date)
        except journal.JournalError as e:
            print(e)
            return 1
        print("Записано." + (f" Отклонение середины от факта: {s['error_pct']}%, "
                             f"{'в диапазоне' if s['in_range'] else 'вне диапазона'}." if "error_pct" in s else ""))
        return 0
    ap = argparse.ArgumentParser(prog="appraiser.cli")
    ap.add_argument("--file")
    ap.add_argument("--area-sqm", type=float)
    ap.add_argument("--bedrooms", type=int)
    ap.add_argument("--building", default="Burj Khalifa")
    ap.add_argument("--unit")
    ap.add_argument("--floor", type=int)
    a = ap.parse_args(argv)
    if a.file:
        try:
            card = pipeline.read_document(a.file, [Path(a.file).name])
        except ExtractError as e:
            print(e)
            return 1
        if a.bedrooms is not None:
            card.bedrooms = a.bedrooms
    elif a.area_sqm:
        card = card_from_manual(a.building, a.area_sqm, a.bedrooms, a.unit, a.floor)
    else:
        ap.error("нужен --file или --area-sqm")
    res = pipeline.process_card(card, chat_id="cli")
    print(res.text)
    return 0 if res.kind == "answer" else 2


if __name__ == "__main__":
    sys.exit(main())
