# -*- coding: utf-8 -*-
"""Arranca el servidor MCP revit-python con las dependencias que viajan en _libs (Windows sin WSL)."""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "_libs"))
sys.path.insert(0, os.path.join(AQUI, "revit-python"))
os.chdir(os.path.join(AQUI, "revit-python"))
import runpy  # noqa: E402

runpy.run_path(os.path.join(AQUI, "revit-python", "main.py"), run_name="__main__")
