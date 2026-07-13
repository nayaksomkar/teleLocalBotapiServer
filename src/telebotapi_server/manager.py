"""Manages the telegram-bot-api process for non-Docker setups.

Starts, stops, and monitors the telegram-bot-api binary as a subprocess.
Used by the management API when running outside Docker.
"""

from __future__ import annotations

import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

logger = logging.getLogger("telebotapi_server.manager")

BOT_API_BIN = shutil.which("telegram-bot-api")


class BotApiManager:
    """Start/stop/monitor a local telegram-bot-api process."""

    def __init__(
        self,
        api_id: int,
        api_hash: str,
        port: int = 8081,
        local: bool = True,
        data_dir: str | Path | None = None,
    ) -> None:
        self.api_id = api_id
        self.api_hash = api_hash
        self.port = port
        self.local = local
        self.data_dir = Path(data_dir) if data_dir else Path.cwd() / "data"
        self._process: subprocess.Popen | None = None

    @property
    def is_running(self) -> bool:
        if self._process is None:
            return False
        ret = self._process.poll()
        return ret is None

    @property
    def api_base(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @property
    def available(self) -> bool:
        return BOT_API_BIN is not None

    def check_available(self) -> str | None:
        """Return error message if telegram-bot-api is not installed, else None."""
        if BOT_API_BIN is None:
            return (
                "telegram-bot-api binary not found. "
                "Install it: https://github.com/tdlib/telegram-bot-api#installation"
            )
        if not self.api_id or not self.api_hash:
            return "TG_API_ID and TG_API_HASH are required. Set them in .env"
        return None

    def start(self) -> str | None:
        """Start the telegram-bot-api process. Returns error message or None."""
        err = self.check_available()
        if err:
            return err
        if self.is_running:
            return None  # already running

        self.data_dir.mkdir(parents=True, exist_ok=True)

        args = [
            BOT_API_BIN,
            f"--api-id={self.api_id}",
            f"--api-hash={self.api_hash}",
            f"--http-port={self.port}",
            f"--dir={self.data_dir}",
        ]
        if self.local:
            args.append("--local")

        logger.info("Starting telegram-bot-api: %s", " ".join(args))
        try:
            self._process = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            time.sleep(2)  # give it a moment to start
            if not self.is_running:
                _, stderr = self._process.communicate()
                return f"Process exited immediately: {stderr.decode(errors='replace')}"
            logger.info("telegram-bot-api started on port %s", self.port)
        except FileNotFoundError:
            return f"Binary not found: {BOT_API_BIN}"
        except Exception as e:
            return f"Failed to start: {e}"
        return None

    def stop(self) -> None:
        """Stop the telegram-bot-api process."""
        if self._process is None:
            return
        logger.info("Stopping telegram-bot-api (pid %s)", self._process.pid)
        self._process.send_signal(signal.SIGTERM)
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        self._process = None

    def restart(self) -> str | None:
        self.stop()
        return self.start()

    def __del__(self) -> None:
        self.stop()
