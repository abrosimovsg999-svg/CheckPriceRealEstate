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
    assert r.kind == "answer" and "Середина:" in r.text and "Возможный диапазон:" in r.text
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


def test_no_listings_process_unless_a_number_exists(monkeypatch):
    calls = []
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    monkeypatch.setattr(pipeline.listings_mod, "fetch_listings", lambda k, b: calls.append(k))
    monkeypatch.setattr(pipeline, "_estimate", lambda c, t, d, m: Estimate(status="insufficient_data", unit=c, as_of=d, reasons=["мало"]))
    assert pipeline.process_card(card(), 1).kind == "answer" and calls == []
    monkeypatch.setattr(pipeline, "_estimate", lambda c, t, d, m: Estimate(status="rejected", unit=c, as_of=d, reasons=["нет"]))
    pipeline.process_card(card(building_key=None), 1)
    assert calls == []
    monkeypatch.setattr(pipeline, "_estimate", lambda c, t, d, m: ok(unit=c))
    pipeline.process_card(card(), 1)
    assert calls == ["burj_khalifa"]


def test_listings_crash_does_not_break_answer(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    monkeypatch.setattr(pipeline.listings_mod, "fetch_listings", lambda k, b: (_ for _ in ()).throw(RuntimeError("x")))
    r = pipeline.process_card(card(), 1)
    assert r.kind == "answer" and "Сейчас в продаже" not in r.text


def test_estimate_failure_never_sends_a_number(monkeypatch):
    import re
    for bad in (lambda *a: ok(mid_aed=None), lambda *a: ok(wide_low_aed=None), lambda *a: ok(high_aed=1),
                lambda *a: ok(period_from=None), lambda *a: None):
        monkeypatch.setattr(pipeline, "_estimate", bad)
        r = pipeline.process_card(card(), 7)
        assert r.kind == "error" and not re.search(r"\d", r.text)


def test_journal_stores_no_text_of_an_unrecognised_building(tmp_path):
    # the LLM (or an injection in the document) put the owner's name into building_name
    from appraiser.extract import card_from_llm_text
    c = card_from_llm_text('{"doc_type": "title_deed", "building_name": "Boulevard Point, owner Mr John Smith",'
                           ' "unit_number": "2305", "area_sqm": 101.82, "bedrooms": 1}')
    assert c.building_key is None
    pipeline.process_card(c, 7)
    stored = (tmp_path / "log/estimates.jsonl").read_text()
    assert "Smith" not in stored and "Boulevard" not in stored and '"unit_number": "2305"' in stored


def test_journal_stores_no_document_text(tmp_path):
    c = card(building_raw="Burj Khalifa, owner Mr John Smith passport P1234567",
             evidence={"unit_number": "Owner: John Smith, Unit 4506", "area_sqm": "101.82"})
    assert pipeline.process_card(c, 7).kind == "answer"
    stored = (tmp_path / "log/estimates.jsonl").read_text() + (tmp_path / "units/burj_khalifa/4506.json").read_text()
    assert "Smith" not in stored and "P1234567" not in stored and "evidence" not in stored
    assert '"unit_number": "4506"' in stored and "101.82" in stored
