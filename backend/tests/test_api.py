from fastapi.testclient import TestClient

from app.advisor import build_advice
from app.main import app
from app.parser import parse_text

client = TestClient(app)


def test_parse_english_quintals():
    parsed = parse_text("2 quintal tomato in Shirur")
    assert parsed["crop"] == "tomato"
    assert parsed["quantity_quintals"] == 2.0
    assert parsed["village"] == "Shirur"
    assert parsed["missing"] == []


def test_parse_kg_converts_to_quintals():
    parsed = parse_text("I have 500 kg potato in Junnar")
    assert parsed["crop"] == "potato"
    assert parsed["quantity_quintals"] == 5.0
    assert parsed["unit"] == "kg"
    assert parsed["village"] == "Junnar"


def test_parse_hindi_and_marathi():
    hindi = parse_text("मुझे 2 क्विंटल टमाटर शिरूर में बेचना है")
    assert hindi["crop"] == "tomato"
    assert hindi["quantity_quintals"] == 2.0
    assert hindi["village"] == "Shirur"

    marathi = parse_text("माझ्याकडे 3 क्विंटल कांदा जुन्नर येथे आहे")
    assert marathi["crop"] == "onion"
    assert marathi["quantity_quintals"] == 3.0
    assert marathi["village"] == "Junnar"


def test_parse_reports_missing_fields():
    parsed = parse_text("tomato")
    assert parsed["crop"] == "tomato"
    assert "quantity" in parsed["missing"]
    assert "village" in parsed["missing"]


def test_advice_ranks_by_take_home_and_exposes_price_trap():
    payload, status = build_advice("tomato", 2, "Shirur", None, "en")
    assert status == 200
    nets = [row["net_per_q"] for row in payload["rankings"]]
    assert nets == sorted(nets, reverse=True)
    assert len(payload["rankings"]) == 3
    assert payload["best"]["rank"] == 1
    # Nagpur has the highest listed tomato price but is not the best take-home.
    assert payload["insight"]["is_listed_price_trap"] is True
    assert payload["insight"]["highest_listed_mandi"].startswith("Nagpur")
    for row in payload["rankings"]:
        assert abs(row["net_total"] - row["net_per_q"] * 2) <= 0.05


def test_advice_localized_speech():
    payload, status = build_advice("onion", 3, "Lasalgaon", None, "mr")
    assert status == 200
    assert "राहतील" in payload["speech_text"]
    assert payload["request"]["language"] == "mr"
    assert payload["best"]["mandi_name"] == "Lasalgaon APMC"

    hindi, status = build_advice("tomato", 2, "शिरूर", None, "hi")
    assert status == 200
    assert "बचेंगे" in hindi["speech_text"]
    assert hindi["request"]["village"]["id"] == "shirur"


def test_advice_rejects_unknown_village_with_suggestions():
    payload, status = build_advice("potato", 1, "Atlantis", None, "en")
    assert status == 422
    assert payload["suggestions"]


def test_api_round_trip():
    assert client.get("/api/health").json()["status"] == "ok"
    meta = client.get("/api/meta")
    assert meta.status_code == 200
    assert "tomato" in meta.json()["crops"]
    assert meta.json()["mandi_count"] == len(meta.json()["mandis"])
    assert meta.json()["coverage"] == "Maharashtra"

    parsed = client.post("/api/parse", json={"text": "2 quintal tomato in Shirur", "language": "en"})
    assert parsed.status_code == 200
    assert parsed.json()["village"] == "Shirur"

    advice = client.post(
        "/api/advise",
        json={
            "crop": "tomato",
            "quantity_quintals": 2,
            "village": "Shirur",
            "transport_rate": 1.5,
            "language": "en",
        },
    )
    assert advice.status_code == 200
    body = advice.json()
    assert body["best"]["rank"] == 1
    assert len(body["rankings"]) == 3
    assert body["speech_text"]


def test_advice_resolves_live_state_and_dynamic_mandi(monkeypatch):
    from app import advisor, places

    mandis = {
        "solapur": {
            "id": "solapur",
            "name": "APMC Solapur",
            "name_hi": "APMC Solapur",
            "name_mr": "APMC Solapur",
            "district": "Solapur",
            "district_hi": "Solapur",
            "district_mr": "Solapur",
            "lat": 17.66,
            "lon": 75.90,
            "commission_rate": 0.01,
            "flat_charge_per_q": 20.0,
        },
        "m-36": {
            "id": "m-36",
            "name": "Muzaffarpur APMC",
            "name_hi": "Muzaffarpur APMC",
            "name_mr": "Muzaffarpur APMC",
            "district": "Muzaffarpur",
            "district_hi": "Muzaffarpur",
            "district_mr": "Muzaffarpur",
            "lat": 26.149694,
            "lon": 85.39634,
            "commission_rate": 0.012,
            "flat_charge_per_q": 20.0,
        },
    }
    snapshot = {
        "prices": {"potato": {"solapur": 1300.0, "m-36": 1600.0}},
        "ranges": {
            "potato": {
                "solapur": {"min": 700.0, "max": 1800.0, "price_date": "2026-12-15"},
                "m-36": {"min": 1300.0, "max": 1850.0, "price_date": "2026-12-15"},
            }
        },
        "price_date": "2026-12-15",
        "data_source": "Agmarknet test",
        "mandis": mandis,
        "scope": "india",
        "live": True,
    }
    monkeypatch.setattr(advisor.prices, "get_snapshot", lambda: snapshot)

    payload, status = advisor.build_advice("potato", 2, "Bihar", None, "en")
    assert status == 200
    assert payload["request"]["village"]["id"] == "state-bihar"
    assert payload["best"]["mandi_id"] == "m-36"
    assert payload["best"]["mandi_name"] == "Muzaffarpur APMC"
    assert payload["assumptions"]["search_radius_km"] == 350.0
    assert len(payload["rankings"]) + len(payload["others"]) == 2

    local_payload, local_status = advisor.build_advice("potato", 2, "Muzaffarpur", None, "en")
    assert local_status == 200
    assert local_payload["request"]["village"]["id"] == "district-bihar-muzaffarpur"
