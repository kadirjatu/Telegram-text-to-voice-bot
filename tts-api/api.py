"""
OpenAI-compatible REST endpoints for the shared Edge-TTS engine.
"""

from __future__ import annotations

import time
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import StreamingResponse

import config
import generator
import voices as voice_catalogue
from models import (
    HealthResponse,
    ModelInfo,
    ModelsResponse,
    SpeechRequest,
    VoiceInfo,
    VoicesResponse,
)
from utils import log_error, log_request

router = APIRouter()

_MEDIA_TYPES = {
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "ogg": "audio/ogg",
    "opus": "audio/ogg",
}


async def require_api_key(authorization: Optional[str] = Header(default=None)) -> None:
    """OpenAI-style bearer auth: `Authorization: Bearer <API_KEY>`."""
    if not config.API_KEY:
        # Fail closed rather than silently allowing unauthenticated access to
        # a deployed service just because API_KEY wasn't configured.
        raise HTTPException(
            status_code=500,
            detail={
                "error": {
                    "message": "Server is missing API_KEY configuration.",
                    "type": "server_error",
                    "code": "missing_api_key",
                }
            },
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "message": "Missing or malformed Authorization header.",
                    "type": "invalid_request_error",
                    "code": "unauthorized",
                }
            },
        )

    token = authorization[len("Bearer "):].strip()
    if token != config.API_KEY:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "message": "Invalid API key.",
                    "type": "invalid_request_error",
                    "code": "unauthorized",
                }
            },
        )


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse()


@router.get("/v1/models", response_model=ModelsResponse, dependencies=[Depends(require_api_key)])
async def list_models() -> ModelsResponse:
    return ModelsResponse(data=[ModelInfo(id=config.DEFAULT_MODEL)])


@router.get("/v1/audio/voices", response_model=VoicesResponse, dependencies=[Depends(require_api_key)])
async def list_voices() -> VoicesResponse:
    raw = await voice_catalogue.list_voices()
    return VoicesResponse(data=[VoiceInfo(**v) for v in raw])


@router.post("/v1/audio/speech", dependencies=[Depends(require_api_key)])
async def create_speech(payload: SpeechRequest, request: Request) -> StreamingResponse:
    if payload.response_format not in config.SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": f"Unsupported response_format '{payload.response_format}'.",
                    "type": "invalid_request_error",
                    "code": "unsupported_response_format",
                }
            },
        )

    if not payload.input.strip():
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": "`input` text is required.",
                    "type": "invalid_request_error",
                    "code": "missing_text",
                }
            },
        )

    if not await voice_catalogue.is_valid_voice(payload.voice):
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "message": f"Unknown voice '{payload.voice}'.",
                    "type": "invalid_request_error",
                    "code": "invalid_voice",
                }
            },
        )

    start = time.monotonic()
    try:
        audio_path = await generator.synthesize(
            text=payload.input,
            voice=payload.voice,
            response_format=payload.response_format,
        )
    except generator.EmptyTextError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": {"message": str(exc), "type": "invalid_request_error", "code": "missing_text"}},
        ) from exc
    except generator.FFmpegMissingError as exc:
        log_error(request, str(exc))
        raise HTTPException(
            status_code=500,
            detail={"error": {"message": str(exc), "type": "server_error", "code": "ffmpeg_missing"}},
        ) from exc
    except generator.NetworkError as exc:
        log_error(request, str(exc))
        raise HTTPException(
            status_code=502,
            detail={"error": {"message": str(exc), "type": "server_error", "code": "edge_tts_network_error"}},
        ) from exc
    except generator.EdgeServiceError as exc:
        log_error(request, str(exc))
        raise HTTPException(
            status_code=502,
            detail={"error": {"message": str(exc), "type": "server_error", "code": "edge_tts_failure"}},
        ) from exc
    except generator.FileCreationError as exc:
        log_error(request, str(exc))
        raise HTTPException(
            status_code=500,
            detail={"error": {"message": str(exc), "type": "server_error", "code": "generation_failed"}},
        ) from exc
    except generator.TTSError as exc:
        log_error(request, str(exc))
        raise HTTPException(
            status_code=500,
            detail={"error": {"message": str(exc), "type": "server_error", "code": "tts_failure"}},
        ) from exc

    elapsed = time.monotonic() - start
    log_request(request, payload.voice, len(payload.input), elapsed)

    media_type = _MEDIA_TYPES[payload.response_format]

    async def _stream():
        try:
            with open(audio_path, "rb") as f:
                while True:
                    chunk = f.read(64 * 1024)
                    if not chunk:
                        break
                    yield chunk
        finally:
            audio_path.unlink(missing_ok=True)

    return StreamingResponse(_stream(), media_type=media_type)
