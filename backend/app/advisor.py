"""Take-home ranking engine."""

from __future__ import annotations

import difflib
import math
import re
from datetime import datetime, timezone
from typing import Any

from . import places, prices
from .data import (
    AVERAGE_SPEED_KMH,
    CROPS,
    DEFAULT_TRANSPORT_RATE,
    LANGUAGE_CODES,
    MANDIS,
    PRICE_BAND,
    ROAD_FACTOR,
    VILLAGES,
)
from .parser import normalize_text

HI_MONTHS = {
    1: "जनवरी", 2: "फरवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून",
    7: "जुलाई", 8: "अगस्त", 9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर",
}
MR_MONTHS = {
    1: "जानेवारी", 2: "फेब्रुवारी", 3: "मार्च", 4: "एप्रिल", 5: "मे", 6: "जून",
    7: "जुलै", 8: "ऑगस्ट", 9: "सप्टेंबर", 10: "ऑक्टोबर", 11: "नोव्हेंबर", 12: "डिसेंबर",
}
INDIA_SEARCH_RADIUS_KM = 350.0


def village_aliases(village: dict[str, Any]) -> list[str]:
    return [village["name"], village["name_hi"], village["name_mr"], *village.get("aliases", [])]


def resolve_village(query: str) -> tuple[dict[str, Any] | None, list[str]]:
    normalized = normalize_text(query)
    if not normalized:
        return None, []

    best: tuple[int, dict[str, Any]] | None = None
    for village in VILLAGES:
        for alias in village_aliases(village):
            alias_norm = normalize_text(alias)
            if alias_norm == normalized:
                score = len(alias_norm)
                if best is None or score > best[0]:
                    best = (score, village)
    if best:
        return best[1], []

    alias_lookup: dict[str, dict[str, Any]] = {}
    for village in VILLAGES:
        for alias in village_aliases(village):
            alias_lookup[normalize_text(alias)] = village
    close = difflib.get_close_matches(normalized, list(alias_lookup), n=1, cutoff=0.72)
    if close:
        return alias_lookup[close[0]], []

    suggestions: list[str] = []
    for candidate in difflib.get_close_matches(normalized, list(alias_lookup), n=6, cutoff=0.35):
        village = alias_lookup[candidate]
        if village["name"] not in suggestions:
            suggestions.append(village["name"])
    if not suggestions:
        suggestions = [v["name"] for v in VILLAGES[:6]]
    return None, suggestions


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def road_distance_km(village: dict[str, Any], mandi: dict[str, Any]) -> float:
    straight = haversine_km(village["lat"], village["lon"], mandi["lat"], mandi["lon"])
    return max(1.0, straight * ROAD_FACTOR)


def localized_village(village: dict[str, Any], language: str) -> str:
    if language == "hi":
        return village.get("name_hi", village["name"])
    if language == "mr":
        return village.get("name_mr", village["name"])
    return village["name"]


def localized_mandi_name(mandi: dict[str, Any], language: str) -> str:
    if language == "hi":
        return mandi.get("name_hi") or mandi.get("mandi_name_hi") or mandi.get("name") or mandi.get("mandi_name", "")
    if language == "mr":
        return mandi.get("name_mr") or mandi.get("mandi_name_mr") or mandi.get("name") or mandi.get("mandi_name", "")
    return mandi.get("name") or mandi.get("mandi_name", "")


def localized_district(mandi: dict[str, Any], language: str) -> str:
    if language == "hi":
        return mandi.get("district_hi", mandi["district"])
    if language == "mr":
        return mandi.get("district_mr", mandi["district"])
    return mandi["district"]


def _trim_number(value: float) -> str:
    if abs(value - round(value)) < 0.005:
        return str(int(round(value)))
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _spoken_int(value: float) -> str:
    return str(int(round(value)))


def local_date_label(language: str, date_str: str | None = None) -> str:
    if date_str is None:
        date_str = prices.get_snapshot()["price_date"]
    try:
        year, month, day = (int(part) for part in date_str.split("-"))
    except (ValueError, AttributeError):
        return date_str
    if language == "hi":
        return f"{day} {HI_MONTHS[month]} {year}"
    if language == "mr":
        return f"{day} {MR_MONTHS[month]} {year}"
    return prices.english_date_label(date_str)


