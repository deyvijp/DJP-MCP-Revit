"""
Normativas de construcción por país.

Uso típico:

    from djp_mcp.normativas import Normativa

    rd = Normativa("RD")
    rd.wall(use="fachada_residencial_1_2_niveles").thickness_cm  # → 15
    rd.closet(kind="walkin").min_interior_width_m                # → 1.50
    rd.door(use="bano_no_accesible").min_width_m                 # → 0.70
    rd.room(kind="dormitorio_principal").min_area_m2             # → 10
    rd.clearance("door_swing_vs_furniture").min                  # → 0.50

Los datos viven en `data/{COUNTRY}/*.json`, versionados por `version` field.
Agregar país nuevo = crear `data/XX/` con los 6 JSONs. Cero código Python nuevo.
"""

from .loader import (
    CATEGORIES,
    Normativa,
    NormativaError,
    list_countries,
)

__all__ = [
    "CATEGORIES",
    "Normativa",
    "NormativaError",
    "list_countries",
]
