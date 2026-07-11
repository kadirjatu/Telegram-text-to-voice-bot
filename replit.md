# Text-to-Voice Telegram Bot

A Telegram bot that converts text into natural-sounding voice messages using Microsoft Edge-TTS (free, no API key/Azure account needed).

## Run & Operate

- The bot runs via the `Telegram TTS Bot` workflow: `cd telegram-bot && python bot.py` (polling mode, no port needed)
- Required secret: `TELEGRAM_BOT_TOKEN` — Telegram bot token from BotFather
- This project also ships the standard pnpm-workspace artifacts (`artifacts/api-server`, `artifacts/mockup-sandbox`) that came with the template, but the bot itself is a standalone Python app and does not use them.

## Stack

- Python 3.11, `python-telegram-bot` (async, polling)
- `edge-tts` for speech synthesis (24 languages, male/female neural voices)
- `ffmpeg` to convert MP3 → OGG/Opus for Telegram voice messages
- `langdetect` for automatic language detection
- Managed with `uv`/`pyproject.toml` at the repo root (not part of the pnpm workspace)

## Where things live

- `telegram-bot/bot.py` — entrypoint, registers `/start`, `/help`, and the TTS feature
- `telegram-bot/tts/config.py` — limits, defaults, directories
- `telegram-bot/tts/voices.py` — language → voice map, auto-detect, `get_available_voices()`
- `telegram-bot/tts/generator.py` — Edge-TTS → MP3 → ffmpeg → OGG/Opus, caching, cancellation
- `telegram-bot/tts/handlers.py` — `/tts`, `/voice`, `/settings`, `/myvoice`, `/autodetect`, `/cancel`
- `telegram-bot/tts/utils.py` — filename safety, chunking, temp-file retention, JSON prefs store, logging
- `telegram-bot/data/` — runtime-only: cache, temp scratch files, logs, user prefs (gitignored)

## Architecture decisions

- Built as a standalone Python service outside the pnpm/artifact system (no matching artifact type exists for a polling Telegram bot); registered as a plain workflow instead.
- User voice/language/rate/pitch/volume preferences persist in a small JSON file (`telegram-bot/data/user_prefs.json`), not the project database — no DB was needed for this feature.
- Generated voice notes are cached by a hash of (text, voice, rate, pitch, volume) so repeat requests are instant; temp scratch files are capped at 2 and pruned automatically.
- Punjabi was requested but Microsoft Edge TTS has no Punjabi neural voice today — the bot says so explicitly in the `/voice` menu instead of silently substituting another language.

## Product

- `/tts` → prompts for text, or accepts it directly (`/tts <text>`), or converts a replied-to message — then sends back a Telegram voice message.
- `/voice` → pick a language and male/female voice from 24 languages; `/autodetect` re-enables automatic language detection from the text.
- `/settings` → adjust speech rate, pitch, and volume; `/myvoice` shows current settings; `/cancel` stops an in-progress generation.
- Long text (>5000 characters) is automatically split into sequential voice messages.
- Works in private chats, groups, and supergroups.

## User preferences

- User wants a brand-new Telegram bot (not an integration into a pre-existing one — none existed in this project).

## Gotchas

- This bot's Telegram account currently has group privacy mode ON (default for new bots), so in groups it only receives commands and replies to its own messages — the bare `/tts` → "send me the text" plain-text follow-up only works reliably in private chats or when the group disables privacy mode via BotFather (`/setprivacy`).
- Always restart the `Telegram TTS Bot` workflow after editing anything under `telegram-bot/`.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details (applies to `artifacts/` and `lib/`, not the Telegram bot).
