#!/bin/bash
set -e

# teleLocalBotapiServer — non-Docker runner (uv)
#
# Prerequisites:
#   1. telegram-bot-api installed (see README)
#   2. uv installed (https://docs.astral.sh/uv/)
#   3. cp .env.example .env  (fill in TG_API_ID and TG_API_HASH)
#
# Usage:
#   ./run.sh              # sync deps + start management API
#   ./run.sh --dev        # same but with auto-reload

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ -f .env ]; then
    echo "==> Loading .env"
    set -a
    . .env
    set +a
fi

echo "==> Syncing dependencies"
uv sync --quiet

if ! command -v telegram-bot-api &> /dev/null; then
    echo "Warning: telegram-bot-api not found in PATH."
    echo "Install it: https://github.com/tdlib/telegram-bot-api#installation"
    echo "Or use Docker: docker compose up -d"
fi

EXTRA=""
if [ "${1:-}" = "--dev" ]; then
    EXTRA="--reload"
fi

echo "==> Starting management API on http://0.0.0.0:${MGMT_PORT:-8080}"
uv run python -m telebotapi_server $EXTRA
