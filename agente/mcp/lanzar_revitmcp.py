# -*- coding: utf-8 -*-
"""Arranca el servidor MCP revitmcp (superficie mcp) con las dependencias de _libs (Windows sin WSL)."""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "_libs"))
sys.path.insert(0, os.path.join(AQUI, "revitmcp"))
if "--surface" not in sys.argv:
    sys.argv += ["--surface", "mcp"]
import runpy  # noqa: E402

runpy.run_path(os.path.join(AQUI, "revitmcp", "RevitMCP_ExternalServer", "server.py"), run_name="__main__")
