from appraiser.dld.store import load_transactions, load_meta


def test_missing_building_is_empty(tmp_path):
    assert load_transactions("burj_khalifa", tmp_path) == []
    assert load_meta("burj_khalifa", tmp_path) == {}
