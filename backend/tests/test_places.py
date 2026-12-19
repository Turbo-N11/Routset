from app import places


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_directory_loaded_and_aliases_resolve():
    assert len(places.DIRECTORY) > 2500
    assert len(places.STATE_INDEX) >= 28
    assert places.resolve_place("Muzaffarpur", allow_online=False)["state"] == "Bihar"
    bihar = places.resolve_place("Bihar", allow_online=False)
    assert bihar["id"] == "state-bihar"
    assert bihar["name"] == "Bihar"
    assert places.resolve_place("Keralam", allow_online=False)["name"] == "Kerala"
    assert places.resolve_place("NCT of Delhi", allow_online=False)["id"] == "state-delhi"
    assert "Jammu" in places.resolve_place("Jammu & Kashmir", allow_online=False)["name"]
    andaman = places.resolve_place("Andaman and Nicobar", allow_online=False)
    assert andaman["source"] == "directory"


def test_lookup_market_precision_levels():
    market = places.lookup_market("Bihar", "Muzaffarpur", "Muzaffarpur APMC")
    assert market["precision"] == "market"
    assert market["code"] == "36"
    assert market["lat"] is not None and market["lon"] is not None

    district = places.lookup_market("Punjab", "Ludhiana", "")
    assert district["precision"] == "district"
    assert district["code"] == ""

    state = places.lookup_market("Bihar", "", "")
    assert state["precision"] == "state"

    andaman = places.lookup_market(
        "Andaman and Nicobar", "North and Middle Andaman", "Mayabander Vegetable Market"
    )
    assert andaman["precision"] != "none"

    missing = places.lookup_market("Atlantis", "", "")
    assert missing["precision"] == "none"
    assert missing["lat"] is None


def test_online_geocode_parses_nominatim_result(monkeypatch):
    payload = [
        {
            "lat": "13.0827",
            "lon": "80.2707",
            "name": "Sample Village",
            "addresstype": "village",
            "address": {
                "village": "Sample Village",
                "state_district": "Chennai",
                "state": "Tamil Nadu",
            },
        }
    ]

    def fake_get(url, params, headers, timeout):
        assert "india" in params["q"].lower()
        assert headers["User-Agent"].startswith("Routset/")
        return FakeResponse(payload)

    monkeypatch.setattr(places.httpx, "get", fake_get)
    monkeypatch.setattr(places, "_geocode_cache", {})
    monkeypatch.setattr(places, "_last_geocode_at", 0.0)
    monkeypatch.setattr(places, "_save_geocode_cache", lambda cache: None)

    place = places.resolve_place("Sample Unlisted Village", allow_online=True)
    assert place is not None
    assert place["source"] == "nominatim"
    assert place["name"] == "Sample Village"
    assert place["district"] == "Chennai"
    assert place["state"] == "Tamil Nadu"
    assert place["lat"] == 13.0827
