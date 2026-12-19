"""Extract crop, quantity and village from free text in English, Hindi or Marathi."""

from __future__ import annotations

import difflib
import re
from typing import Any

from .data import (
    CROP_ALIASES,
    CROPS,
    UNIT_ALIASES,
    UNITS_TO_QUINTALS,
    VILLAGES,
)

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "half": 0.5, "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाच": 5,
    "दहा": 10, "दश": 10,
}

STOPWORDS = {
    "i", "we", "have", "has", "had", "want", "wants", "to", "sell", "selling",
    "my", "our", "the", "a", "an", "of", "is", "are", "with", "and", "please",
    "quintal", "quintals", "kg", "kgs", "kilo", "kilos", "kilogram", "kilograms",
    "ton", "tons", "tonne", "tonnes", "q", "qtl", "crop", "farm", "farmer",
    "from", "in", "at", "near", "village", "vill", "gaon", "mandi", "market",
    "price", "rate", "today", "best", "should", "where", "which", "can", "me",
    "मुझे", "मेरे", "पास", "है", "हैं", "में", "से", "को", "का", "की", "के",
    "बेचना", "बेचने", "विकायचे", "विक्री", "साठी", "आहे", "आहेत", "माझ्याकडे",
    "माझे", "येथे", "गाव", "गांव", "जवळ", "मंडी", "मंडई", "भाव", "दर",
    "क्विंटल", "किलो", "टन", "किलोग्राम", "किलोग्रॅम", "आणि", "कडे",
}

LOCATION_PATTERNS = [
    re.compile(r"(?:^|\s)(?:in|at|from|near|village|vill)\s+([a-zA-Z][a-zA-Z.]*(?:\s+[a-zA-Z][a-zA-Z.]*)?)", re.IGNORECASE),
    re.compile(r"(?:में|से|येथे|गाव|गांव|जवळ)\s+([\u0900-\u097F]+(?:\s+[\u0900-\u097F]+)?)"),
]


def normalize_text(text: str) -> str:
    text = (text or "").translate(DEVANAGARI_DIGITS).translate(ARABIC_INDIC_DIGITS)
    text = text.replace("’", "'").replace("‘", "'").lower()
    return re.sub(r"\s+", " ", text).strip()


def _alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias.lower())
    if re.search(r"[\u0900-\u097F]", alias):
        return re.compile(escaped)
    return re.compile(rf"(?<![a-z]){escaped}(?![a-z])")


def _find_alias(text: str, alias: str) -> int:
    match = _alias_pattern(alias).search(text)
    return match.start() if match else -1


def find_crop(text: str) -> tuple[str | None, str | None]:
    best: tuple[int, int, str, str] | None = None
    for crop, aliases in CROP_ALIASES.items():
        for alias in aliases:
            pos = _find_alias(text, alias)
            if pos < 0:
                continue
            candidate = (pos, -len(alias), crop, alias)
            if best is None or candidate < best:
                best = candidate
    if best is None:
        return None, None
    return best[2], best[3]


def _tokenize_unit(token: str) -> str:
    return token.strip(".,!?;:()[]\"'").lower()


def find_quantity(text: str) -> tuple[float | None, float | None, str | None]:
    """Return (quintals, original_number, unit)."""
    unit_lookup: dict[str, str] = {}
    for unit, aliases in UNIT_ALIASES.items():
        for alias in aliases:
            unit_lookup[alias.lower()] = unit

    # Numeric quantities first: "2 quintal", "500 kg", "1.5 टन".
    pattern = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*([a-zA-Z\u0900-\u097F]+)?")
    numeric_matches = list(pattern.finditer(text))
    fallback_number: float | None = None

    for match in numeric_matches:
        number = float(match.group(1))
        raw_unit = match.group(2)
        if raw_unit:
            unit = unit_lookup.get(_tokenize_unit(raw_unit))
            if unit:
                return round(number * UNITS_TO_QUINTALS[unit], 4), number, unit
        if fallback_number is None and number > 0:
            fallback_number = number

    # Spelled-out small quantities: "two quintal", "दो क्विंटल".
    for word, value in WORD_NUMBERS.items():
        if _find_alias(text, word) >= 0:
            return round(value, 4), float(value), "quintal"

    # A bare number next to the crop is treated as quintals.
    if fallback_number is not None:
        return round(fallback_number, 4), fallback_number, "quintal"
    return None, None, None