def _rank_mandi(
    mandi: dict[str, Any],
    village: dict[str, Any],
    crop: str,
    quantity_quintals: float,
    transport_rate: float,
    snapshot: dict[str, Any],
) -> dict[str, Any]:
    crop_info = CROPS[crop]
    mandi_id = mandi["id"]
    modal_price = float(snapshot["prices"][crop][mandi_id])
    price_range = snapshot.get("ranges", {}).get(crop, {}).get(mandi_id)
    if price_range:
        price_min = float(price_range["min"])
        price_max = float(price_range["max"])
        price_date = price_range.get("price_date", snapshot["price_date"])
    else:
        band_low, band_high = PRICE_BAND[crop]
        price_min = round(modal_price * band_low / 10) * 10
        price_max = round(modal_price * band_high / 10) * 10
        price_date = snapshot["price_date"]

    distance_km = road_distance_km(village, mandi)
    travel_hours = max(0.25, distance_km / AVERAGE_SPEED_KMH)
    spoilage_pct = min(
        crop_info["spoilage_cap_pct"],
        crop_info["spoilage_base_pct"] + crop_info["spoilage_per_hour_pct"] * travel_hours,
    )

    spoilage_fraction = spoilage_pct / 100.0
    sale_value_per_q = modal_price * (1.0 - spoilage_fraction)
    spoilage_loss_per_q = modal_price * spoilage_fraction
    transport_per_q = distance_km * transport_rate
    commission_per_q = sale_value_per_q * mandi["commission_rate"]
    flat_charge_per_q = mandi["flat_charge_per_q"]
    charges_per_q = commission_per_q + flat_charge_per_q
    net_per_q = sale_value_per_q - transport_per_q - charges_per_q

    return {
        "mandi_id": mandi["id"],
        "mandi_name": mandi["name"],
        "mandi_name_hi": mandi["name_hi"],
        "mandi_name_mr": mandi["name_mr"],
        "district": mandi["district"],
        "district_hi": mandi["district_hi"],
        "district_mr": mandi["district_mr"],
        "distance_km": round(distance_km, 1),
        "travel_hours": round(travel_hours, 2),
        "price_modal_per_q": round(modal_price, 2),
        "price_min_per_q": round(price_min, 2),
        "price_max_per_q": round(price_max, 2),
        "price_date": price_date,
        "spoilage_pct": round(spoilage_pct, 2),
        "board_value_per_q": round(modal_price, 2),
        "sale_value_per_q": round(sale_value_per_q, 2),
        "spoilage_loss_per_q": round(spoilage_loss_per_q, 2),
        "transport_per_q": round(transport_per_q, 2),
        "commission_per_q": round(commission_per_q, 2),
        "flat_charge_per_q": round(flat_charge_per_q, 2),
        "charges_per_q": round(charges_per_q, 2),
        "net_per_q": round(net_per_q, 2),
        "net_total": round(net_per_q * quantity_quintals, 2),
        "sale_value_total": round(sale_value_per_q * quantity_quintals, 2),
        "spoilage_loss_total": round(spoilage_loss_per_q * quantity_quintals, 2),
        "transport_total": round(transport_per_q * quantity_quintals, 2),
        "charges_total": round(charges_per_q * quantity_quintals, 2),
        "quantity_quintals": round(quantity_quintals, 2),
        "commission_rate": mandi["commission_rate"],
    }


def _build_insight(
    rankings: list[dict[str, Any]],
    best: dict[str, Any],
    crop: str,
    quantity_quintals: float,
    language: str,
) -> dict[str, Any]:
    highest = max(rankings, key=lambda r: r["price_modal_per_q"])
    is_trap = highest["mandi_id"] != best["mandi_id"]
    crop_name = CROPS[crop][language]
    best_name = localized_mandi_name(best, language)
    highest_name = localized_mandi_name(highest, language)
    delta_per_q = round(best["net_per_q"] - highest["net_per_q"], 2)
    delta_total = round(delta_per_q * quantity_quintals, 2)

    if is_trap:
        if language == "hi":
            text = (
                f"{highest_name} में बोर्ड भाव सबसे ऊँचा (₹{_spoken_int(highest['price_modal_per_q'])}/क्विंटल) है, "
                f"लेकिन परिवहन, शुल्क और सड़न के बाद {best_name} में ₹{_spoken_int(delta_per_q)} प्रति क्विंटल "
                f"ज़्यादा हाथ में आते हैं।"
            )
        elif language == "mr":
            text = (
                f"{highest_name} येथे बोर्ड दर सर्वाधिक (₹{_spoken_int(highest['price_modal_per_q'])}/क्विंटल) आहे, "
                f"पण वाहतूक, शुल्क आणि नासाडी वजा केल्यावर {best_name} येथे प्रति क्विंटल "
                f"₹{_spoken_int(delta_per_q)} जास्त हातात राहतात."
            )
        else:
            text = (
                f"{highest_name} lists the highest price at ₹{_spoken_int(highest['price_modal_per_q'])}/q, "
                f"but after transport, charges and spoilage, {best_name} leaves "
                f"₹{_spoken_int(delta_per_q)} more per quintal in your hand."
            )
    else:
        if language == "hi":
            text = (
                f"{best_name} में सबसे ऊँचा बोर्ड भाव है और बाकी खर्चों के बाद भी यही सबसे अच्छा है।"
            )
        elif language == "mr":
            text = (
                f"{best_name} येथे सर्वाधिक बोर्ड दर आहे आणि खर्च वजा केल्यावरही हेच सर्वात फायदेशीर आहे."
            )
        else:
            text = f"{best_name} has the highest listed price and still comes out best after costs."

    return {
        "is_listed_price_trap": is_trap,
        "highest_listed_mandi": highest["mandi_name"],
        "highest_listed_price_per_q": highest["price_modal_per_q"],
        "best_mandi": best["mandi_name"],
        "delta_per_q": delta_per_q,
        "delta_total": delta_total,
        "text": text,
        "crop": crop_name,
    }


