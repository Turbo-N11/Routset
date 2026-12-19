from __future__ import annotations

import os
from pathlib import Path

import logging

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import prices
from .advisor import build_advice, local_date_label
from .data import (
    CROPS,
    DEFAULT_TRANSPORT_RATE,
    LANGUAGE_CODES,
    MANDIS,
    VILLAGES,
)
from .parser import parse_text
from .schemas import AdviseRequest, ParseRequest, SpeechRequest
from .speech import SpeechUnavailable, synthesize_speech

logger = logging.getLogger(__name__)

prices.init_prices()

app = FastAPI(
    title="Routset API",
    description="Voice-first mandi advisor: rank mandis by take-home money, not listed price.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "routset"}


@app.get("/api/meta")
def meta() -> dict:
    snapshot = prices.get_snapshot()
    active_mandi_ids: set[str] = set()
    for crop_prices in snapshot["prices"].values():
        active_mandi_ids.update(crop_prices)
    snapshot_mandis = snapshot.get("mandis") or {m["id"]: m for m in MANDIS}
    active_mandis = [
        mandi for mandi_id, mandi in snapshot_mandis.items() if mandi_id in active_mandi_ids
    ] or list(snapshot_mandis.values())
    return {
        "crops": {
            crop: {
                "en": info["en"],
                "hi": info["hi"],
                "mr": info["mr"],
                "color": info["color"],
            }
            for crop, info in CROPS.items()
        },
        "languages": [
            {"code": code, "speech_code": speech_code}
            for code, speech_code in LANGUAGE_CODES.items()
        ],
        "villages": [
            {
                "id": village["id"],
                "name": village["name"],
                "name_hi": village["name_hi"],
                "name_mr": village["name_mr"],
                "district": village["district"],
            }
            for village in VILLAGES
        ],
        "mandi_count": len(active_mandis),
        "mandis": [
            {
                "id": mandi["id"],
                "name": mandi["name"],
                "name_hi": mandi.get("name_hi", mandi["name"]),
                "name_mr": mandi.get("name_mr", mandi["name"]),
                "district": mandi.get("district", ""),
                "state": mandi.get("state", "Maharashtra"),
            }
            for mandi in active_mandis
        ],
        "coverage": "India" if snapshot.get("scope") == "india" else "Maharashtra",
        "defaults": {
            "transport_rate": DEFAULT_TRANSPORT_RATE,
            "quantity_unit": "quintal",
        },
        "price_date": snapshot["price_date"],
        "price_date_label": local_date_label("en", snapshot["price_date"]),
        "data_source": snapshot["data_source"],
        "live": bool(snapshot.get("live")),
        "fetched_at": snapshot.get("fetched_at"),
    }


@app.post("/api/prices/refresh")
def refresh_prices() -> dict:
    if not os.getenv("DATA_GOV_API_KEY", "").strip():
        raise HTTPException(
            status_code=400,
            detail="DATA_GOV_API_KEY is not set. Add it to the environment and restart Routset.",
        )
    snapshot = prices.init_prices(force=True)
    return {
        "live": bool(snapshot.get("live")),
        "price_date": snapshot["price_date"],
        "data_source": snapshot["data_source"],
        "fetched_at": snapshot.get("fetched_at"),
        "fallback_reason": snapshot.get("fallback_reason"),
    }


@app.post("/api/parse")
def parse(request: ParseRequest) -> dict:
    parsed = parse_text(request.text)
    parsed.pop("normalized_text", None)
    return parsed


@app.post("/api/advise")
def advise(request: AdviseRequest):
    payload, status = build_advice(
        crop=request.crop,
        quantity_quintals=request.quantity_quintals,
        village_query=request.village,
        transport_rate=request.transport_rate,
        language=request.language,
    )
    if status != 200:
        raise HTTPException(status_code=status, detail=payload)
    return payload


@app.post("/api/speech")
def speech(request: SpeechRequest):
    try:
        audio = synthesize_speech(request.text, request.language)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SpeechUnavailable as exc:
        logger.warning("Speech synthesis unavailable: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="Speech audio is not available on this server; trying browser speech.",
        ) from exc
    return Response(
        content=audio,
        media_type="audio/wav",
        headers={"Cache-Control": "private, max-age=3600"},
    )


# Serve the built React app in production/single-process mode.
frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    @app.get("/")
    def dev_root() -> JSONResponse:
        return JSONResponse(
            {
                "message": "Routset API is running. Start the frontend with `npm run dev` in frontend/.",
                "docs": "/docs",
            }
        )
