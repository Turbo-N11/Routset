"""Price snapshot provider: live Agmarknet (data.gov.in) with demo fallback."""

from __future__ import annotations

import json
import logging
import os
import statistics
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from . import places
from .data import (
    CROPS,
    DATA_SOURCE,
    MANDIS,
    PRICE_BAND,
    PRICE_DATE,
    PRICE_DATE_LABEL,
    PRICES,
)

logger = logging.getLogger(__name__)

API_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
CACHE_TTL_SECONDS = 3 * 60 * 60
SCHEMA_VERSION = 2
CACHE_PATH = Path(__file__).resolve().parents[1] / ".cache" / "live_prices.json"

EN_MONTHS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]

MARKET_ALIASES: dict[str, list[str]] = {
    "pune": ["APMC Pune", "Pune"],
    "vashi": ["Mumbai-Onion & Potato Market", "APMC Mumbai"],
    "nashik": ["APMC Nashik", "Nashik"],
    "lasalgaon": ["Lasalgaon(Niphad)", "Lasalgaon(Vinchur)", "Lasalgaon", "APMC Lasalgaon"],
    "pimpalgaon": [
        "APMC Pimpalgaon Baswant",
        "Pimpalgaon Baswant(Saykheda)",
        "Pimpalgaon Baswant",
    ],
    "nagpur": ["APMC Nagpur", "Nagpur"],
    "aurangabad": [
        "APMC Chattrapati Sambhajinagar",
        "APMC Chhatrapati Sambhajinagar",
        "APMC Aurangabad",
    ],
    "solapur": ["APMC Solapur", "Solapur"],
    "kolhapur": ["APMC Kolhapur", "Kolhapur"],
    "sangli": ["Sangli(Phale, Bhajipala Market)", "APMC Sangli"],
    "ahmednagar": ["APMC Ahmednagar", "APMC Ahilyanagar", "Ahmednagar", "Ahilyanagar"],
    "jalgaon": ["APMC Jalgaon", "Jalgaon"],
    "latur": ["APMC Latur", "Latur"],
    "amravati": ["Amrawati(Frui & Veg. Market)", "Amrawati(Fruit & Veg. Market)", "Amravati"],
    "chandrapur": ["Chandrapur(Ganjwad)", "APMC Chandrapur", "Chandrapur"],
}

_lock = threading.Lock()


def _norm_market(name: str) -> str:
    return " ".join(str(name).lower().strip().split())


ALIAS_LOOKUP: dict[str, str] = {}
for _mandi_id, _aliases in MARKET_ALIASES.items():
    for _alias in _aliases:
        ALIAS_LOOKUP[_norm_market(_alias)] = _mandi_id


def english_date_label(iso_date: str) -> str:
    try:
        year, month, day = (int(part) for part in iso_date.split("-"))
        return f"{day} {EN_MONTHS[month - 1]} {year}"
    except (ValueError, IndexError):
        return iso_date


def _iso_from_agmarknet(value: str) -> str:
    return datetime.strptime(str(value).strip(), "%d/%m/%Y").strftime("%Y-%m-%d")


def _number(value: Any) -> float:
    return float(str(value).replace(",", "").strip())


def _seed_snapshot() -> dict[str, Any]:
    ranges: dict[str, dict[str, dict[str, Any]]] = {}
    for crop, mandi_prices in PRICES.items():
        band_low, band_high = PRICE_BAND[crop]
        ranges[crop] = {}
        for mandi_id, modal in mandi_prices.items():
            ranges[crop][mandi_id] = {
                "min": round(float(modal) * band_low / 10) * 10,
                "max": round(float(modal) * band_high / 10) * 10,
                "price_date": PRICE_DATE,
            }
    return {
        "prices": {crop: dict(values) for crop, values in PRICES.items()},
        "ranges": ranges,
        "price_date": PRICE_DATE,
        "crop_dates": {crop: PRICE_DATE for crop in PRICES},
        "price_date_label": PRICE_DATE_LABEL,
        "data_source": DATA_SOURCE,
        "live": False,
        "fetched_at": None,
        "fallback_reason": None,
        "mandis": {mandi["id"]: dict(mandi) for mandi in MANDIS},
        "scope": "maharashtra",
        "schema_version": SCHEMA_VERSION,
    }


_snapshot: dict[str, Any] = _seed_snapshot()


def get_snapshot() -> dict[str, Any]:
    return _snapshot


def _set_snapshot(snapshot: dict[str, Any]) -> None:
    global _snapshot
    _snapshot = snapshot


