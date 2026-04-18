"""Thin adapter for the Odoo MCP already installed at /opt/odoo18/.mcp.json.

Fase 0: reads the config path and exposes the parsed connection settings.
Fase 3: wraps odoo_mcp as a mounted sub-server in server.py.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class OdooConfig:
    def __init__(
        self,
        *,
        url: str,
        db: str,
        username: str,
        password: str,
        timeout: int = 60,
        verify_ssl: bool = True,
    ) -> None:
        self.url = url
        self.db = db
        self.username = username
        self.password = password
        self.timeout = timeout
        self.verify_ssl = verify_ssl

    @classmethod
    def from_mcp_json(cls, path: str | Path, server_name: str = "odoo18") -> "OdooConfig":
        raw: dict[str, Any] = json.loads(Path(path).read_text())
        servers = raw.get("mcpServers", {})
        if server_name not in servers:
            raise KeyError(f"server {server_name!r} not in {path}")
        env: dict[str, str] = servers[server_name].get("env", {})
        return cls(
            url=env["ODOO_URL"],
            db=env["ODOO_DB"],
            username=env["ODOO_USERNAME"],
            password=env["ODOO_PASSWORD"],
            timeout=int(env.get("ODOO_TIMEOUT", "60")),
            verify_ssl=env.get("ODOO_VERIFY_SSL", "true").lower() == "true",
        )

    def redacted(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "db": self.db,
            "username": self.username,
            "password": "***" if self.password else "",
            "timeout": self.timeout,
            "verify_ssl": self.verify_ssl,
        }
