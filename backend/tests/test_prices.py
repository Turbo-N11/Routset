import pytest

from app.prices import _build_india_snapshot, _build_snapshot


def record(market, commodity, modal, low, high, date="15/12/2026", district="Pune", state="Maharashtra"):
    return {
        "state": state,
        "district": district,
        "market": market,
        "commodity": commodity,
        "variety": "Local",
        "grade": "Local",
        "arrival_date": date,
        "min_price": low,
        "max_price": high,
        "modal_price": modal,
    }


def test_build_snapshot_maps_markets_and_uses_median_modal_price():
    records = {
        "tomato": [
            record("APMC Nagpur ", "Tomato", 1525, 1000, 1700, district="Nagpur"),
            record("APMC Nagpur", "Tomato", 875, 500, 1000, district="Nagpur"),
            record("Pune(Khadiki)", "Tomato", 1000, 700, 1300),
            record("APMC Pune", "Tomato", 1200, 600, 1800),
        ],
        "onion": [
            record("Mumbai-Onion & Potato Market", "Onion", 3000, 2000, 4000, district="Mumbai"),
            record("APMC Mumbai", "Onion", 850, 500, 1200, district="Mumbai"),
            record("APMC Solapur", "Onion", 1700, 100, 3700, district="Solapur"),
            record("APMC Solapur", "Onion", 700, 500, 1000, district="Solapur"),
        ],
        "potato": [
            record("APMC Pune", "Potato", 1450, 700, 2200),
            record("Chandrapur(Ganjwad)", "Potato", 1450, 1200, 2200, district="Chandrapur"),
        ],
    }

    snapshot = _build_snapshot(records, "2026-12-15T10:00:00+00:00")

    assert snapshot["live"] is True
    assert snapshot["price_date"] == "2026-12-15"
    assert snapshot["prices"]["tomato"]["nagpur"] == 1200
    assert snapshot["ranges"]["tomato"]["nagpur"]["min"] == 500
    assert snapshot["ranges"]["tomato"]["nagpur"]["max"] == 1700
    assert snapshot["prices"]["tomato"]["pune"] == 1200
    assert snapshot["prices"]["onion"]["vashi"] == 3000
    assert snapshot["prices"]["onion"]["solapur"] == 1200
    assert snapshot["prices"]["potato"]["chandrapur"] == 1450
    assert "nashik" not in snapshot["prices"]["tomato"]


def test_build_snapshot_ignores_unmapped_markets_and_older_dates():
    records = {
        "tomato": [
            record("APMC Pune", "Tomato", 1200, 600, 1800),
            record("Some Unmapped Yard", "Tomato", 9999, 1, 9999),
            record("APMC Pune", "Tomato", 900, 500, 1000, date="14/12/2026"),
        ],
        "onion": [record("APMC Pune", "Onion", 2250, 1000, 3500)],
        "potato": [record("APMC Pune", "Potato", 1450, 700, 2200)],
    }
    snapshot = _build_snapshot(records, "2026-12-15T10:00:00+00:00")
    assert snapshot["prices"]["tomato"] == {"pune": 1200}
    assert snapshot["ranges"]["tomato"]["pune"]["price_date"] == "2026-12-15"


def test_build_snapshot_requires_every_crop():
    records = {
        "tomato": [record("APMC Pune", "Tomato", 1200, 600, 1800)],
        "onion": [record("APMC Pune", "Onion", 2250, 1000, 3500)],
        "potato": [],
    }
    with pytest.raises(ValueError):
        _build_snapshot(records, "2026-12-15T10:00:00+00:00")


def test_india_snapshot_keeps_curated_and_adds_directory_markets():
    records = {
        "tomato": [
            record("APMC Solapur", "Tomato", 1200, 600, 1800, district="Solapur"),
            record(
                "Muzaffarpur APMC", "Tomato", 1650, 1400, 1900,
                district="Muzaffarpur", state="Bihar",
            ),
        ],
        "onion": [
            record("APMC Solapur", "Onion", 1500, 800, 2000, district="Solapur"),
            record(
                "Muzaffarpur APMC", "Onion", 1700, 1400, 2000,
                district="Muzaffarpur", state="Bihar",
            ),
        ],
        "potato": [
            record("APMC Solapur", "Potato", 1300, 700, 1800, district="Solapur"),
            record(
                "Muzaffarpur APMC", "Potato", 1600, 1300, 1850,
                district="Muzaffarpur", state="Bihar",
            ),
        ],
    }

    snapshot = _build_india_snapshot(records, "2026-12-15T10:00:00+00:00")

    assert snapshot["live"] is True
    assert snapshot["scope"] == "india"
    assert snapshot["schema_version"] == 2
    assert snapshot["price_date"] == "2026-12-15"
    assert snapshot["prices"]["tomato"]["solapur"] == 1200
    dynamic = snapshot["prices"]["tomato"]
    assert "m-36" in dynamic
    assert dynamic["m-36"] == 1650
    assert snapshot["mandis"]["m-36"]["district"] == "Muzaffarpur"
    assert snapshot["mandis"]["m-36"]["state"] == "Bihar"
    assert snapshot["mandis"]["m-36"]["commission_rate"] == 0.012


def test_india_snapshot_falls_back_to_district_centroid():
    records = {
        "tomato": [
            record(
                "Unlisted Muzaffarpur Yard", "Tomato", 1500, 1200, 1800,
                district="Muzaffarpur", state="Bihar",
            )
        ],
        "onion": [
            record(
                "Unlisted Muzaffarpur Yard", "Onion", 1700, 1400, 2000,
                district="Muzaffarpur", state="Bihar",
            )
        ],
        "potato": [
            record(
                "Unlisted Muzaffarpur Yard", "Potato", 1600, 1300, 1850,
                district="Muzaffarpur", state="Bihar",
            )
        ],
    }

    snapshot = _build_india_snapshot(records, "2026-12-15T10:00:00+00:00")
    mandi_id = next(iter(snapshot["prices"]["tomato"]))
    assert snapshot["prices"]["tomato"][mandi_id] == 1500
    assert snapshot["mandis"][mandi_id]["district"] == "Muzaffarpur"
    assert snapshot["mandis"][mandi_id]["coord_precision"] == "district"
