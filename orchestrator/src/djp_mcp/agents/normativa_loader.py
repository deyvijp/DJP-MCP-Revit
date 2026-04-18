"""Loader para normativas de vivienda por país.

Hoy carga desde archivos JSON estáticos en `orchestrator/normativas/`.
Mañana (Ola 4) el `NormativaSource` cambia a `HttpSource` apuntando al
backend admin — el resto del código queda igual.

El agente `architect_agent` usa:

    loader = NormativaLoader()
    norma = loader.load("República Dominicana")

`norma` es un `Normativa` dataclass frozen con todos los campos del
schema. Campos con `_verify: true` en el JSON se exponen como
`warnings: list[str]` para que el agente los señale al usuario.
"""

from __future__ import annotations

import json
import logging
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

log = logging.getLogger(__name__)

DEFAULT_NORMATIVAS_DIR = Path(__file__).resolve().parents[3] / "normativas"


class NormativaSource(Protocol):
    """Estrategia de lectura — hoy file system, mañana HTTP."""

    def fetch(self, country_key: str) -> dict[str, Any]: ...


class FileSystemSource:
    """Lee JSON estáticos del directorio `normativas/`.

    Convención: nombre del archivo = `slugify(country)`. Ejemplo:
    "República Dominicana" → `republica-dominicana.json`.
    """

    def __init__(self, base_dir: Path = DEFAULT_NORMATIVAS_DIR) -> None:
        self.base_dir = base_dir

    def fetch(self, country_key: str) -> dict[str, Any]:
        path = self.base_dir / f"{country_key}.json"
        if not path.exists():
            raise FileNotFoundError(
                f"Normativa no encontrada para '{country_key}'. "
                f"Creá {path} siguiendo el schema de `normativas/schema/`."
            )
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return data


# Futuro backend. Placeholder para que el contract quede claro.
class HttpSource:
    """Lee normativas desde un backend REST. Ola 4.

    Reemplaza a FileSystemSource sin cambiar el resto del pipeline.
    """

    def __init__(self, base_url: str, *, cache_ttl_s: int = 86400) -> None:
        self.base_url = base_url.rstrip("/")
        self.cache_ttl_s = cache_ttl_s

    def fetch(self, country_key: str) -> dict[str, Any]:
        raise NotImplementedError(
            "HttpSource se implementa en Ola 4. Por ahora usar FileSystemSource."
        )


@dataclass(frozen=True)
class Ambiente:
    """Dimensiones mínimas para un tipo de ambiente (dormitorio, baño, etc.)."""

    area_min_m2: float
    ancho_min_m: float | None = None
    iluminacion_porcentaje: float | None = None
    ventilacion_porcentaje: float | None = None
    notas: str | None = None


@dataclass(frozen=True)
class Retiros:
    frontal_m: float
    lateral_m: float
    posterior_m: float
    altura_max_m: float | None = None
    coeficiente_edificacion: float | None = None
    needs_verification: bool = False


