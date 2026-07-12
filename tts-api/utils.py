"""
API-layer helpers: structured logging and error-response formatting for the
OpenAI-compatible TTS API. This does not touch speech generation -- that
lives in generator.py, which wraps the shared engine in ../telegram-bot/tts.
"""

from __future__ import annotations

import logging
from typing import Optional

from fastapi import Request


def get_logger() -> logging.Logger:
    logger = logging.getLogger("tts_api")
    if logger.handlers:
        return logger  # already configured

    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    handler.setFormatter(fmt)
    logger.addHandler(handler)
    return logger


log = get_logger()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def log_request(request: Request, voice: str, characters: int, generation_time: float) -> None:
    log.info(
        "ip=%s ua=%s voice=%s chars=%d generation_time=%.2fs",
        client_ip(request),
        request.headers.get("user-agent", "unknown"),
        voice,
        characters,
        generation_time,
    )


def log_error(request: Optional[Request], message: str) -> None:
    if request is not None:
        log.error(
            "ip=%s ua=%s error=%s",
            client_ip(request),
            request.headers.get("user-agent", "unknown"),
            message,
        )
    else:
        log.error("error=%s", message)
