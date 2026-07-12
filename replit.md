# Text-to-Voice Telegram Bot

A Telegram bot that converts text into natural-sounding voice messages using Microsoft Edge-TTS (free, no API key/Azure account needed).

## Run & Operate

- The bot runs via the `Telegram TTS Bot` workflow: `cd telegram-bot && python bot.py` (polling mode, no port needed)
- The Mini App's backend runs via the `API Server` workflow (`PORT=8080 pnpm --filter @workspace/api-server run dev`), serving `/api/*` on the repl's default domain/port — needed because this repo was git-imported without the usual artifact registration, so it's a plain workflow rather than a managed artifact service.
- Required secret: `TELEGRAM_BOT_TOKEN` — Telegram bot token from BotFather
- After a fresh git import/clone, run `pnpm install` at the repo root once before starting `API Server` — its `node_modules` aren't committed.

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

- `/tts` → prompts for text, or accepts it directly (`/tts <text>`), or converts a replied-to message. Every request then asks (inline buttons) which language and male/female voice to use before generating — nothing is silently defaulted.
- `/voice` → sets a saved default language/voice for reference via `/myvoice`; `/autodetect` re-enables automatic language detection as a one-tap option in the per-request picker.
- `/settings` → adjust speech rate, pitch, and volume; `/myvoice` shows current saved settings; `/cancel` stops an in-progress generation.
- `/app` → opens the Telegram Mini App (same feature, simple purple/pink web UI): type text, tap a language chip, tap Male/Female, get an audio player + download link. Single text request only (up to 5000 characters), no chunking, by design (kept simple).
- The Mini App also opens from the persistent Menu Button (the icon beside the message input's emoji/attachment icon), set once at bot startup via `set_chat_menu_button` — not just the inline "Open Mini App" button in chat.
- Every conversion (bot and mini app) first **translates** the text into the language the user picked (via `tts/translator.py`, Google Translate free endpoint through `deep-translator`), then speaks the translated text — so the output is always actually in the chosen language, not the original words read with that language's accent. Falls back to the original text if translation fails.
- Long text via the bot (>5000 characters) is automatically split into sequential voice messages; the mini app caps at 5000 characters per request.
- Works in private chats, groups, and supergroups.

## Mini App architecture

- Frontend: plain HTML/CSS/JS (no build step) at `artifacts/api-server/public/webapp/`, served by the existing API server at `/api/app/`.
- Backend: new routes in `artifacts/api-server/src/routes/miniApp.ts` (`GET /api/mini-app/languages`, `POST /api/mini-app/generate`).
- The Node routes never reimplement TTS — they shell out to `python -m tts.cli` (`telegram-bot/tts/cli.py`) via `artifacts/api-server/src/lib/pythonBridge.ts`, so the bot and the mini app always share one voice pipeline, cache, and language table.
- Both the bot and the mini app's backend start together under the existing "Project" run button (parallel workflows) — no separate command needed.

## User preferences

- User wants a brand-new Telegram bot (not an integration into a pre-existing one — none existed in this project).

## Gotchas

- This bot's Telegram account currently has group privacy mode ON (default for new bots), so in groups it only receives commands and replies to its own messages — the bare `/tts` → "send me the text" plain-text follow-up only works reliably in private chats or when the group disables privacy mode via BotFather (`/setprivacy`).
- Always restart the `Telegram TTS Bot` workflow after editing anything under `telegram-bot/`.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details (applies to `artifacts/` and `lib/`, not the Telegram bot).
