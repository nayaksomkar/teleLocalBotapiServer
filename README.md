# teleLocalBotapiServer

Runs the **official** [Telegram Bot API server](https://github.com/tdlib/telegram-bot-api) locally instead of using Telegram's cloud at `api.telegram.org` — unlocking uploads up to **2000 MB** (cloud limits to **50 MB**).

This is **not** a reimplementation. It wraps the official `telegram-bot-api` binary published by Telegram. Includes a management REST API for health checks, config, and auto-discovery.

## Why not just use api.telegram.org?

| | Official API | This server |
|---|---|---|
| Max upload | 50 MB | 2000 MB |
| Latency | Internet-dependent | Local (no network hop) |
| Rate limits | Shared global limits | None (your own server) |
| Privacy | Files go through Telegram's cloud | Stays on your machine |

## Prerequisites

You need two things to run this:

### 1. API credentials

Get your **api_id** and **api_hash** from Telegram:

1. Go to https://my.telegram.org/apps and log in
   *(if blocked in your region, use a VPN or switch DNS to `1.1.1.1`)*
2. Fill in the form (any App title, Short name, Platform) and click **Create application**
3. Copy the **api_id** (number) and **api_hash** (hex string)

### 2. Bot token

Talk to [@BotFather](https://t.me/botfather) on Telegram:
- Send `/newbot`, pick a name and username
- BotFather gives you a token like `1234567890:ABCdefGHIjklmNOPqrstUVwxyz`

This token is used in API calls — **not** in this project's config. You pass it to the local Bot API just like you would with `api.telegram.org`.

---

## Quick start (Docker)

```bash
cp .env.example .env          # edit: fill in TG_API_ID and TG_API_HASH
docker compose up -d
```

| Service | URL | Purpose |
|---------|-----|---------|
| Bot API | `http://localhost:8081` | Telegram Bot API endpoint |
| Management API | `http://localhost:8080` | Health, config, auto-discovery |

## Quick start (without Docker)

**Requirements:** Python 3.11+, `uv` ([install](https://docs.astral.sh/uv/#installation)), and `telegram-bot-api` [binary](https://github.com/tdlib/telegram-bot-api#installation).

```bash
cp .env.example .env          # edit: fill in TG_API_ID and TG_API_HASH
./run.sh                       # uv sync + start
```

The management API auto-detects the `telegram-bot-api` binary and manages it as a subprocess.

Or manually step by step:

```bash
uv sync
cp .env.example .env
uv run python -m telebotapi_server
```

---

## How to use

Once the server is running, use it **exactly** like `api.telegram.org` — just change the base URL:

### Instead of:
```
https://api.telegram.org/bot<token>/sendMessage
```

### Use:
```
http://localhost:8081/bot<token>/sendMessage
```

### Examples

**Send a message:**
```bash
curl -X POST http://localhost:8081/bot<token>/sendMessage \
  -d "chat_id=<chat_id>" \
  -d "text=Hello from local Bot API!"
```

**Upload a large file (up to 2000 MB):**
```bash
curl -F chat_id=<chat_id> \
  -F document=@/path/to/large_file.mp4 \
  http://localhost:8081/bot<token>/sendDocument
```

**Set webhook:**
```bash
curl -X POST http://localhost:8081/bot<token>/setWebhook \
  -d "url=https://your-server.com/webhook"
```

**In Python (using python-telegram-bot):**
```python
from telegram import Bot

bot = Bot(token="<token>", base_url="http://localhost:8081/bot")

async def main():
    await bot.send_message(chat_id=123, text="Hello!")
```

**In Python (using httpx directly):**
```python
import httpx

token = "<token>"
r = httpx.post(
    f"http://localhost:8081/bot{token}/sendMessage",
    json={"chat_id": 123, "text": "Hello!"},
)
```

All Bot API methods work identically — just swap the base URL.

---

## Management API

Base URL: `http://localhost:8080`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check for both services |
| `/api/status` | GET | Bot API server running status |
| `/api/config` | GET | Current server configuration |
| `/api/discover` | GET | Auto-discovery for consumers |
| `/api/restart` | POST | Restart the Bot API process (native mode only) |

```bash
curl http://localhost:8080/api/discover
{"api_base":"http://localhost:8081","status":"available","max_file_size_mb":2000}
```

---

## Client library

```python
from telebotapi_server.client import discover_local_server, get_api_base

info = discover_local_server()
# {"api_base": "http://127.0.0.1:8081", "status": "available", "max_file_size_mb": 2000}

url = get_api_base()
# "http://127.0.0.1:8081"
```

---

## Architecture

```
                    docker-compose
  ┌───────────────────┐    ┌──────────────────────┐
  │   Bot API Server   │    │   Management API     │
  │  (port 8081)       │◄───│  (port 8080)         │
  │  telegram-bot-api  │    │  FastAPI + uvicorn   │
  └────────┬──────────┘    └──────────┬───────────┘
           │                          │
           ▼                          ▼
    /data (volume)            Config from .env
```

Without Docker, the management API starts `telegram-bot-api` as a managed subprocess.

---

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TG_API_ID` | ✅ | — | From https://my.telegram.org |
| `TG_API_HASH` | ✅ | — | From https://my.telegram.org |
| `TG_PORT` | ❌ | `8081` | Bot API server port |
| `MGMT_PORT` | ❌ | `8080` | Management API port |
| `TG_LOCAL` | ❌ | `true` | Enable `--local` mode (2000 MB uploads) |
| `BOT_API_URL` | ❌ | auto | Override Bot API URL (Docker: `http://bot-api:8081`) |

---

## Project structure

```
teleLocalBotapiServer/
├── src/telebotapi_server/
│   ├── __init__.py
│   ├── __main__.py       # Entry point: python -m telebotapi_server
│   ├── app.py            # FastAPI management application
│   ├── config.py         # Configuration from env / .env
│   ├── models.py         # Pydantic response models
│   ├── manager.py        # Bot API process manager (non-Docker)
│   └── client.py         # Client library for consumers
├── Dockerfile             # Builds telegram-bot-api from source
├── docker-compose.yml     # Bot API + management services
├── entrypoint.sh          # Docker entrypoint for Bot API
├── run.sh                 # Non-Docker runner (uv)
├── pyproject.toml         # Python package metadata (uv)
├── uv.lock                # Locked dependency versions
├── .env.example           # Configuration template
└── README.md
```

---

## License

MIT
