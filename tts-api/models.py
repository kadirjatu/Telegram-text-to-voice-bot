"""
Pydantic request/response schemas for the OpenAI-compatible TTS API.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

import config


class SpeechRequest(BaseModel):
    model: str = Field(default=config.DEFAULT_MODEL, description="Model identifier (OpenAI-compatible).")
    input: str = Field(..., min_length=1, description="Text to convert to speech.")
    voice: str = Field(..., description="Edge-TTS voice short name, e.g. en-US-AriaNeural.")
    response_format: Literal["mp3", "wav", "ogg", "opus"] = Field(
        default="opus", description="Audio container/codec of the response."
    )
    speed: Optional[float] = Field(
        default=None, ge=0.25, le=4.0, description="Optional playback speed multiplier (not used for generation, accepted for OpenAI compatibility)."
    )


class VoiceInfo(BaseModel):
    id: str
    name: str
    gender: str
    locale: str
    language: str


class VoicesResponse(BaseModel):
    object: Literal["list"] = "list"
    data: list[VoiceInfo]


class ModelInfo(BaseModel):
    id: str
    object: Literal["model"] = "model"


class ModelsResponse(BaseModel):
    object: Literal["list"] = "list"
    data: list[ModelInfo]


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class ErrorDetail(BaseModel):
    message: str
    type: str
    code: str


class ErrorResponse(BaseModel):
    error: ErrorDetail
