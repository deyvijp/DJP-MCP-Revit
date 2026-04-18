# Arquitectura

Ver [`../plan.md`](../plan.md) para la visión completa. Este archivo profundiza en decisiones que no caben allí.

## Documentos vivos

| Archivo | Propósito |
|---|---|
| `revit-api-cheatsheet.md` | Generado por Firecrawl — resumen de clases API por versión (Fase 5) |
| `odoo-mapping.md` | Mapping detallado Revit↔Odoo, más allá del YAML (Fase 3) |
| `decisions/` | ADR-lite, una por decisión de peso |

## Diagrama de alto nivel

```
Claude Desktop/Code  ──stdio──▶  FastMCP ──▶  {revit, odoo, docs, qa, dev}
React Dashboard      ──http───▶    │
                                   ├──ws──▶  Revit Plugin C# (.addin) ──▶ Revit API
                                   ├──rpc─▶  Odoo 18 (DB pe-sy)
                                   └──api─▶  Firecrawl (RAG revitapidocs + odoo docs)
```

## Flujo crítico: BOQ Revit → presupuesto Odoo

1. Usuario: "extrae BOQ del nivel Planta Baja y empújalo a la oferta OFERTA-042".
2. Claude invoca `revit_extract_boq(level="Planta Baja")`.
3. FastMCP → WS → Plugin C# → `Quantities.WallsByLevel` + `Quantities.FloorsByLevel`.
4. Retorno: `list[BoqLine]` con `{category, subcategory, qty, unit, material, revit_unique_id}`.
5. Claude invoca `qa_validate_boq(list)` → chequea YAML mapping, unidades, duplicados.
6. Claude invoca `odoo_upsert_budget_lines("OFERTA-042", list, dry_run=True)`.
7. Usuario revisa diff.
8. Claude invoca `odoo_upsert_budget_lines("OFERTA-042", list, dry_run=False)` → commit.
