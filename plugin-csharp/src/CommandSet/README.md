# CommandSet

Cada carpeta es una categoría de commands hot-loadable:

| Carpeta | Contenido |
|---|---|
| `Access/` | Selección, aislamiento, visibilidad |
| `Architecture/` | Muros, pisos, techos, niveles |
| `Quantities/` | ★ Extractor BOQ para Odoo |
| `OdooSync/` | ★ Helpers de mapping Revit↔Odoo |
| `QA/` | Validadores de modelo BIM |
| `ExecuteDynamicCode/` | Escape hatch — ejecutar C# arbitrario |

Cada command implementa `IDjpCommand` (interface definida en `../Shared/`) y se empaqueta como DLL independiente cargada vía `AssemblyLoadContext` colapsable → hot-reload sin reiniciar Revit.
