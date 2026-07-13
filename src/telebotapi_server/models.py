"""Pydantic models for the management API."""

from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    bot_api: str
    management_api: str


class StatusResponse(BaseModel):
    running: bool
    api_base: str
    version: str = "telegram-bot-api (local)"


class ConfigUpdate(BaseModel):
    api_id: int | None = None
    api_hash: str | None = None
    port: int | None = None
    local: bool | None = None


class DiscoverResponse(BaseModel):
    api_base: str
    status: str
    max_file_size_mb: int = 2000