def _build_speech_text(
    best: dict[str, Any],
    second: dict[str, Any] | None,
    village: dict[str, Any],
    crop: str,
    quantity_quintals: float,
    language: str,
    price_date: str,
) -> str:
    mandi_name = localized_mandi_name(best, language)
    crop_name = CROPS[crop][language]
    qty_text = _trim_number(quantity_quintals)
    extra_total = round(best["net_total"] - second["net_total"], 2) if second else 0.0
    extra_per_q = round(best["net_per_q"] - second["net_per_q"], 2) if second else 0.0
    net_per_q = _spoken_int(best["net_per_q"])
    net_total = _spoken_int(best["net_total"])
    price = _spoken_int(best["price_modal_per_q"])
    spoilage = _trim_number(best["spoilage_pct"])
    transport = _spoken_int(best["transport_per_q"])
    charges = _spoken_int(best["charges_per_q"])
    date_label = local_date_label(language, price_date)
    village_name = localized_village(village, language)

    if language == "hi":
        parts = [
            f"सबसे ज़्यादा कमाई {mandi_name} मंडी से होगी।",
            f"{village_name} से {qty_text} क्विंटल {crop_name} पर आपके हाथ में लगभग ₹{net_per_q} प्रति क्विंटल, यानी कुल ₹{net_total} बचेंगे।",
        ]
        if second:
            parts.append(
                f"यह दूसरे विकल्प से ₹{_spoken_int(extra_per_q)} प्रति क्विंटल, यानी कुल ₹{_spoken_int(extra_total)} ज़्यादा है।"
            )
        parts.append(
            f"बोर्ड भाव ₹{price} प्रति क्विंटल है; {spoilage} प्रतिशत सड़न, ₹{transport} परिवहन और ₹{charges} मंडी शुल्क घटाने के बाद।"
        )
        parts.append(f"भाव की तारीख {date_label} है।")
        return " ".join(parts)

    if language == "mr":
        parts = [
            f"सर्वाधिक पैसे {mandi_name} मंडईतून हातात राहतील.",
            f"{village_name} येथून {qty_text} क्विंटल {crop_name} साठी तुमच्या हातात सुमारे ₹{net_per_q} प्रति क्विंटल, म्हणजे एकूण ₹{net_total} राहतील.",
        ]
        if second:
            parts.append(
                f"हे दुसऱ्या पर्यायापेक्षा ₹{_spoken_int(extra_per_q)} प्रति क्विंटल, म्हणजे एकूण ₹{_spoken_int(extra_total)} जास्त आहे."
            )
        parts.append(
            f"बोर्ड दर ₹{price} प्रति क्विंटल आहे; {spoilage} टक्के नासाडी, ₹{transport} वाहतूक आणि ₹{charges} मंडई शुल्क वजा केल्यानंतर."
        )
        parts.append(f"दराची तारीख {date_label} आहे.")
        return " ".join(parts)

    parts = [
        f"The best take-home is at {mandi_name}.",
        f"For {qty_text} quintals of {crop_name} from {village_name}, you keep about ₹{net_per_q} per quintal, or ₹{net_total} in total.",
    ]
    if second:
        parts.append(
            f"That is ₹{_spoken_int(extra_per_q)} more per quintal, and ₹{_spoken_int(extra_total)} more in total, than the second option."
        )
    parts.append(
        f"The listed price is ₹{price} per quintal, after {spoilage} percent spoilage, ₹{transport} transport and ₹{charges} in mandi charges."
    )
    parts.append(f"Prices are dated {date_label}.")
    return " ".join(parts)


