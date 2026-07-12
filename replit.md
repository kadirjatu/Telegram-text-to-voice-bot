# Text-to-Voice Telegram Bot

A Telegram bot that converts text into natural-sounding voice messages using Microsoft Edge-TTS (free, no API key/Azure account needed).

## Run & Operate

- The bot runs via the `Telegram TTS Bot` workflow: `cd telegram-bot && python bot.py` (polling mode, no port needed)
- The Mini App's backend runs via the `API Server` workflow (`PORT=8080 pnpm --filter @workspace/api-server run dev`), serving `/api/*` on the repl's default domain/port — needed because this repo was git-imported without the usual artifact registration, so it's a plain workflow rather than a managed artifact service.
- The OpenAI-compatible TTS REST API runs via the `TTS OpenAI API` workflow: `cd tts-api && python app.py` (port 8000, matches Railway's expected `uvicorn app:app` command).
- Required secrets: `TELEGRAM_BOT_TOKEN` (Telegram bot token from BotFather), `TTS_API_KEY` (bearer token clients must send to `tts-api`; deliberately not named the generic `API_KEY` so it can't collide with an unrelated `API_KEY` used by another bot/app in the same environment).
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

## OpenAI-compatible TTS REST API (`tts-api/`)

A standalone FastAPI service that exposes the same Edge-TTS engine over an OpenAI-compatible REST API, so any OpenAI-TTS-shaped client (or the bot itself, in the future, via `TTS_BASE_URL`/`TTS_API_KEY`/`TTS_MODEL`) can use it without a Telegram context. Built alongside the existing bot without touching any of its working code.

- `tts-api/app.py` — FastAPI app, global exception handlers (always returns `{"error": {...}}` JSON, never a raw traceback), mounts `api.py`'s router. Entry point: `uvicorn app:app` (or `python app.py`).
- `tts-api/api.py` — routes: `GET /health`, `GET /v1/models`, `GET /v1/audio/voices`, `POST /v1/audio/speech`. Bearer-auth via `Authorization: Bearer <TTS_API_KEY>` on every route except `/health`; fails closed (500) if `TTS_API_KEY` isn't configured at all, 401 if missing/wrong.
- `tts-api/generator.py` — thin adapter: calls the shared engine's own `_text_to_mp3` (same sentence-split + stitched pauses as the bot's voice notes) to get an mp3, then converts to the requested `response_format` (`mp3`, `wav`, `ogg`, `opus`); for `opus` it reuses the bot's own `_mp3_to_ogg_opus` ffmpeg pipeline byte-for-byte. **No TTS generation logic is duplicated** — only format conversion for formats the bot didn't need.
- `tts-api/voices.py` — adapter that reshapes the shared `tts.voices.get_available_voices()` (edge-tts's live catalogue, 322 voices) into the OpenAI-style `{id, name, gender, locale, language}` shape; does not maintain a second voice list.
- `tts-api/models.py` / `tts-api/config.py` / `tts-api/utils.py` — Pydantic schemas, env-based settings (`HOST`, `PORT`, `API_KEY`, `DEFAULT_MODEL`, `TEMP_DIR`), and API-layer logging/error helpers respectively.
- **Sharing mechanism:** `tts-api/config.py` inserts `../telegram-bot` onto `sys.path` at import time, so `tts-api/generator.py` and `tts-api/voices.py` do `from tts import generator as bot_generator` / `from tts import voices as bot_voices` directly against the bot's real package — same process-local Python import, not a subprocess/CLI bridge (that pattern is reserved for the Node mini-app, which can't import Python directly).
- Runs on Replit via the `TTS OpenAI API` workflow (port 8000). Swagger docs at `/docs`.
- Deploy standalone to Railway (or any Docker host) with the root `Dockerfile` — it copies `telegram-bot/tts` (the shared engine) and `tts-api/` into the image, installs `tts-api/requirements.txt`, and runs `uvicorn app:app --host 0.0.0.0 --port 8000`. Configure `TTS_API_KEY` (and optionally `DEFAULT_MODEL`) as env vars on Railway; see `tts-api/.env.example`.

## User preferences

- User wants a brand-new Telegram bot (not an integration into a pre-existing one — none existed in this project).

## Gotchas

- This bot's Telegram account currently has group privacy mode ON (default for new bots), so in groups it only receives commands and replies to its own messages — the bare `/tts` → "send me the text" plain-text follow-up only works reliably in private chats or when the group disables privacy mode via BotFather (`/setprivacy`).
- Always restart the `Telegram TTS Bot` workflow after editing anything under `telegram-bot/`.

## Pointers

- See the `pnpm-workspace` skill for workspace structure, TypeScript setup, and package details (applies to `artifacts/` and `lib/`, not the Telegram bot).
