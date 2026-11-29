"""Print recent transactions in human form for manual checking against DXB Interact.

    python -m appraiser.dld.sample --n 3 [--building burj_khalifa]
"""
from __future__ import annotations

import argparse

from appraiser.dld.store import load_meta, load_transactions
from appraiser.models import SQFT_PER_SQM


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--building", default="burj_khalifa")
    a = ap.parse_args(argv)
    tx = load_transactions(a.building)
    if not tx:
        print("нет данных")
        return 1
    print(f"Файл обновлён: {load_meta(a.building).get('fetched_at', '?')}, сделок: {len(tx)}")
    for t in sorted(tx, key=lambda t: t.date, reverse=True)[: a.n]:
        beds = "студия" if t.bedrooms == 0 else (f"{t.bedrooms} спальн." if t.bedrooms is not None else "?")
        print(f"{t.date}  {beds:9}  {t.area_sqm:8.2f} м² / {t.area_sqm * SQFT_PER_SQM:8.1f} фут²  "
              f"{t.price_aed:>13,.0f} AED  {t.ppsf:7,.0f} AED/фут²  №{t.transaction_number}  [{t.procedure_en}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
