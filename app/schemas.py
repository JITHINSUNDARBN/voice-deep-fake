from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


Language = Literal["ta", "en", "hi", "ml", "te"]


class DetectRequest(BaseModel):
    audio_base64: str = Field(
        ...,
        description="Base64-encoded MP3 bytes. Use standard base64 (not data: URLs).",
        min_length=32,
        max_length=10_000_000,
    )
    language: Optional[Language] = Field(
        default=None, description="Optional language hint: ta/en/hi/ml/te."
    )


class DetectResponse(BaseModel):
    label: Literal["human", "ai_generated"]
    score: float = Field(..., ge=0.0, le=1.0, description="Confidence for `label`.")
    bonafide_score: float = Field(..., ge=0.0, le=1.0)
    spoof_score: float = Field(..., ge=0.0, le=1.0)
    model_id: str


class HealthResponse(BaseModel):
    status: Literal["ok"]

