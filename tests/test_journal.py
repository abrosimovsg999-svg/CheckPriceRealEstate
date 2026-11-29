import json
from datetime import date

import pytest

from appraiser import config, journal
from tests.test_render import card, ok


@pytest.fixture(autouse=True)
def dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "UNITS_DIR", tmp_path / "units")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "log")
    return tmp_path


def test_round_trip_and_history(dirs):
    journal.record_estimate(card(), ok(), 42)
    journal.record_estimate(card(), ok(mid_aed=3_200_000), 42)
    rec = json.loads((dirs / "units/burj_khalifa/4506.json").read_text())
    assert len(rec["estimates"]) == 2 and rec["card"]["floor"] == 45
    lines = (dirs / "log/estimates.jsonl").read_text().splitlines()
    assert len(lines) == 2
    row = json.loads(lines[0])
    assert row["chat_id"] == 42 and row["status"] == "ok" and row["comps"][0] == "T0"
    assert row["data_fetched_at"].startswith("2026-11-20") and row["period_from"] == "2025-11-29"
    assert "source_file" not in row["card"]


def test_unit_without_number_uses_hash(dirs):
    journal.record_estimate(card(unit_number=None), ok(), 1)
    files = list((dirs / "units/burj_khalifa").glob("nounit_*.json"))
    assert len(files) == 1


def test_record_sale_error_maths(dirs):
    journal.record_estimate(card(), ok(low_aed=3_000_000, mid_aed=3_300_000, high_aed=3_500_000), 1)
    s = journal.record_sale("4506", 3_000_000, date(2026, 11, 1))
    assert s["error_pct"] == 10.0 and s["in_range"] is True
    s2 = journal.record_sale("4506", 3_600_000)
    assert s2["error_pct"] == pytest.approx(-8.33) and s2["in_range"] is False
    rep = journal.accuracy_report()
    assert rep["evaluated"] == 2 and rep["in_range_pct"] == 50.0
    assert rep["mean_abs_error_pct"] == pytest.approx(9.17, abs=0.01)
    assert "50.0%" in journal.format_accuracy(rep)


def test_sale_unknown_unit_and_empty_report(dirs):
    with pytest.raises(journal.JournalError):
        journal.record_sale("9999", 1_000_000)
    assert journal.accuracy_report()["evaluated"] == 0
    assert "Пока нет" in journal.format_accuracy(journal.accuracy_report())
