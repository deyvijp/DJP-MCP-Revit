"""
Loader de normativas de construcción.

Carga JSONs estáticos por país desde `data/{COUNTRY}/` y expone una API
dict-like con validación de claves conocidas. Cada JSON declara su propia
versión + fuentes; esto permite auditoría regulatoria (qué norma aplicaba
cuando se diseñó un cuarto).

Principios de diseño:
- **Read-only**: nunca mutamos los JSONs en runtime; cambios van por PR.
- **Lazy**: cada categoría se carga bajo demanda, no al importar.
- **Graceful**: clave desconocida → KeyError claro con sugerencias; no None.
- **Country-agnostic**: lógica genérica; para agregar RD→PA copiar carpeta.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

CATEGORIES = (
    "walls",
    "closets",
    "doors",
    "rooms",
    "bathrooms",
    "clearances",
    "bioclimatica",
    "zonificacion",
    "adyacencias",
    "estructural",
)

_DATA_DIR = Path(__file__).parent / "data"


class NormativaError(KeyError):
    """Clave desconocida en el JSON de normativa (con país y categoría en el mensaje)."""


def list_countries() -> list[str]:
    """ISO codes de los países que tienen datos en `data/`."""
    if not _DATA_DIR.is_dir():
        return []
    return sorted(
        p.name for p in _DATA_DIR.iterdir() if p.is_dir() and not p.name.startswith("_")
    )


@dataclass(frozen=True)
class _LookupResult:
    """Wrapper sobre un dict con acceso por atributo + `.raw` para debug."""

    raw: dict[str, Any]

    def __getattr__(self, name: str) -> Any:
        # __getattr__ solo se llama si el atributo no existe por __getattribute__;
        # miramos el dict subyacente.
        if name in self.raw:
            return self.raw[name]
        raise AttributeError(
            f"{name!r} no está en este nodo de normativa. "
            f"Claves disponibles: {sorted(self.raw.keys())}"
        )


class Normativa:
    """API dict-like sobre los JSONs de un país.

    Las categorías son las seis listadas en `CATEGORIES`. Cada categoría
    expone una API específica (ver métodos abajo).
    """

    def __init__(self, country_code: str) -> None:
        country_code = country_code.upper()
        country_dir = _DATA_DIR / country_code
        if not country_dir.is_dir():
            available = list_countries()
            raise NormativaError(
                f"País {country_code!r} no tiene datos en {_DATA_DIR}. "
                f"Disponibles: {available}"
            )
        self.country_code = country_code
        self._dir = country_dir

    # ── Carga lazy de cada JSON ──────────────────────────────────────────

    def _load(self, name: str) -> dict[str, Any]:
        path = self._dir / f"{name}.json"
        if not path.is_file():
            raise NormativaError(
                f"{self.country_code} no tiene '{name}.json'. "
                f"Las categorías esperadas son {CATEGORIES}."
            )
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)

    @cached_property
    def meta(self) -> dict[str, Any]:
        return self._load("meta")

    @cached_property
    def _walls(self) -> dict[str, Any]:
        return self._load("walls")

    @cached_property
    def _closets(self) -> dict[str, Any]:
        return self._load("closets")

    @cached_property
    def _doors(self) -> dict[str, Any]:
        return self._load("doors")

    @cached_property
    def _rooms(self) -> dict[str, Any]:
        return self._load("rooms")

    @cached_property
    def _bathrooms(self) -> dict[str, Any]:
        return self._load("bathrooms")

    @cached_property
    def _clearances(self) -> dict[str, Any]:
        return self._load("clearances")

    @cached_property
    def _bioclimatica(self) -> dict[str, Any]:
        return self._load("bioclimatica")

    @cached_property
    def _zonificacion(self) -> dict[str, Any]:
        return self._load("zonificacion")

    @cached_property
    def _adyacencias(self) -> dict[str, Any]:
        return self._load("adyacencias")

    @cached_property
    def _estructural(self) -> dict[str, Any]:
        return self._load("estructural")

    # ── API públicas por categoría ───────────────────────────────────────

    def wall(self, use: str) -> _LookupResult:
        """Espec de muro por uso, ej. 'fachada_residencial_1_2_niveles'."""
        uses = self._walls.get("wall_uses", {})
        if use not in uses:
            raise NormativaError(
                f"Uso de muro {use!r} no definido para {self.country_code}. "
                f"Disponibles: {sorted(uses.keys())}"
            )
        return _LookupResult(raw=uses[use])

    def wall_uses(self) -> list[str]:
        return sorted(self._walls.get("wall_uses", {}).keys())

    def closet(self, kind: str) -> _LookupResult:
        """Espec de closet: 'empotrado_lineal' | 'walkin' | 'vestidor'."""
        types = self._closets.get("closet_types", {})
        if kind not in types:
            raise NormativaError(
                f"Tipo de closet {kind!r} no definido para {self.country_code}. "
                f"Disponibles: {sorted(types.keys())}"
            )
        return _LookupResult(raw=types[kind])

    def closet_kinds(self) -> list[str]:
        return sorted(self._closets.get("closet_types", {}).keys())

    def door(self, use: str) -> _LookupResult:
        """Espec de puerta por uso, ej. 'dormitorio_principal', 'bano_no_accesible'."""
        uses = self._doors.get("door_uses", {})
        if use not in uses:
            raise NormativaError(
                f"Uso de puerta {use!r} no definido para {self.country_code}. "
                f"Disponibles: {sorted(uses.keys())}"
            )
        return _LookupResult(raw=uses[use])

    def door_uses(self) -> list[str]:
        return sorted(self._doors.get("door_uses", {}).keys())

    def room(self, kind: str) -> _LookupResult:
        """Espec de habitación: 'dormitorio_principal' | 'bano_completo' | etc."""
        types = self._rooms.get("room_types", {})
        if kind not in types:
            raise NormativaError(
                f"Tipo de cuarto {kind!r} no definido para {self.country_code}. "
                f"Disponibles: {sorted(types.keys())}"
            )
        return _LookupResult(raw=types[kind])

    def room_kinds(self) -> list[str]:
        return sorted(self._rooms.get("room_types", {}).keys())

    def clearance(self, key: str) -> _LookupResult:
        """Clearance por clave, ej. 'door_swing_vs_furniture', 'toilet_front_clearance'."""
        keys = self._clearances.get("clearances_m", {})
        if key not in keys:
            raise NormativaError(
                f"Clearance {key!r} no definido para {self.country_code}. "
                f"Disponibles: {sorted(keys.keys())}"
            )
        return _LookupResult(raw=keys[key])

    def clearance_keys(self) -> list[str]:
        return sorted(self._clearances.get("clearances_m", {}).keys())

    # ── Bioclimática ──────────────────────────────────────────────────

    def solar(self, city_key: str = "default_RD") -> _LookupResult:
        """Solar rules for a city (latitude + wind + sun path notes)."""
        zones = self._bioclimatica.get("zones", {})
        if city_key not in zones:
            raise NormativaError(
                f"Ciudad {city_key!r} no definida. Disponibles: {sorted(zones.keys())}"
            )
        return _LookupResult(raw=zones[city_key])

    def solar_rules(self, element: str) -> _LookupResult:
        """Solar rules per element kind: 'windows', 'bedrooms', 'living_rooms', etc."""
        rules = self._bioclimatica.get("rules", {})
        if element not in rules:
            raise NormativaError(
                f"Elemento solar {element!r} no definido. Disponibles: {sorted(rules.keys())}"
            )
        return _LookupResult(raw=rules[element])

    # ── Zonificación ──────────────────────────────────────────────────

    def zone_of(self, room_kind: str) -> str | None:
        """Return 'social' | 'servicio' | 'privada' | 'circulacion' for a room kind."""
        return self._zonificacion.get("room_to_zone", {}).get(room_kind)

    def transition_rule(self, from_zone: str, to_zone: str) -> _LookupResult | None:
        """Rule for going from one zone to another (may require transition)."""
        key = f"{from_zone}_to_{to_zone}_direct"
        rules = self._zonificacion.get("transition_rules", {})
        if key in rules:
            return _LookupResult(raw=rules[key])
        return None

    # ── Adyacencias ───────────────────────────────────────────────────

    def adjacency_edges(self) -> list[dict[str, Any]]:
        """Return raw list of edges [{a, b, relation, why}, …]."""
        return self._adyacencias.get("edges", [])

    def required_adjacency(self, room_a: str, room_b: str) -> str | None:
        """Return relation 'must' | 'should' | 'should_not' | 'must_not' if defined,
        else None. Order-agnostic."""
        for edge in self.adjacency_edges():
            a, b = edge.get("a"), edge.get("b")
            if {a, b} == {room_a, room_b}:
                return edge.get("relation")
        return None

    def typical_programs(self) -> dict[str, Any]:
        return self._adyacencias.get("typical_programs", {})

    # ── Estructural ──────────────────────────────────────────────────

    def structural_grid(self, levels: int = 2) -> _LookupResult:
        """Grid rules per number of levels."""
        grid = self._estructural.get("grid", {})
        key = "residential_1_2_levels" if levels <= 2 else "residential_3_plus_levels"
        if key not in grid:
            raise NormativaError(f"Grid key {key} no definido.")
        return _LookupResult(raw=grid[key])

    def R_001(self, element: str) -> _LookupResult:
        """R-001 circulaciones: 'pasillo_residencial' | 'escalera' | 'puertas_paso'."""
        rules = self._estructural.get("R_001_circulaciones", {})
        if element not in rules:
            raise NormativaError(
                f"R-001 elemento {element!r} no definido. Disponibles: {sorted(rules.keys())}"
            )
        return _LookupResult(raw=rules[element])

    # Categoría completa (para Resources + debug)

    def category(self, name: str) -> dict[str, Any]:
        """Devuelve el JSON entero de una categoría (para exponer como Resource)."""
        if name not in CATEGORIES:
            raise NormativaError(
                f"Categoría {name!r} desconocida. Válidas: {CATEGORIES}"
            )
        return self._load(name)

    def __repr__(self) -> str:
        return f"Normativa({self.country_code!r}, version={self.meta.get('version')})"
