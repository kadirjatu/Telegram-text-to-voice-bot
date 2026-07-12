"""
Configuration for the OpenAI-compatible Edge-TTS REST API.

This service is a REST API layer that sits on top of the existing Telegram
bot's Edge-TTS engine at ../telegram-bot/tts -- it does not reimplement
speech generation. This module also wires up the Python import path so the
shared `tts` package (owned by the Telegram bot) can be imported from here
without copying or duplicating any of its code.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Make the Telegram bot's shared `tts` package importable from this service.
# tts-api/ and telegram-bot/ are sibling directories (in Docker they are
# copied to sibling directories too -- see the root Dockerfile).
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
TELEGRAM_BOT_DIR = PROJECT_ROOT / "telegram-bot"

if str(TELEGRAM_BOT_DIR) not in sys.path:
    sys.path.insert(0, str(TELEGRAM_BOT_DIR))

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
HOST: str = os.environ.get("HOST", "0.0.0.0")
PORT: int = int(os.environ.get("PORT", "8000"))

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
# Named TTS_API_KEY (not the generic API_KEY) so it never collides with an
# unrelated API_KEY env var used by another bot/app sharing this environment.
API_KEY: str = (os.environ.get("TTS_API_KEY") or "").strip()

# ---------------------------------------------------------------------------
# TTS defaults
# ---------------------------------------------------------------------------
DEFAULT_MODEL: str = os.environ.get("DEFAULT_MODEL", "edge-tts")

# ---------------------------------------------------------------------------
# Scratch directory for generated audio files before they're streamed back.
# ---------------------------------------------------------------------------
_temp_dir_setting = os.environ.get("TEMP_DIR", "temp")
TEMP_DIR: Path = Path(_temp_dir_setting)
if not TEMP_DIR.is_absolute():
    TEMP_DIR = BASE_DIR / TEMP_DIR
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Response formats
# ---------------------------------------------------------------------------
SUPPORTED_FORMATS: tuple[str, ...] = ("mp3", "wav", "ogg", "opus")
DEFAULT_RESPONSE_FORMAT: str = "opus"
