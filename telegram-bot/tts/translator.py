"""
Text translation so the spoken output actually matches the language the
user picked -- not just an accent applied to the original words.

Uses Google Translate's free web endpoint (via `deep-translator`), same
"no API key needed" spirit as edge-tts.
"""

from __future__ import annotations

from . import utils

log = utils.get_logger()

# Our language names -> Google Translate language codes.
TRANSLATE_CODES: dict[str, str] = {
    "English": "en",
    "Hindi": "hi",
    "Urdu": "ur",
    "Arabic": "ar",
    "French": "fr",
    "Spanish": "es",
    "Russian": "ru",
    "Japanese": "ja",
    "Korean": "ko",
    "Chinese": "zh-CN",
    "German": "de",
    "Italian": "it",
    "Portuguese": "pt",
    "Turkish": "tr",
    "Indonesian": "id",
    "Vietnamese": "vi",
    "Thai": "th",
    "Bengali": "bn",
    "Tamil": "ta",
    "Telugu": "te",
    "Gujarati": "gu",
    "Marathi": "mr",
    "Malayalam": "ml",
    "Kannada": "kn",
}


def translate_text(text: str, target_language: str) -> str:
    """
    Translate `text` into `target_language` (auto-detecting the source
    language). Returns the original text unchanged if the target language
    is unknown or the translation service fails -- callers still get a
    voice note instead of a hard error.
    """
    target_code = TRANSLATE_CODES.get(target_language)
    if not target_code:
        return text

    try:
        from deep_translator import GoogleTranslator

        translated = GoogleTranslator(source="auto", target=target_code).translate(text)
        return translated or text
    except Exception as exc:  # translation is best-effort, never fatal
        log.warning("Translation to %s failed, using original text: %s", target_language, exc)
        return text
