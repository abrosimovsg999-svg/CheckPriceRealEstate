import json

import pytest

from appraiser import config, extract, journal, llm, pipeline
from tests.test_render import card, ok
from appraiser.models import Estimate


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "UNITS_DIR", tmp_path / "units")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "log")
    monkeypatch.setattr(config, "CALIBRATION_PATH", tmp_path / "none.json")
    monkeypatch.setattr(config, "LISTINGS_ENABLED", False)
    monkeypatch.setattr(pipeline, "_load_data", lambda k: ([], {"fetched_at": "x"}))
    monkeypatch.setattr(pipeline, "_estimate", lambda c, t, d, m: ok(unit=c))


def test_answer_and_journal(tmp_path):
    r = pipeline.process_card(card(), 7)
    assert r.kind == "answer" and "Оценка: низ" in r.text
    assert (tmp_path / "log/estimates.jsonl").exists()


def test_missing_bedrooms_asks_then_continues():
    r = pipeline.process_card(card(bedrooms=None), 7)
    assert r.kind == "ask_bedrooms" and "Сколько спален" in r.text
    r.card.bedrooms = 2
    assert pipeline.process_card(r.card, 7).kind == "answer"


def test_estimator_crash_gives_fallback_no_numbers(monkeypatch):
    def boom(*a):
        raise RuntimeError("x")
    monkeypatch.setattr(pipeline, "_estimate", boom)
    r = pipeline.process_card(card(), 7)
    assert r.kind == "error" and "Не удалось сформировать" in r.text


def test_answer_gate_blocks_inconsistent_estimate(monkeypatch):
    monkeypatch.setattr(pipeline, "_estimate", lambda *a: ok(low_aed=5, mid_aed=3_000_000, high_aed=1))
    r = pipeline.process_card(card(), 7)
    assert r.kind == "error" and "3 000 000" not in r.text


def test_non_ok_has_no_numbers(monkeypatch):
    monkeypatch.setattr(pipeline, "_estimate", lambda c, t, d, m: Estimate(
        status="insufficient_data", unit=c, as_of=d, reasons=["мало"]))
    r = pipeline.process_card(card(), 7)
    assert r.kind == "answer" and "Данных недостаточно" in r.text


def test_llm_timeout_in_document(tmp_path, monkeypatch):
    f = tmp_path / "d.pdf"
    f.write_bytes(b"x")

    def runner(*a):
        raise llm.LLMTimeout("t")
    monkeypatch.setattr(pipeline, "extract_unit_card", lambda p: extract.extract_unit_card(p, runner=runner))
    r = pipeline.process_document(f, 1)
    assert r.kind == "error" and "слишком много" in r.text and not f.exists()


def test_listings_included_when_ready(monkeypatch):
    from appraiser.listings import ListingsSummary
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    monkeypatch.setattr(pipeline.listings_mod, "fetch_listings",
                        lambda k, b: ListingsSummary(2, 3_300_000, 3_400_000, 3_500_000))
    assert "Сейчас в продаже" in pipeline.process_card(card(), 1).text
    monkeypatch.setattr(pipeline.listings_mod, "fetch_listings", lambda k, b: None)
    assert "Сейчас в продаже" not in pipeline.process_card(card(), 1).text