def _build_snapshot(
    records_by_crop: dict[str, list[dict[str, Any]]],
    fetched_at: str,
) -> dict[str, Any]:
    prices: dict[str, dict[str, float]] = {}
    ranges: dict[str, dict[str, dict[str, Any]]] = {}
    crop_dates: dict[str, str] = {}

    for crop in CROPS:
        records = records_by_crop.get(crop, [])
        if not records:
            raise ValueError(f"No live records returned for {crop}")

        dated: list[tuple[str, dict[str, Any]]] = []
        for record in records:
            try:
                iso_date = _iso_from_agmarknet(record.get("arrival_date", ""))
            except ValueError:
                continue
            dated.append((iso_date, record))

        if not dated:
            raise ValueError(f"No parseable arrival dates for {crop}")

        latest_date = max(iso_date for iso_date, _ in dated)
        latest_records = [record for iso_date, record in dated if iso_date == latest_date]

        rows_by_mandi: dict[str, dict[str, list[dict[str, Any]]]] = {}
        for record in latest_records:
            mandi_id = ALIAS_LOOKUP.get(_norm_market(record.get("market", "")))
            if mandi_id is None:
                continue
            market_key = _norm_market(record.get("market", ""))
            rows_by_mandi.setdefault(mandi_id, {}).setdefault(market_key, []).append(record)

        crop_prices: dict[str, float] = {}
        crop_ranges: dict[str, dict[str, Any]] = {}
        for mandi in MANDIS:
            mandi_id = mandi["id"]
            market_rows = rows_by_mandi.get(mandi_id)
            if not market_rows:
                continue
            chosen_rows: list[dict[str, Any]] = []
            for alias in MARKET_ALIASES.get(mandi_id, []):
                chosen_rows = market_rows.get(_norm_market(alias), [])
                if chosen_rows:
                    break
            if not chosen_rows:
                continue

            modal_values = []
            min_values = []
            max_values = []
            for row in chosen_rows:
                try:
                    modal = _number(row.get("modal_price"))
                    low = _number(row.get("min_price"))
                    high = _number(row.get("max_price"))
                except (TypeError, ValueError):
                    continue
                if modal <= 0:
                    continue
                modal_values.append(modal)
                min_values.append(low)
                max_values.append(high)

            if not modal_values:
                continue

            modal_price = float(statistics.median(modal_values))
            price_min = min(min_values)
            price_max = max(max_values)
            if price_min <= 0:
                band_low, _ = PRICE_BAND[crop]
                price_min = round(modal_price * band_low / 10) * 10
            if price_max <= 0:
                _, band_high = PRICE_BAND[crop]
                price_max = round(modal_price * band_high / 10) * 10

            crop_prices[mandi_id] = round(modal_price, 2)
            crop_ranges[mandi_id] = {
                "min": round(price_min, 2),
                "max": round(price_max, 2),
                "price_date": latest_date,
            }

        if not crop_prices:
            raise ValueError(f"No supported Maharashtra mandis found for {crop}")

        prices[crop] = crop_prices
        ranges[crop] = crop_ranges
        crop_dates[crop] = latest_date

    snapshot_date = max(crop_dates.values())
    return {
        "prices": prices,
        "ranges": ranges,
        "price_date": snapshot_date,
        "crop_dates": crop_dates,
        "price_date_label": english_date_label(snapshot_date),
        "data_source": "Agmarknet daily mandi prices via data.gov.in (OGD API)",
        "live": True,
        "fetched_at": fetched_at,
        "fallback_reason": None,
        "mandis": {mandi["id"]: dict(mandi) for mandi in MANDIS},
        "scope": "maharashtra",
        "schema_version": SCHEMA_VERSION,
    }


def _price_stats(rows: list[dict[str, Any]], crop: str) -> tuple[float, float, float] | None:
    modal_values: list[float] = []
    min_values: list[float] = []
    max_values: list[float] = []
    for row in rows:
        try:
            modal = _number(row.get("modal_price"))
            low = _number(row.get("min_price"))
            high = _number(row.get("max_price"))
        except (TypeError, ValueError):
            continue
        if modal <= 0:
            continue
        modal_values.append(modal)
        min_values.append(low)
        max_values.append(high)
    if not modal_values:
        return None
    modal_price = float(statistics.median(modal_values))
    price_min = min(min_values)
    price_max = max(max_values)
    if price_min <= 0:
        band_low, _ = PRICE_BAND[crop]
        price_min = round(modal_price * band_low / 10) * 10
    if price_max <= 0:
        _, band_high = PRICE_BAND[crop]
        price_max = round(modal_price * band_high / 10) * 10
    return round(modal_price, 2), round(price_min, 2), round(price_max, 2)


