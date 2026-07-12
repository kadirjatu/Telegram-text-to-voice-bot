"""
FastAPI application entrypoint for the OpenAI-compatible Edge-TTS REST API.

Run with:
    uvicorn app:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import api
import config
from utils import log_error

app = FastAPI(
    title="Edge-TTS OpenAI-Compatible API",
    description=(
        "OpenAI-compatible text-to-speech REST API backed by the same "
        "Edge-TTS engine used by the Telegram bot in this project."
    ),
    version="1.0.0",
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        content = exc.detail
    else:
        content = {
            "error": {
                "message": str(exc.detail),
                "type": "invalid_request_error",
                "code": "http_error",
            }
        }
    return JSONResponse(status_code=exc.status_code, content=content)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    log_error(request, f"validation_error:{exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "message": "Invalid request body.",
                "type": "invalid_request_error",
                "code": "validation_error",
                "details": exc.errors(),
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    log_error(request, f"unhandled_exception:{exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "message": "Internal server error.",
                "type": "server_error",
                "code": "internal_error",
            }
        },
    )


app.include_router(api.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host=config.HOST, port=config.PORT, reload=False)
