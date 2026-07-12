# OpenAI-compatible Edge-TTS REST API -- deployable standalone (e.g. Railway).
#
# This image only builds the `tts-api` service, but it copies in the shared
# Edge-TTS engine from `telegram-bot/tts` as-is (not duplicated/rewritten) so
# both the Telegram bot and this API keep using exactly the same generation
# code from the same repo.

FROM python:3.11-slim

# ffmpeg is required by the shared Edge-TTS pipeline (mp3 -> wav/ogg/opus).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Shared Edge-TTS engine used by both the Telegram bot and this API.
COPY telegram-bot/tts ./telegram-bot/tts

# The OpenAI-compatible API layer.
COPY tts-api ./tts-api
RUN pip install --no-cache-dir -r tts-api/requirements.txt

WORKDIR /app/tts-api

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
