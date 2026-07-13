"""FastAPI management application for the local Telegram Bot API server.

Provides health checks, status, config, and a /api/discover endpoint
for consumers like TeleDumpMaster.

Works in two modes:
  - Docker:  management API talks to bot-api container via BOT_API_URL
  - Native:  management API manages telegram-bot-api as a subprocess
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException

from .config import load_config
from .manager import BotApiManager
from .models import ConfigUpdate, DiscoverResponse, HealthResponse, StatusResponse

logger = logging.getLogger("telebotapi_server")

# ── Globals set during lifespan ──────────────────────────────────────────
config: dict = {}
manager: BotApiManager | None = None
http_client: httpx.Client | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global config, manager, http_client
    config = load_config()
    http_client = httpx.Client(timeout=10.0)

    # Determine Bot API URL
    bot_api_url: str = config.get("bot_api_url", "")  # type: ignore[assignment]

    if not bot_api_url:
        # Non-Docker mode — manage bot-api as a subprocess
        manager = BotApiManager(
            api_id=config["api_id"],  # type: ignore[arg-type]
            api_hash=config["api_hash"],  # type: ignore[arg-type]
            port=config["bot_api_port"],  # type: ignore[arg-type]
            local=config["local"],  # type: ignore[arg-type]
        )
        err = manager.start()
        if err:
            logger.warning("Bot API manager: %s", err)
        bot_api_url = manager.api_base if manager.is_running else "http://127.0.0.1:8081"
    else:
        logger.info("Using external Bot API at %s", bot_api_url)

    app.state.bot_api_url = bot_api_url
    app.state.manager = manager
    app.state.http_client = http_client

    yield

    if manager:
        manager.stop()
    if http_client:
        http_client.close()


app = FastAPI(
    title="teleLocalBotapiServer Management API",
    version="1.0.0",
    description="REST API for managing a local Telegram Bot API server. "
    "Consumed by TeleDumpMaster and other bots to discover and configure the local server.",
    lifespan=lifespan,
)


# ── Helpers ────────────────────────────────────────────────────────────────

def _bot_api_ok() -> tuple[bool, str]:
    url = app.state.bot_api_url
    try:
        r = app.state.http_client.get(f"{url}/getMe", timeout=5)
        if r.status_code == 200:
            return True, "ok"
        return False, f"HTTP {r.status_code}"
    except httpx.RequestError as e:
        return False, f"unreachable ({e})"


# ── Routes ─────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health():
    ok, status = _bot_api_ok()
    return HealthResponse(
        status="ok" if ok else "degraded",
        bot_api=status,
        management_api="running",
    )


@app.get("/api/status", response_model=StatusResponse)
async def api_status():
    running, _ = _bot_api_ok()
    return StatusResponse(
        running=running,
        api_base=app.state.bot_api_url,
    )


@app.get("/api/config")
async def get_config():
    return {
        "api_base": app.state.bot_api_url,
        "bot_api_port": config.get("bot_api_port", 8081),
        "local": config.get("local", True),
        "mode": "native" if manager else "docker",
    }


@app.get("/api/discover", response_model=DiscoverResponse)
async def discover():
    """Discovery endpoint for TeleDumpMaster and other consumers."""
    ok, _ = _bot_api_ok()
    if not ok:
        raise HTTPException(status_code=503, detail="Bot API server is not running")
    return DiscoverResponse(
        api_base=app.state.bot_api_url,
        status="available",
    )


@app.post("/api/restart")
async def restart_bot_api():
    """Restart the Bot API process (non-Docker mode only)."""
    m = app.state.manager
    if m is None:
        raise HTTPException(status_code=400, detail="Not available in Docker mode — use `docker compose restart`")
    err = m.restart()
    if err:
        raise HTTPException(status_code=500, detail=err)
    return {"status": "restarted", "api_base": app.state.bot_api_url}
