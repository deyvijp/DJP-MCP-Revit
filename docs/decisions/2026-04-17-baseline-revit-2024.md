# ADR: Baseline Revit 2024 / .NET 8

**Date:** 2026-04-17
**Status:** Accepted

## Context

La Revit API está documentada desde 2015 hasta 2026. Necesitamos elegir una versión baseline para el primer release.

## Options

1. **Multi-año amplio (2022–2026)**: máxima cobertura, pero costo alto por el cambio .NET Framework 4.8 → .NET 8 en 2024.
2. **Baseline 2024, forward-only**: .NET 8, `ElementId` como `long`, `ForgeTypeId` estable. Clientes legacy quedan fuera.
3. **Baseline 2026 (última)**: adopción más rápida de breaking changes, pero usuarios suelen ir N-1.

## Decision

**Opción 2 — Baseline Revit 2024 / .NET 8.** Extender a 2025/2026 vía `#if REVIT20XX` cuando haya señal real de usuarios. 2022/2023 quedan en backlog sin compromiso.

## Consequences

- Un solo runtime (.NET 8) simplifica CI y dependencias.
- No duplicamos esfuerzo en la transición `DisplayUnitType` → `ForgeTypeId`.
- Clientes con Revit ≤ 2023 tendrán que esperar — aceptable: el mercado corporativo va ~N-1.

## Superseded by

_none yet_
