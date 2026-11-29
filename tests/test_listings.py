import json

from appraiser import config, listings


def runner_for(items):
    return lambda cmd, prompt, timeout: (0, json.dumps({"result": json.dumps({"listings": items})}), "")


L = lambda p, u: {"price_aed": p, "area_sqft": 1100, "url": u, "source": "bayut"}


def test_summary(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    s = listings.fetch_listings("burj_khalifa", 1, runner=runner_for(
        [L(3_000_000, "https://a/1"), L(3_400_000, "https://a/2"), L(3_200_000, "https://a/3")]))
    assert (s.count, s.min_aed, s.median_aed, s.max_aed) == (3, 3_000_000, 3_200_000, 3_400_000)


def test_bad_items_filtered(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    items = [L(3_000_000, "http://insecure"), L(10, "https://a/1"), {"price_aed": "x"}, "junk",
             {**L(3_000_000, "https://a/2"), "source": "evil"}]
    assert listings.fetch_listings("burj_khalifa", 1, runner=runner_for(items)) is None


def test_failures_return_none(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", True)
    assert listings.fetch_listings("burj_khalifa", 1, runner=lambda *a: (1, "", "x")) is None
    assert listings.fetch_listings("burj_khalifa", 1, runner=lambda *a: (0, "not json", "")) is None

    def boom(*a):
        raise TimeoutError
    assert listings.fetch_listings("burj_khalifa", 1, runner=boom) is None


def test_disabled(monkeypatch):
    monkeypatch.setattr(config, "LISTINGS_ENABLED", False)
    assert listings.fetch_listings("burj_khalifa", 1, runner=runner_for([L(3_000_000, "https://a")])) is None
