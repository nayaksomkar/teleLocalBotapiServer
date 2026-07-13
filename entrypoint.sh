#!/bin/bash
set -e

ARGS="--http-port=${TG_PORT:-8081}"

if [ -n "$TG_API_ID" ] && [ -n "$TG_API_HASH" ]; then
    ARGS="$ARGS --api-id=$TG_API_ID --api-hash=$TG_API_HASH"
fi

if [ "${TG_LOCAL:-true}" = "true" ]; then
    ARGS="$ARGS --local"
fi

if [ -n "$TG_DIR" ]; then
    ARGS="$ARGS --dir=$TG_DIR"
fi

exec telegram-bot-api $ARGS
