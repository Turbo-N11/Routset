from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


Language = Literal["en", "hi", "mr"]
Crop = Literal["tomato", "onion", "potato"]


class ParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    language: Language = "en"


class AdviseRequest(BaseModel):
    crop: Crop
    quantity_quintals: float = Field(gt=0, le=10000)
    village: str = Field(min_length=1, max_length=120)
    transport_rate: float | None = Field(default=None, ge=0, le=50)
    language: Language = "en"


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: Language = "en"
