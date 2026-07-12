"""
Adapter around the Telegram bot's shared voice catalogue
(../telegram-bot/tts/voices.py). Formats the same Edge-TTS voice list for
the OpenAI-compatible /v1/audio/voices endpoint -- the underlying voice list
call (`edge_tts.list_voices()` via the shared `tts.voices` module) is not
duplicated here.
"""

from __future__ import annotations

import re

from tts import voices as bot_voices

_FRIENDLY_NAME_RE = re.compile(r"^Microsoft\s+(?P<name>\S+)\s+Online.*?-\s*(?P<language>.+?)\s*\(")


def _parse_friendly_name(friendly_name: str, short_name: str) -> tuple[str, str]:
    """Best-effort (display name, language) extraction from edge-tts's FriendlyName."""
    match = _FRIENDLY_NAME_RE.match(friendly_name or "")
    if match:
        return match.group("name"), match.group("language")

    # Fallback derived straight from the short name, e.g. "en-US-AriaNeural" -> ("Aria", "en").
    tail = short_name.split("-")[-1]
    name = tail[: -len("Neural")] if tail.endswith("Neural") else tail
    return name, short_name.split("-")[0]


async def list_voices() -> list[dict]:
    """All Edge-TTS voices, reshaped into the OpenAI-compatible voice schema."""
    raw_voices = await bot_voices.get_available_voices()
    result: list[dict] = []
    for v in raw_voices:
        name, language = _parse_friendly_name(v.get("FriendlyName", ""), v["ShortName"])
        result.append(
            {
                "id": v["ShortName"],
                "name": name,
                "gender": v.get("Gender", "Unknown"),
                "locale": v.get("Locale", ""),
                "language": language,
            }
        )
    return result


async def is_valid_voice(voice_id: str) -> bool:
    """True if `voice_id` is a real Edge-TTS short voice name."""
    raw_voices = await bot_voices.get_available_voices()
    return any(v["ShortName"] == voice_id for v in raw_voices)