@dataclass(frozen=True)
class Accesibilidad:
    """Normas de accesibilidad. Los campos que llevan sufijo `_vivienda` /
    `_edificio_oficial` siguen el desdoblamiento de R-007 (RD). Los campos
    `citations` mapean cada clave numérica a la cita del artículo fuente.

    `extras` contiene cualquier campo nuevo del JSON no tipado explícitamente,
    para que la normativa pueda crecer sin bumps de schema en el código.
    """

    ancho_puerta_principal_m: float
    ancho_puerta_interior_m: float
    ancho_pasillo_m: float

    # opcionales (típicamente presentes en normas completas)
    ancho_puerta_bano_accesible_m: float | None = None
    altura_umbral_max_m: float | None = None
    ancho_pasillo_doble_silla_m: float | None = None
    altura_baranda_pasillo_m: float | None = None
    radio_giro_bano_m: float | None = None

    # rampas (RD distingue vivienda vs edificio oficial)
    pendiente_rampa_max_edificio_oficial: float | None = None
    pendiente_rampa_max_vivienda: float | None = None
    ancho_rampa_vivienda_m: float | None = None
    ancho_rampa_edificio_oficial_m: float | None = None
    ancho_rampa_doble_silla_m: float | None = None
    descanso_rampa_cada_m: float | None = None
    rampa_minima_para_pasamanos_m: float | None = None
    altura_pasamanos_m: float | None = None
    altura_pasamanos_adicional_m: float | None = None

    # escaleras
    ancho_escalera_m: float | None = None
    ancho_escalera_doble_m: float | None = None
    huella_escalera_m: float | None = None
    contrahuella_escalera_m: float | None = None

    # baño / instalaciones
    altura_inodoro_rango_m: tuple[float, float] | None = None
    altura_lavamanos_m: float | None = None

    # estacionamientos accesibles (regulares viven en `estacionamientos` del raw JSON)
    estacionamiento_accesible_abierto_m: float | None = None
    estacionamiento_accesible_garaje_m: float | None = None

    # compat con schema anterior
    pendiente_rampa_max: float | None = None
    ancho_rampa_min_m: float | None = None

    # metadata
    source: str | None = None
    citations: dict[str, str] = field(default_factory=dict)
    extras: dict[str, Any] = field(default_factory=dict)
    needs_verification: bool = False


@dataclass(frozen=True)
class DimensionesMinimas:
    altura_libre_m: float
    altura_libre_servicios_m: float | None
    ambientes: dict[str, Ambiente]


@dataclass(frozen=True)
class Clima:
    nombre: str
    orientacion_social_preferida: str
    ciudades_ejemplo: tuple[str, ...] = ()
    estrategia_ventilacion: str | None = None
    masa_termica_requerida: bool = False


@dataclass(frozen=True)
class Normativa:
    country: str
    source_name: str
    source_url: str | None
    version: str
    hemisferio: str
    climas: tuple[Clima, ...]
    retiros: Retiros
    dimensiones_minimas: DimensionesMinimas
    accesibilidad: Accesibilidad
    observaciones: str | None = None
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def warnings_for_agent(self) -> str:
        """Formato human-readable que el agente incluye en su respuesta."""
        if not self.warnings:
            return ""
        lines = [f"⚠️  Normativa de {self.country} — revisar manualmente:"]
        lines.extend(f"  - {w}" for w in self.warnings)
        return "\n".join(lines)


class NormativaLoader:
    def __init__(self, source: NormativaSource | None = None) -> None:
        self.source: NormativaSource = source or FileSystemSource()

    def load(self, country: str) -> Normativa:
        key = _slugify(country)
        log.info("loading normativa for %s (key=%s)", country, key)
        raw = self.source.fetch(key)
        return _parse(raw)


# ── helpers ────────────────────────────────────────────────────────────


def _slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(ch for ch in norm if not unicodedata.combining(ch))
    return ascii_text.lower().replace(" ", "-").strip("-")


