"""Entry point for running the management API without Docker.

Usage:
    python -m telebotapi_server

This starts the FastAPI management server on port 8080.
If telegram-bot-api is installed locally, it is managed as a subprocess.
"""

from __future__ import annotations

import logging
import os
import sys

import uvicorn

from .config import load_config


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    cfg = load_config()
    port = int(cfg.get("mgmt_port", 8080))
    host = cfg.get("mgmt_host", "0.0.0.0")

    logging.info("Starting teleLocalBotapiServer management API on %s:%s", host, port)

    # If running natively, export the Bot API URL so the app knows
    os.environ.setdefault("BOT_API_URL", "")

    uvicorn.run(
        "telebotapi_server.app:app",
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )


if __name__ == "__main__":
    main()