def _match_village_in_text(text: str) -> dict[str, Any] | None:
    matches: list[tuple[int, int, dict[str, Any], str]] = []
    for village in VILLAGES:
        aliases = [village["name"], village["name_hi"], village["name_mr"], *village.get("aliases", [])]
        for alias in aliases:
            pos = _find_alias(text, alias)
            if pos >= 0:
                matches.append((pos, -len(alias), village, alias))
    if not matches:
        return None
    matches.sort(key=lambda m: (m[0], m[1]))
    chosen = matches[0]
    return {"village": chosen[2], "alias": chosen[3]}


def _fuzzy_village(candidate: str) -> dict[str, Any] | None:
    if not candidate:
        return None
    alias_to_village: dict[str, dict[str, Any]] = {}
    for village in VILLAGES:
        for alias in [village["name"], village["name_hi"], village["name_mr"], *village.get("aliases", [])]:
            alias_to_village[alias.lower()] = village
    close = difflib.get_close_matches(candidate.lower(), list(alias_to_village), n=1, cutoff=0.78)
    if close:
        return alias_to_village[close[0]]
    return None


def _candidate_after_preposition(text: str) -> str | None:
    for pattern in LOCATION_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        candidate = match.group(1).strip()
        words = candidate.split()
        # Keep only the first word if the second is a filler word or another field.
        keep: list[str] = []
        for word in words:
            clean = word.strip(".,!?;:()[]\"'")
            if clean in STOPWORDS:
                break
            keep.append(clean)
        if keep:
            return " ".join(keep)
    return None


def _candidate_from_leftovers(text: str, crop_alias: str | None) -> str | None:
    cleaned = text
    if crop_alias:
        cleaned = _alias_pattern(crop_alias).sub(" ", cleaned)
    # Remove quantity tokens.
    cleaned = re.sub(r"(?<![\d.])\d+(?:\.\d+)?\s*[a-zA-Z\u0900-\u097F]*", " ", cleaned)
    cleaned = re.sub(r"[.,!?;:()\[\]\"']", " ", cleaned)
    tokens = [t for t in cleaned.split() if t and t not in STOPWORDS]
    if not tokens:
        return None
    # Try 2-word and 1-word candidates left-to-right.
    for size in (2, 1):
        for idx in range(0, len(tokens) - size + 1):
            candidate = " ".join(tokens[idx: idx + size])
            if _fuzzy_village(candidate):
                return candidate
    return tokens[0]


def parse_text(raw_text: str) -> dict[str, Any]:
    text = normalize_text(raw_text)
    crop, crop_alias = find_crop(text)
    quantity_quintals, quantity_original, unit = find_quantity(text)

    village_match = _match_village_in_text(text)
    village_resolved = False
    matched_village: dict[str, Any] | None = None
    raw_village: str | None = None

    if village_match:
        matched_village = village_match["village"]
        raw_village = village_match["alias"]
        village_resolved = True
    else:
        candidate = _candidate_after_preposition(text) or _candidate_from_leftovers(text, crop_alias)
        if candidate:
            raw_village = candidate
            matched_village = _fuzzy_village(candidate)
            village_resolved = matched_village is not None

    village_name = matched_village["name"] if matched_village else raw_village

    missing: list[str] = []
    if crop is None:
        missing.append("crop")
    if quantity_quintals is None or quantity_quintals <= 0:
        missing.append("quantity")
    if not village_name:
        missing.append("village")

    return {
        "crop": crop,
        "quantity_quintals": quantity_quintals,
        "quantity_original": quantity_original,
        "unit": unit,
        "village": village_name,
        "village_raw": raw_village,
        "village_resolved": village_resolved,
        "matched_village": (
            {
                "id": matched_village["id"],
                "name": matched_village["name"],
                "district": matched_village["district"],
            }
            if matched_village
            else None
        ),
        "missing": missing,
        "normalized_text": text,
        "crop_label": CROPS[crop]["en"] if crop else None,
    }