def _parse(raw: dict[str, Any]) -> Normativa:
    warnings: list[str] = []
    _collect_warnings(raw, warnings)

    src = raw.get("source", {})
    climas = tuple(
        Clima(
            nombre=c["nombre"],
            orientacion_social_preferida=c["orientacion_social_preferida"],
            ciudades_ejemplo=tuple(c.get("ciudades_ejemplo", [])),
            estrategia_ventilacion=c.get("estrategia_ventilacion"),
            masa_termica_requerida=bool(c.get("masa_termica_requerida", False)),
        )
        for c in raw.get("climas", [])
    )

    retiros_raw = raw["retiros"]
    retiros = Retiros(
        frontal_m=retiros_raw["frontal_m"],
        lateral_m=retiros_raw["lateral_m"],
        posterior_m=retiros_raw["posterior_m"],
        altura_max_m=retiros_raw.get("altura_max_m"),
        coeficiente_edificacion=retiros_raw.get("coeficiente_edificacion"),
        needs_verification=bool(retiros_raw.get("_verify", False)),
    )

    dim_raw = raw["dimensiones_minimas"]
    ambientes = {
        name: Ambiente(
            area_min_m2=spec["area_min_m2"],
            ancho_min_m=spec.get("ancho_min_m"),
            iluminacion_porcentaje=spec.get("iluminacion_porcentaje"),
            ventilacion_porcentaje=spec.get("ventilacion_porcentaje"),
            notas=spec.get("notas"),
        )
        for name, spec in dim_raw.get("ambientes", {}).items()
    }
    dimensiones = DimensionesMinimas(
        altura_libre_m=dim_raw["altura_libre_m"],
        altura_libre_servicios_m=dim_raw.get("altura_libre_servicios_m"),
        ambientes=ambientes,
    )

    acc_raw = raw["accesibilidad"]
    acc_fields = {
        "ancho_puerta_principal_m",
        "ancho_puerta_interior_m",
        "ancho_pasillo_m",
        "ancho_puerta_bano_accesible_m",
        "altura_umbral_max_m",
        "ancho_pasillo_doble_silla_m",
        "altura_baranda_pasillo_m",
        "radio_giro_bano_m",
        "pendiente_rampa_max_edificio_oficial",
        "pendiente_rampa_max_vivienda",
        "ancho_rampa_vivienda_m",
        "ancho_rampa_edificio_oficial_m",
        "ancho_rampa_doble_silla_m",
        "descanso_rampa_cada_m",
        "rampa_minima_para_pasamanos_m",
        "altura_pasamanos_m",
        "altura_pasamanos_adicional_m",
        "ancho_escalera_m",
        "ancho_escalera_doble_m",
        "huella_escalera_m",
        "contrahuella_escalera_m",
        "altura_inodoro_rango_m",
        "altura_lavamanos_m",
        "estacionamiento_accesible_abierto_m",
        "estacionamiento_accesible_garaje_m",
        "pendiente_rampa_max",
        "ancho_rampa_min_m",
    }
    kwargs: dict[str, Any] = {}
    extras: dict[str, Any] = {}
    for k, v in acc_raw.items():
        if k.startswith("_"):
            continue
        if k in acc_fields:
            if k == "altura_inodoro_rango_m" and isinstance(v, list):
                v = tuple(v)
            kwargs[k] = v
        else:
            extras[k] = v
    accesibilidad = Accesibilidad(
        **kwargs,
        source=acc_raw.get("_source"),
        citations=acc_raw.get("_citations", {}),
        extras=extras,
        needs_verification=bool(acc_raw.get("_verify", False)),
    )

    return Normativa(
        country=raw["country"],
        source_name=src.get("name", ""),
        source_url=src.get("url"),
        version=raw["version"],
        hemisferio=raw["hemisferio"],
        climas=climas,
        retiros=retiros,
        dimensiones_minimas=dimensiones,
        accesibilidad=accesibilidad,
        observaciones=raw.get("observaciones"),
        warnings=tuple(warnings),
    )


def _collect_warnings(raw: dict[str, Any], out: list[str]) -> None:
    """Recoge los `_verify: true` del JSON como strings human-readable."""
    _walk(raw, path=(), out=out)


def _walk(node: Any, *, path: tuple[str, ...], out: list[str]) -> None:
    if isinstance(node, dict):
        if node.get("_verify"):
            notes = node.get("_notes") or node.get("_altura_libre_notes") or "sin notas"
            location = ".".join(path) if path else "(raíz)"
            out.append(f"{location}: {notes}")
        for k, v in node.items():
            if k.startswith("_"):
                continue
            _walk(v, path=(*path, k), out=out)
    elif isinstance(node, Iterable) and not isinstance(node, (str, bytes)):
        for i, item in enumerate(node):
            _walk(item, path=(*path, f"[{i}]"), out=out)
