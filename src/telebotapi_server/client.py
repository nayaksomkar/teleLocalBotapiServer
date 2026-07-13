"""Client library for teleLocalBotapiServer management API.

Consumers like TeleDumpMaster use this to auto-discover the local Bot API server.

Usage:
    from telebotapi_server.client import discover_local_server, get_api_base

    info = discover_local_server()
    if info:
        print(info["api_base"])  # → "http://127.0.0.1:8081"

    # Or just get the URL directly:
    url = get_api_base()
    if url:
        config.api_base = url
"""

from __future__ import annotations

import os
from typing import Any

try:
    import httpx
except ImportError:
    httpx = None  # type: ignore[assignment]

DEFAULT_MGMT_URL = "http://127.0.0.1:8080"
DISCOVER_TIMEOUT = 3.0


def discover_local_server(
    mgmt_url: str | None = None,
) -> dict[str, Any] | None:
    """Check for a running teleLocalBotapiServer and return connection info.

    Args:
        mgmt_url: Management API URL (default: http://127.0.0.1:8080).

    Returns:
        dict with keys ``api_base``, ``status``, ``max_file_size_mb``
        or None if unreachable.
    """
    if httpx is None:
        return None
    url = mgmt_url or os.environ.get("TELEBOTAPI_MGMT_URL") or DEFAULT_MGMT_URL
    try:
        r = httpx.get(f"{url}/api/discover", timeout=DISCOVER_TIMEOUT)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


def get_api_base(mgmt_url: str | None = None) -> str | None:
    """Convenience — returns only the api_base string or None."""
    info = discover_local_server(mgmt_url)
    if info:
        return info["api_base"]
    return None