def _build_india_snapshot(
    records_by_crop: dict[str, list[dict[str, Any]]],
    fetched_at: str,
) -> dict[str, Any]:
    """Aggregate the all-India Agmarknet feed into a dynamic mandi snapshot."""
    prices: dict[str, dict[str, float]] = {}
    ranges: dict[str, dict[str, dict[str, Any]]] = {}
    crop_dates: dict[str, str] = {}
    mandis: dict[str, dict[str, Any]] = {}

    for crop in CROPS:
        records = records_by_crop.get(crop, [])
        if not records:
            raise ValueError(f"No live records returned for {crop}")

        dated: list[tuple[str, dict[str, Any]]] = []
        for record in records:
            try:
                iso_date = _iso_from_agmarknet(record.get("arrival_date", ""))
            except ValueError:
                continue
            dated.append((iso_date, record))
        if not dated:
            raise ValueError(f"No parseable arrival dates for {crop}")

        latest_date = max(iso_date for iso_date, _ in dated)
        latest_records = [record for iso_date, record in dated if iso_date == latest_date]

        curated_rows: dict[str, list[dict[str, Any]]] = {}
        dynamic_groups: dict[tuple[str, str, str], dict[str, Any]] = {}
        for record in latest_records:
            state = str(record.get("state") or "").strip()
            district = str(record.get("district") or "").strip()
            market = str(record.get("market") or "").strip()
            if not market:
                continue
            curated_id = ALIAS_LOOKUP.get(_norm_market(market))
            if curated_id:
                curated_rows.setdefault(curated_id, []).append(record)
                continue
            key = (
                places.normalize_state(state),
                places.normalize_district(district),
                places.normalize_market(market),
            )
            if not key[2]:
                continue
            group = dynamic_groups.setdefault(
                key, {"state": state, "district": district, "market": market, "rows": []}
            )
            group["rows"].append(record)

        crop_prices: dict[str, float] = {}
        crop_ranges: dict[str, dict[str, Any]] = {}

        for mandi in MANDIS:
            mandi_id = mandi["id"]
            rows = curated_rows.get(mandi_id)
            if not rows:
                continue
            stats = _price_stats(rows, crop)
            if stats is None:
                continue
            modal, low, high = stats
            crop_prices[mandi_id] = modal
            crop_ranges[mandi_id] = {"min": low, "max": high, "price_date": latest_date}
            if mandi_id not in mandis:
                mandis[mandi_id] = dict(mandi)

        for key, group in dynamic_groups.items():
            stats = _price_stats(group["rows"], crop)
            if stats is None:
                continue
            modal, low, high = stats
            state = group["state"]
            district = group["district"]
            market = group["market"]
            coords = places.lookup_market(state, district, market)
            if coords["lat"] is None or coords["lon"] is None:
                logger.warning("No coordinates for %s / %s / %s", state, district, market)
                continue
            code = str(coords.get("code") or "").strip()
            state_slug = places.normalize_state(state).replace(" ", "-")
            district_slug = places.normalize_district(district).replace(" ", "-")
            market_slug = places.normalize_market(market).replace(" ", "-")
            if code:
                mandi_id = f"m-{code.lower()}"
            else:
                mandi_id = f"m-{state_slug}-{district_slug}-{market_slug}"
            existing = mandis.get(mandi_id)
            if existing is not None and (
                existing.get("name") != market or existing.get("district") != district
            ):
                mandi_id = f"{mandi_id}-{market_slug}"
            display_district = district or coords.get("district") or state
            mandis[mandi_id] = {
                "id": mandi_id,
                "name": market,
                "name_hi": market,
                "name_mr": market,
                "district": display_district,
                "district_hi": display_district,
                "district_mr": display_district,
                "state": state,
                "lat": float(coords["lat"]),
                "lon": float(coords["lon"]),
                "commission_rate": places.DEFAULT_COMMISSION_RATE,
                "flat_charge_per_q": places.DEFAULT_FLAT_CHARGE_PER_Q,
                "coord_precision": coords["precision"],
            }
            crop_prices[mandi_id] = modal
            crop_ranges[mandi_id] = {"min": low, "max": high, "price_date": latest_date}

        if not crop_prices:
            raise ValueError(f"No priced markets found for {crop}")
        prices[crop] = crop_prices
        ranges[crop] = crop_ranges
        crop_dates[crop] = latest_date

    snapshot_date = max(crop_dates.values())
    return {
        "prices": prices,
        "ranges": ranges,
        "price_date": snapshot_date,
        "crop_dates": crop_dates,
        "price_date_label": english_date_label(snapshot_date),
        "data_source": "Agmarknet daily mandi prices via data.gov.in (OGD API)",
        "live": True,
        "fetched_at": fetched_at,
        "fallback_reason": None,
        "mandis": mandis,
        "scope": "india",
        "schema_version": SCHEMA_VERSION,
    }