def build_advice(
    crop: str,
    quantity_quintals: float,
    village_query: str,
    transport_rate: float | None = None,
    language: str = "en",
) -> tuple[dict[str, Any], int]:
    """Return (payload, http_status)."""
    if crop not in CROPS:
        return {"detail": f"Unsupported crop '{crop}'. Choose tomato, onion or potato."}, 422
    if quantity_quintals is None or quantity_quintals <= 0:
        return {"detail": "Quantity must be greater than zero."}, 422
    if quantity_quintals > 10000:
        return {"detail": "Quantity looks too large for this prototype (max 10,000 quintals)."}, 422

    snapshot = prices.get_snapshot()
    village, suggestions = resolve_village(village_query)
    if village is None and snapshot.get("live"):
        village = places.resolve_place(village_query)
    if village is None:
        return {
            "detail": f"We couldn't locate '{village_query}'. Try a town, district or 'Town, State'.",
            "suggestions": suggestions,
        }, 422

    rate = DEFAULT_TRANSPORT_RATE if transport_rate is None else float(transport_rate)
    if rate < 0:
        return {"detail": "Transport rate cannot be negative."}, 422

    language = language if language in LANGUAGE_CODES else "en"
    crop_prices = snapshot["prices"].get(crop, {})
    snapshot_mandis = snapshot.get("mandis") or {m["id"]: m for m in MANDIS}

    rankings = [
        _rank_mandi(mandi, village, crop, quantity_quintals, rate, snapshot)
        for mandi_id, mandi in snapshot_mandis.items()
        if mandi_id in crop_prices
    ]
    if not rankings:
        return {
            "detail": f"No live mandi prices are available for {CROPS[crop]['en']} right now. Try again later.",
        }, 503

    if snapshot.get("scope") == "india":
        within = [row for row in rankings if row["distance_km"] <= INDIA_SEARCH_RADIUS_KM]
        if len(within) >= 5:
            rankings = within
        else:
            nearest = sorted(rankings, key=lambda row: row["distance_km"])[:15]
            included = {row["mandi_id"] for row in within} | {row["mandi_id"] for row in nearest}
            rankings = [row for row in rankings if row["mandi_id"] in included]
    rankings.sort(key=lambda row: (-row["net_total"], row["distance_km"], row["mandi_name"]))
    for index, row in enumerate(rankings, start=1):
        row["rank"] = index

    price_date = snapshot.get("crop_dates", {}).get(crop, snapshot["price_date"])
    top_three = rankings[:3]
    best = top_three[0]
    second = top_three[1] if len(top_three) > 1 else None
    insight = _build_insight(rankings, best, crop, quantity_quintals, language)
    speech_text = _build_speech_text(
        best, second, village, crop, quantity_quintals, language, price_date
    )

    payload = {
        "request": {
            "crop": crop,
            "crop_label": CROPS[crop][language],
            "quantity_quintals": round(quantity_quintals, 2),
            "quantity_label": _trim_number(quantity_quintals),
            "village": {
                "id": village["id"],
                "name": village["name"],
                "name_hi": village.get("name_hi", village["name"]),
                "name_mr": village.get("name_mr", village["name"]),
                "district": village.get("district", ""),
            },
            "transport_rate": rate,
            "language": language,
            "language_code": LANGUAGE_CODES[language],
        },
        "price_date": price_date,
        "price_date_label": local_date_label(language, price_date),
        "data_source": snapshot["data_source"],
        "live": bool(snapshot.get("live")),
        "assumptions": {
            "transport_rate_per_q_km": rate,
            "road_factor": ROAD_FACTOR,
            "average_speed_kmh": AVERAGE_SPEED_KMH,
            "formula": "take_home = price x (1 - spoilage) x quantity - transport - mandi charges",
            "search_radius_km": INDIA_SEARCH_RADIUS_KM if snapshot.get("scope") == "india" else None,
            "note": (
                "Distances are road-distance estimates. Mandi charges use 1.2% commission + Rs 20/quintal "
                "for non-curated markets. Spoilage and rates are editable estimates, not guarantees."
            ) if snapshot.get("scope") == "india" else (
                "Distances are road-distance estimates. Spoilage and rates are editable estimates, not guarantees."
            ),
        },
        "best": best,
        "rankings": top_three,
        "others": rankings[3:],
        "insight": insight,
        "speech_text": speech_text,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    return payload, 200
