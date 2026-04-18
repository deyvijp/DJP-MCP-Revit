from __future__ import annotations

import json
from pathlib import Path

import pytest

from djp_mcp.odoo_client import OdooConfig


@pytest.fixture
def mcp_json(tmp_path: Path) -> Path:
    p = tmp_path / ".mcp.json"
    p.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "odoo18": {
                        "command": "python",
                        "args": ["-m", "odoo_mcp"],
                        "env": {
                            "ODOO_URL": "http://localhost:8070",
                            "ODOO_DB": "pe-sy",
                            "ODOO_USERNAME": "user@example.com",
                            "ODOO_PASSWORD": "secret",
                            "ODOO_TIMEOUT": "30",
                            "ODOO_VERIFY_SSL": "false",
                        },
                    }
                }
            }
        )
    )
    return p


def test_from_mcp_json_parses_env(mcp_json: Path) -> None:
    cfg = OdooConfig.from_mcp_json(mcp_json)
    assert cfg.url == "http://localhost:8070"
    assert cfg.db == "pe-sy"
    assert cfg.timeout == 30
    assert cfg.verify_ssl is False


def test_from_mcp_json_redacts_password(mcp_json: Path) -> None:
    cfg = OdooConfig.from_mcp_json(mcp_json)
    redacted = cfg.redacted()
    assert redacted["password"] == "***"
    assert redacted["username"] == "user@example.com"


def test_from_mcp_json_missing_server_raises(tmp_path: Path) -> None:
    p = tmp_path / ".mcp.json"
    p.write_text(json.dumps({"mcpServers": {}}))
    with pytest.raises(KeyError, match="odoo18"):
        OdooConfig.from_mcp_json(p)
