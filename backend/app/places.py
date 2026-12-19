"""Place lookup and market coordinates for pan-India coverage.

The market directory is a static extract of Agmarknet market locations from the
India Data Portal agriculture-marketing dataset, plus a handful of missing
markets located with OpenStreetMap Nominatim. A few live market names are not in
that directory; those fall back to the district or state centroid so they can
still participate in a ranking. User-entered places outside the curated
Maharashtra list are resolved through the directory first and Nominatim second.
"""

from __future__ import annotations

import csv
import difflib
import json
import logging
import re
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

from .parser import normalize_text

logger = logging.getLogger(__name__)

DIRECTORY_PATH = Path(__file__).resolve().with_name("mandi_directory.csv")
GEOCODE_CACHE_PATH = Path(__file__).resolve().parents[1] / ".cache" / "geocodes.json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_USER_AGENT = "Routset/1.0 (mandi advisor prototype)"
NOMINATIM_MIN_INTERVAL = 1.05

DEFAULT_COMMISSION_RATE = 0.012
DEFAULT_FLAT_CHARGE_PER_Q = 20.0

STATE_ALIASES = {
    "keralam": "kerala",
    "nct of delhi": "delhi",
    "chattisgarh": "chhattisgarh",
    "jammu kashmir": "jammu and kashmir",
    "andaman and nicobar": "andaman and nicobar islands",
    "andaman nicobar": "andaman and nicobar islands",
    "orissa": "odisha",
    "pondicherry": "puducherry",
    "uttaranchal": "uttarakhand",
}

_MARKET_FILLERS = {
    "apmc", "mandi", "market", "yard", "agricultural", "produce", "committee",
    "committees", "fruits", "fruit", "vegetables", "vegetable", "veg", "krishi",
    "upaj", "samiti", "sub", "principal", "main", "new", "old", "daily",
    "bazaar", "bazar", "rm", "amc",
}


