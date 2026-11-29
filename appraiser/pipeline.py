"""document/card -> estimate -> answer. Every stage failure yields a Russian message, never a number."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import date
from typing import Optional

from . import config, journal, listings as listings_mod, render
from .extract import ExtractError, extract_unit_card
from .models import Estimate, UnitCard

log = logging.getLogger(__name__)

ASK_BEDROOMS = "Сколько спален? В документе это не указано."


@dataclass
class PipelineResult:
    kind: str                      # "answer" | "ask_bedrooms" | "error"
    text: str
    card: Optional[UnitCard] = None
    estimate: Optional[Estimate] = None


def _load_data(building_key: str):
    from .dld.store import load_meta, load_transactions
    return load_transactions(building_key), load_meta(building_key)


def _estimate(card: UnitCard, transactions, as_of: date, meta) -> Estimate:
    from .estimate import estimate_unit
    return estimate_unit(card, transactions, as_of, meta)


def _calibration() -> Optional[dict]:
    try:
        return json.loads(config.CALIBRATION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def process_document(file_path, chat_id) -> PipelineResult:
    try:
        card = extract_unit_card(file_path)
    except ExtractError as e:
        return PipelineResult("error", str(e))
    except Exception:  # noqa: BLE001
        log.exception("extract crashed")
        return PipelineResult("error", "Не удалось прочитать документ. Попробуйте ещё раз.")
    return process_card(card, chat_id)


def process_card(card: UnitCard, chat_id) -> PipelineResult:
    if card.bedrooms is None:
        return PipelineResult("ask_bedrooms", ASK_BEDROOMS, card)
    try:
        transactions, meta = ([], None)
        if card.building_key:
            transactions, meta = _load_data(card.building_key)
        est = _estimate(card, transactions, date.today(), meta)
        if not isinstance(est, Estimate) or est.status not in ("ok", "insufficient_data", "rejected"):
            raise TypeError(f"estimator returned {type(est).__name__}")
    except Exception:  # noqa: BLE001
        log.exception("estimate stage failed")
        return PipelineResult("error", render.FALLBACK, card)
    # Listings are fetched only once a number exists (the estimate itself takes milliseconds), and in
    # the calling worker thread: no extra `claude` process is ever started for an answer without a price,
    # and the number of concurrent `claude` processes stays bounded by the bot's worker pool.
    listings = None
    if est.status == "ok" and card.building_key and config.LISTINGS_ENABLED:
        try:
            listings = listings_mod.fetch_listings(card.building_key, card.bedrooms)
        except Exception:  # noqa: BLE001 - best effort
            log.exception("listings failed")
    try:
        text = render.render_answer(est, listings, _calibration())
        problems = render.validate_answer(text, est)
    except Exception:  # noqa: BLE001
        log.exception("render failed")
        return PipelineResult("error", render.FALLBACK, card, est)
    if problems:
        log.error("answer gate failed: %s", problems)
        return PipelineResult("error", render.FALLBACK, card, est)
    try:
        journal.record_estimate(card, est, chat_id)
    except Exception:  # noqa: BLE001
        log.exception("journal write failed")
    return PipelineResult("answer", text, card, est)
