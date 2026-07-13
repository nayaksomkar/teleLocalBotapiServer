"""Server configuration — reads from environment variables with .env fallback."""

from __future__ import annotations

import os
from pathlib import Path


def load_config() -> dict[str, str | int | bool]:
    """Load config from environment (highest priority) then .env file."""
    env: dict[str, str] = dict(os.environ)

    dotenv_path = Path.cwd() / ".env"
    if dotenv_path.is_file():
        for line in dotenv_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[7:]
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip()
            if len(val) >= 2 and val[0] in "\"'" and val[-1] == val[0]:
                val = val[1:-1]
            env.setdefault(key, val)

    def get(name: str, default: str = "") -> str:
        return env.get(name, default)

    return {
        "api_id": int(get("TG_API_ID", "0")),
        "api_hash": get("TG_API_HASH", ""),
        "bot_token": get("TELEDUMP_BOT_TOKEN", ""),
        "bot_api_port": int(get("TG_PORT", "8081")),
        "mgmt_port": int(get("MGMT_PORT", "8080")),
        "local": get("TG_LOCAL", "true").lower() == "true",
        "bot_api_host": get("BOT_API_HOST", "127.0.0.1"),
        "bot_api_url": get("BOT_API_URL", ""),
    }