def _ascii_tokens(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def normalize_state(value: str) -> str:
    cleaned = _ascii_tokens(value)
    return STATE_ALIASES.get(cleaned, cleaned)


def normalize_district(value: str) -> str:
    return _ascii_tokens(value)


def normalize_market(value: str) -> str:
    text = str(value or "").lower()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    tokens = [token for token in text.split() if token not in _MARKET_FILLERS]
    return " ".join(tokens)


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-") or "place"


def _load_directory() -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    if not DIRECTORY_PATH.exists():
        logger.warning("Market directory not found at %s", DIRECTORY_PATH)
        return entries
    try:
        with DIRECTORY_PATH.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                try:
                    lat = float(row["latitude"])
                    lon = float(row["longitude"])
                except (KeyError, TypeError, ValueError):
                    continue
                if not (6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0):
                    continue
                name = (row.get("market_name") or "").strip()
                state = (row.get("state") or "").strip()
                district = (row.get("district") or "").strip()
                if not name or not state:
                    continue
                entries.append(
                    {
                        "code": (row.get("market_code") or "").strip(),
                        "name": name,
                        "state": state,
                        "district": district,
                        "lat": lat,
                        "lon": lon,
                        "source": (row.get("source") or "").strip(),
                        "state_norm": normalize_state(state),
                        "district_norm": normalize_district(district),
                        "market_norm": normalize_market(name),
                    }
                )
    except OSError as exc:
        logger.warning("Could not read market directory: %s", exc)
    return entries


DIRECTORY: list[dict[str, Any]] = _load_directory()


def _average_coords(entries: list[dict[str, Any]]) -> tuple[float, float]:
    return (
        sum(entry["lat"] for entry in entries) / len(entries),
        sum(entry["lon"] for entry in entries) / len(entries),
    )


def _build_indexes(entries: list[dict[str, Any]]) -> None:
    global STATE_INDEX, DISTRICT_INDEX, DISTRICT_BY_NAME, MARKET_BY_STATE, MARKET_BY_NAME
    states: dict[str, list[dict[str, Any]]] = defaultdict(list)
    districts: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    markets_by_state: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    markets_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for entry in entries:
        states[entry["state_norm"]].append(entry)
        districts[(entry["state_norm"], entry["district_norm"])].append(entry)
        if entry["market_norm"]:
            markets_by_state[(entry["state_norm"], entry["market_norm"])].append(entry)
            markets_by_name[entry["market_norm"]].append(entry)

    STATE_INDEX = {}
    for state_norm, state_entries in states.items():
        lat, lon = _average_coords(state_entries)
        STATE_INDEX[state_norm] = {
            "name": state_entries[0]["state"],
            "lat": lat,
            "lon": lon,
            "entries": state_entries,
        }

    DISTRICT_INDEX = {}
    DISTRICT_BY_NAME = defaultdict(list)
    for (state_norm, district_norm), district_entries in districts.items():
        if not district_norm:
            continue
        lat, lon = _average_coords(district_entries)
        DISTRICT_INDEX[(state_norm, district_norm)] = {
            "name": district_entries[0]["district"],
            "state": district_entries[0]["state"],
            "state_norm": state_norm,
            "lat": lat,
            "lon": lon,
            "entries": district_entries,
        }
        DISTRICT_BY_NAME[district_norm].append((state_norm, district_norm))

    MARKET_BY_STATE = dict(markets_by_state)
    MARKET_BY_NAME = dict(markets_by_name)


STATE_INDEX: dict[str, dict[str, Any]] = {}
DISTRICT_INDEX: dict[tuple[str, str], dict[str, Any]] = {}
DISTRICT_BY_NAME: dict[str, list[tuple[str, str]]] = {}
MARKET_BY_STATE: dict[tuple[str, str], list[dict[str, Any]]] = {}
MARKET_BY_NAME: dict[str, list[dict[str, Any]]] = {}
_build_indexes(DIRECTORY)


def lookup_market(state: str, district: str, market: str) -> dict[str, Any]:
    """Find coordinates for a live Agmarknet market.

    Returns a dict with lat/lon, matched directory code/name, and precision:
    ``market`` (matched market), ``district`` (district centroid) or ``state``
    (state centroid). Returns precision ``none`` if the state is unknown.
    """
    state_norm = normalize_state(state)
    district_norm = normalize_district(district)
    market_norm = normalize_market(market)
    state_info = STATE_INDEX.get(state_norm)
    if not state_info:
        return {"lat": None, "lon": None, "precision": "none", "code": "", "name": ""}

    def market_result(entry: dict[str, Any]) -> dict[str, Any]:
        return {
            "lat": entry["lat"],
            "lon": entry["lon"],
            "precision": "market",
            "code": entry["code"],
            "name": entry["name"],
            "district": entry["district"],
        }

    if market_norm:
        state_matches = MARKET_BY_STATE.get((state_norm, market_norm), [])
        if state_matches:
            for entry in state_matches:
                if entry["district_norm"] == district_norm:
                    return market_result(entry)
            return market_result(state_matches[0])

        district_info = DISTRICT_INDEX.get((state_norm, district_norm))
        if district_info:
            for entry in district_info["entries"]:
                candidate = entry["market_norm"]
                if candidate and (
                    candidate == market_norm
                    or candidate.startswith(market_norm + " ")
                    or market_norm.startswith(candidate + " ")
                ):
                    return market_result(entry)

        for entry in state_info["entries"]:
            candidate = entry["market_norm"]
            if candidate and (
                candidate == market_norm
                or candidate.startswith(market_norm + " ")
                or market_norm.startswith(candidate + " ")
            ):
                return market_result(entry)

    district_info = DISTRICT_INDEX.get((state_norm, district_norm))
    if district_info:
        return {
            "lat": district_info["lat"],
            "lon": district_info["lon"],
            "precision": "district",
            "code": "",
            "name": district_info["name"],
            "district": district_info["name"],
        }

    # Some live records use a district spelling that does not match the directory.
    if district_norm:
        close = difflib.get_close_matches(
            district_norm,
            [key[1] for key in DISTRICT_INDEX if key[0] == state_norm],
            n=1,
            cutoff=0.82,
        )
        if close:
            fuzzy = DISTRICT_INDEX.get((state_norm, close[0]))
            if fuzzy:
                return {
                    "lat": fuzzy["lat"],
                    "lon": fuzzy["lon"],
                    "precision": "district",
                    "code": "",
                    "name": fuzzy["name"],
                    "district": fuzzy["name"],
                }

    return {
        "lat": state_info["lat"],
        "lon": state_info["lon"],
        "precision": "state",
        "code": "",
        "name": state_info["name"],
        "district": "",
    }


def _place(
    *,
    place_id: str,
    name: str,
    district: str,
    state: str,
    lat: float,
    lon: float,
    source: str,
    aliases: list[str] | None = None,
) -> dict[str, Any]:
    display_name = name.strip() or district.strip() or state.strip() or "Location"
    return {
        "id": place_id,
        "name": display_name,
        "name_hi": display_name,
        "name_mr": display_name,
        "district": district.strip() or state.strip() or display_name,
        "state": state.strip(),
        "lat": float(lat),
        "lon": float(lon),
        "aliases": aliases or [],
        "source": source,
    }


def _split_location_query(query: str) -> tuple[str, str | None]:
    parts = [part.strip() for part in re.split(r"[,/]", query) if part.strip()]
    if not parts:
        return query.strip(), None
    if len(parts) >= 2:
        last_state = normalize_state(parts[-1])
        if last_state in STATE_INDEX:
            place_part = ", ".join(parts[:-1])
            return place_part, last_state
        return parts[0], None
    # Support "Muzaffarpur Bihar" without a comma.
    words = query.strip().split()
    if len(words) >= 2:
        last_state = normalize_state(words[-1])
        if last_state in STATE_INDEX:
            return " ".join(words[:-1]), last_state
    return query.strip(), None


def _local_place(query: str) -> dict[str, Any] | None:
    raw = query.strip()
    if not raw:
        return None
    state_only = normalize_state(raw)
    if state_only in STATE_INDEX:
        info = STATE_INDEX[state_only]
        return _place(
            place_id=f"state-{_slug(state_only)}",
            name=info["name"],
            district=info["name"],
            state=info["name"],
            lat=info["lat"],
            lon=info["lon"],
            source="directory",
            aliases=[raw],
        )

    place_part, state_hint = _split_location_query(raw)
    district_norm = normalize_district(place_part)
    state_candidates = (
        [state_hint] if state_hint else [key[0] for key in DISTRICT_BY_NAME.get(district_norm, [])]
    )
    matches: list[tuple[str, str, dict[str, Any]]] = []
    for state_norm in state_candidates:
        info = DISTRICT_INDEX.get((state_norm, district_norm))
        if info:
            matches.append((state_norm, district_norm, info))
    if len(matches) == 1:
        state_norm, _, info = matches[0]
        return _place(
            place_id=f"district-{_slug(state_norm)}-{_slug(district_norm)}",
            name=info["name"],
            district=info["name"],
            state=info["state"],
            lat=info["lat"],
            lon=info["lon"],
            source="directory",
            aliases=[raw],
        )

    # Match a market/town name that occurs once in the directory.
    market_norm = normalize_market(place_part)
    if market_norm:
        market_matches = MARKET_BY_NAME.get(market_norm, [])
        if state_hint:
            market_matches = [e for e in market_matches if e["state_norm"] == state_hint]
        unique = {
            (entry["state_norm"], entry["district_norm"], entry["name"]): entry
            for entry in market_matches
        }
        if len(unique) == 1:
            entry = next(iter(unique.values()))
            display = place_part.strip().title() if place_part.islower() else place_part.strip()
            return _place(
                place_id=f"place-{_slug(entry['state_norm'])}-{_slug(market_norm)}",
                name=display,
                district=entry["district"],
                state=entry["state"],
                lat=entry["lat"],
                lon=entry["lon"],
                source="directory",
                aliases=[raw, entry["name"]],
            )
        if not state_hint and len(unique) > 1:
            # Prefer a Maharashtra match when the query is also a curated village.
            # Curated villages are checked before this function, so this only
            # helps when several directory entries share the same town name.
            states = {entry["state_norm"] for entry in unique.values()}
            if len(states) == 1:
                entries = list(unique.values())
                lat, lon = _average_coords(entries)
                first = entries[0]
                display = place_part.strip().title() if place_part.islower() else place_part.strip()
                return _place(
                    place_id=f"place-{_slug(first['state_norm'])}-{_slug(market_norm)}",
                    name=display,
                    district=first["district"],
                    state=first["state"],
                    lat=lat,
                    lon=lon,
                    source="directory",
                    aliases=[raw],
                )
    return None


_geocode_lock = threading.Lock()
_geocode_cache: dict[str, Any] | None = None
_last_geocode_at = 0.0


def _load_geocode_cache() -> dict[str, Any]:
    global _geocode_cache
    if _geocode_cache is not None:
        return _geocode_cache
    try:
        if GEOCODE_CACHE_PATH.exists():
            data = json.loads(GEOCODE_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                _geocode_cache = data
                return _geocode_cache
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    _geocode_cache = {}
    return _geocode_cache


def _save_geocode_cache(cache: dict[str, Any]) -> None:
    try:
        GEOCODE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        GEOCODE_CACHE_PATH.write_text(
            json.dumps(cache, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as exc:
        logger.warning("Could not write geocode cache: %s", exc)


def _place_from_geocode(query: str, result: dict[str, Any]) -> dict[str, Any] | None:
    try:
        lat = float(result["lat"])
        lon = float(result["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (6.0 <= lat <= 38.0 and 68.0 <= lon <= 98.0):
        return None

    address = result.get("address") or {}
    name = (
        result.get("name")
        or address.get("city")
        or address.get("town")
        or address.get("village")
        or query.strip()
    )
    state = address.get("state") or ""
    district = (
        address.get("state_district")
        or address.get("district")
        or address.get("county")
        or address.get("city")
        or address.get("town")
        or address.get("village")
        or ""
    )
    if not state and result.get("addresstype") == "state":
        state = name
        district = name
    if not district:
        district = state or name

    normalized = normalize_text(query)
    return _place(
        place_id=f"place-{_slug(normalized)}",
        name=name,
        district=district,
        state=state,
        lat=lat,
        lon=lon,
        source="nominatim",
        aliases=[query.strip()],
    )


def _geocode_online(query: str) -> dict[str, Any] | None:
    global _last_geocode_at
    cleaned = query.strip()
    if not cleaned:
        return None
    cache_key = normalize_text(cleaned)
    with _geocode_lock:
        cache = _load_geocode_cache()
        if cache_key in cache:
            cached = cache[cache_key]
            return cached if cached else None

        wait = NOMINATIM_MIN_INTERVAL - (time.monotonic() - _last_geocode_at)
        if wait > 0:
            time.sleep(wait)
        _last_geocode_at = time.monotonic()

        search_query = cleaned if "india" in cleaned.lower() else f"{cleaned}, India"
        params = {
            "q": search_query,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 1,
            "countrycodes": "in",
            "accept-language": "en",
        }
        try:
            response = httpx.get(
                NOMINATIM_URL,
                params=params,
                headers={"User-Agent": NOMINATIM_USER_AGENT, "Accept": "application/json"},
                timeout=httpx.Timeout(8.0, connect=4.0),
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Nominatim lookup failed for %r: %s", cleaned, exc)
            return None

        if not isinstance(payload, list) or not payload:
            cache[cache_key] = None
            _save_geocode_cache(cache)
            return None
        place = _place_from_geocode(cleaned, payload[0])
        if place is not None:
            # Store only JSON-serializable fields (aliases included).
            cache[cache_key] = {
                key: place[key]
                for key in (
                    "id", "name", "name_hi", "name_mr", "district", "state",
                    "lat", "lon", "aliases", "source",
                )
            }
            _save_geocode_cache(cache)
        return place


def resolve_place(query: str, allow_online: bool = True) -> dict[str, Any] | None:
    """Resolve a village/town/district/state anywhere in India."""
    local = _local_place(query)
    if local is not None:
        return local
    if not allow_online:
        return None
    return _geocode_online(query)