def _request_page(
    client: httpx.Client,
    api_key: str,
    crop: str,
    offset: int,
) -> dict[str, Any]:
    params = {
        "api-key": api_key,
        "format": "json",
        "limit": 1000,
        "offset": offset,
        "filters[commodity]": CROPS[crop]["en"],
    }
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            response = client.get(API_URL, params=params)
            response.raise_for_status()
            payload = response.json()
            status = str(payload.get("status", "")).lower()
            if status not in ("ok", "success"):
                raise ValueError(f"data.gov.in returned status={payload.get('status')!r}")
            return payload
        except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt < 1:
                time.sleep(1.0)
    raise RuntimeError(f"data.gov.in request failed for {crop} at offset {offset}: {last_error}")


def _fetch_crop_records(client: httpx.Client, api_key: str, crop: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    offset = 0
    while True:
        payload = _request_page(client, api_key, crop, offset)
        page = payload.get("records") or []
        records.extend(page)
        if not page:
            break
        try:
            total = int(payload.get("total", 0) or 0)
        except (TypeError, ValueError):
            total = 0
        offset += len(page)
        if total and len(records) >= total:
            break
        if offset > 20000:
            break
        time.sleep(0.2)
    return records


def fetch_live_snapshot(api_key: str) -> dict[str, Any]:
    if not api_key.strip():
        raise ValueError("DATA_GOV_API_KEY is empty")
    records_by_crop: dict[str, list[dict[str, Any]]] = {}
    headers = {
        "User-Agent": "Routset/1.0 (mandi advisor prototype)",
        "Accept": "application/json",
    }
    with httpx.Client(
        timeout=httpx.Timeout(15.0, connect=6.0),
        headers=headers,
    ) as client:
        for crop in CROPS:
            records_by_crop[crop] = _fetch_crop_records(client, api_key.strip(), crop)
    fetched_at = datetime.now(timezone.utc).isoformat()
    return _build_india_snapshot(records_by_crop, fetched_at)


def _write_cache(snapshot: dict[str, Any]) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        logger.warning("Could not write live price cache: %s", exc)


def _read_cache(max_age_seconds: int | None = CACHE_TTL_SECONDS) -> dict[str, Any] | None:
    if not CACHE_PATH.exists():
        return None
    try:
        snapshot = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        if (
            not snapshot.get("live")
            or not snapshot.get("prices")
            or snapshot.get("schema_version") != SCHEMA_VERSION
            or not snapshot.get("mandis")
        ):
            return None
        if max_age_seconds is not None:
            fetched_at = snapshot.get("fetched_at")
            if not fetched_at:
                return None
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(fetched_at)).total_seconds()
            if age > max_age_seconds:
                return None
        return snapshot
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def init_prices(force: bool = False) -> dict[str, Any]:
    """Load live prices from cache/API when a key is configured, else use demo."""
    global _snapshot
    if os.getenv("ROUTSET_USE_LIVE", "1").strip() == "0":
        _set_snapshot(_seed_snapshot())
        return _snapshot

    api_key = os.getenv("DATA_GOV_API_KEY", "").strip()
    if not api_key:
        _set_snapshot(_seed_snapshot())
        return _snapshot

    with _lock:
        if not force:
            cached = _read_cache()
            if cached is not None:
                _set_snapshot(cached)
                return _snapshot

        try:
            snapshot = fetch_live_snapshot(api_key)
            _write_cache(snapshot)
            _set_snapshot(snapshot)
            return _snapshot
        except Exception as exc:
            logger.warning("Live price fetch failed; using fallback snapshot: %s", exc)
            stale_cache = _read_cache(max_age_seconds=None)
            if stale_cache is not None:
                stale_cache["fallback_reason"] = f"Live refresh failed: {exc}"
                _set_snapshot(stale_cache)
                return _snapshot
            fallback = _seed_snapshot()
            fallback["fallback_reason"] = f"Live fetch failed: {exc}"
            _set_snapshot(fallback)
            return _snapshot
