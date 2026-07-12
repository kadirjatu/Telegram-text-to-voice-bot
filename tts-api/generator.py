"""
Adapter around the Telegram bot's shared Edge-TTS engine
(../telegram-bot/tts/generator.py). This module does NOT reimplement speech
synthesis -- it calls the exact same Edge-TTS generation function the bot
uses for its voice notes, and only adds the extra output containers
(plain mp3, wav, plain ogg/vorbis) that this REST API needs on top of the
opus path the bot already produces.
"""

from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path

import config

# The shared engine package -- config.py wires up sys.path so this resolves
# to ../telegram-bot/tts, not a local copy.
from tts import generator as bot_generator  # noqa: E402

# Re-exported so callers here can catch the same error types the bot already
# defines, without importing the bot package directly.
TTSError = bot_generator.TTSError
EmptyTextError = bot_generator.EmptyTextError
EdgeServiceError = bot_generator.EdgeServiceError
NetworkError = bot_generator.NetworkError
FFmpegMissingError = bot_generator.FFmpegMissingError
FileCreationError = bot_generator.FileCreationError


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _new_temp_path(suffix: str) -> Path:
    return config.TEMP_DIR / f"{uuid.uuid4().hex}{suffix}"


async def _convert(mp3_path: Path, out_path: Path, response_format: str) -> None:
    """Convert the shared engine's mp3 output into the requested container."""
    if response_format == "mp3":
        shutil.copyfile(mp3_path, out_path)
        return

    if response_format == "opus":
        # Reuse the exact same mp3 -> OGG/Opus pipeline the bot uses for its
        # voice notes (same ffmpeg filter chain, same codec settings).
        await bot_generator._mp3_to_ogg_opus(mp3_path, out_path)
        return

    if not ffmpeg_available():
        raise FFmpegMissingError(
            "FFmpeg is not installed on the server, so this audio format can't be produced."
        )

    if response_format == "wav":
        args = ["ffmpeg", "-y", "-i", str(mp3_path), "-ar", "48000", "-ac", "1", str(out_path)]
    elif response_format == "ogg":
        args = ["ffmpeg", "-y", "-i", str(mp3_path), "-c:a", "libvorbis", "-ar", "48000", "-ac", "1", str(out_path)]
    else:
        raise ValueError(f"Unsupported response_format: {response_format}")

    process = await asyncio.create_subprocess_exec(
        *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    _, stderr = await process.communicate()
    if process.returncode != 0 or not out_path.exists():
        raise FileCreationError(
            f"FFmpeg failed to produce {response_format} audio: {stderr.decode(errors='ignore')[-300:]}"
        )


async def synthesize(*, text: str, voice: str, response_format: str = "opus") -> Path:
    """
    Generate speech for `text` using the shared Edge-TTS engine and return the
    path to a file in the requested `response_format`. Reuses the bot's own
    mp3 generation function (sentence-split + stitched, same as the bot's
    voice notes) -- it is not reimplemented here.
    """
    text = (text or "").strip()
    if not text:
        raise EmptyTextError("There is no text to convert.")

    bot_config = bot_generator.config
    rate = bot_config.DEFAULT_RATE
    pitch = bot_config.DEFAULT_PITCH
    volume = bot_config.DEFAULT_VOLUME

    mp3_path = _new_temp_path(".mp3")
    out_path = _new_temp_path(f".{response_format}")

    try:
        await bot_generator._text_to_mp3(text, voice, rate, pitch, volume, mp3_path)

        if not mp3_path.exists() or mp3_path.stat().st_size == 0:
            raise FileCreationError("The audio file could not be created.")

        await _convert(mp3_path, out_path, response_format)
        return out_path
    finally:
        mp3_path.unlink(missing_ok=True)
