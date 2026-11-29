"""document/card -> estimate -> answer. Every stage failure yields a Russian message, never a number."""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import date
from typing import Optional

from pathlib import Path

from . import config, intake, journal, listings as listings_mod, render
from .extract import ExtractError, NotADocument, extract_from_candidates, extract_unit_card
import dataclasses

from .models import Estimate, UnitCard

log = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    kind: str                      # "answer" | "error"
    text: str
    card: Optional[UnitCard] = None
    estimate: Optional[Estimate] = None


def _load_data(building_key: str):
    from .dld.store import load_meta, load_transactions
    return load_transactions(building_key), load_meta(building_key)


def _estimate(card: UnitCard, transactions, as_of: date, meta) -> Estimate:
    from .estimate import estimate_unit
    return estimate_unit(card, transactions, as_of, meta)


def _calibration(building_key: Optional[str] = None) -> Optional[dict]:
    """Backtest figures of ONE building (data/calibration.json is keyed by building); None if it has none."""
    try:
        data = json.loads(config.CALIBRATION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    entry = data.get(building_key) if isinstance(data, dict) and building_key else None
    return entry if isinstance(entry, dict) else None


def _bedrooms_from_listings(card: UnitCard, est: Estimate, transactions, meta):
    """Step 2 of the layout inference. Reached only when the DLD sales could not decide the bedroom count
    (basis "area_only") and the area-only estimate has a number; the broker is never asked. Any failure,
    disagreement or a re-estimate without a number keeps the area-only estimate."""
    try:
        found = listings_mod.infer_bedrooms(card.building_key, card.area_sqm)
        if not found:
            return est, None
        est2 = _estimate(dataclasses.replace(card, bedrooms=found["bedrooms"]), transactions, date.today(), meta)
        if not isinstance(est2, Estimate) or est2.status != "ok":
            return est, None
        est2.bedrooms_basis, est2.bedrooms_source = "listings", found["source"]
        est2.notes.insert(0, f"число спален определено по объявлениям {found['source']} для квартир такой же площади "
                             "в этом здании; цены объявлений в расчёт не входят")
        return est2, found
    except Exception:  # noqa: BLE001 - best effort
        log.exception("bedrooms from listings failed")
        return est, None


def read_document(file_path, names=None, inbox=None) -> UnitCard:
    """Whatever the broker sent (one file, an album, an archive) -> UnitCard.

    `file_path` is a path or a list of paths; `names` are the original file names (same order).
    Raises ExtractError with a Russian message. The uploads and every unpacked / converted file are
    deleted before returning, success or failure.
    """
    paths = [Path(p) for p in (file_path if isinstance(file_path, (list, tuple)) else [file_path])]
    names = list(names) if names else [None] * len(paths)
    try:
        with intake.job_dir(inbox or config.INBOX_DIR) as work:
            try:
                res = intake.prepare_many(list(zip(paths, names)), work)
            except intake.IntakeError as e:
                raise ExtractError(str(e))
            if not res.candidates:
                raise ExtractError(intake.no_candidates_message(res))
            multi = len(res.candidates) + len(res.skipped) > 1
            try:
                if len(res.candidates) == 1:
                    card = extract_unit_card(res.candidates[0].path)
                    if multi or res.from_archive:
                        card.source_file = res.candidates[0].name
                        summary = intake.summarize_other({}, len(res.skipped))
                        if summary:
                            card.evidence["other_files"] = summary
                else:
                    card = extract_from_candidates(res.candidates, work, skipped=len(res.skipped))
            except NotADocument as e:
                raise ExtractError(f"{e}\n{intake.describe(res)}" if multi else str(e))
            for n in res.notes:
                if n not in card.extraction_warnings:
                    card.extraction_warnings.append(n)
            if any(sk.reason in (intake.MSG_VIDEO_SKIPPED, intake.MSG_VIDEO) for sk in res.skipped):
                card.extraction_warnings.append("Видео и аудио из присланного не открывались.")
            if card.source_file:
                card.evidence["package"] = "archive" if res.from_archive else "files"
            return card
    finally:
        for p in paths:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                log.exception("could not delete upload")


def process_document(file_path, chat_id, names=None) -> PipelineResult:
    try:
        card = read_document(file_path, names)
    except ExtractError as e:
        return PipelineResult("error", str(e))
    except Exception:  # noqa: BLE001
        log.exception("extract crashed")
        return PipelineResult("error", "Не удалось прочитать документ. Попробуйте ещё раз.")
    return process_card(card, chat_id)


def process_card(card: UnitCard, chat_id) -> PipelineResult:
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
    bed_listings = None
    if est.status == "ok" and est.bedrooms_basis == "area_only" and config.LISTINGS_ENABLED:
        est, bed_listings = _bedrooms_from_listings(card, est, transactions, meta)
    if est.bedrooms_basis in ("inferred", "listings") and card.bedrooms is None:
        card.bedrooms = est.unit.bedrooms
    # Listings are fetched only once a number exists (the estimate itself takes milliseconds), and in
    # the calling worker thread: no extra `claude` process is ever started for an answer without a price,
    # and the number of concurrent `claude` processes stays bounded by the bot's worker pool.
    listings = None
    if est.status == "ok" and card.building_key and config.LISTINGS_ENABLED:
        try:
            if bed_listings is not None:     # already fetched to choose the bedroom count: reuse, no second search
                listings = listings_mod.summarize([i for i in bed_listings["items"]
                                                   if i["bedrooms"] == est.unit.bedrooms and i["price_aed"]])
            else:
                listings = listings_mod.fetch_listings(card.building_key, est.unit.bedrooms)
        except Exception:  # noqa: BLE001 - best effort
            log.exception("listings failed")
    try:
        text = render.render_answer(est, listings, _calibration(card.building_key))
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
