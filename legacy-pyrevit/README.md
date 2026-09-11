# legacy-pyrevit — el motor que ya está en producción

Esta carpeta es la **foto del estado actual**: lo que hoy funciona contra Revit a través de
pyRevit Routes, usado en proyectos reales (Casa Sobrina, Casa 32 Italiano, Casa Plantation,
3770 SW 28th St). No es el destino arquitectónico del repo —el plan apunta a un plugin en
C# con WebSocket— pero es lo único probado en obra, y de aquí sale el conocimiento que se
va a portar.

## Cómo se ejecuta hoy

Revit con la extensión pyRevit Routes escuchando en `localhost:48884`. Desde fuera:

```bash
python3 tools/rvt.py 48884 script.py
```

`tools/rvt.py` hace POST a `/revit_mcp/execute_code/` con el código, que se ejecuta en
IronPython 2.7 **dentro** de Revit.

## Los dos entornos, que no se mezclan

| Corre DENTRO de Revit (IronPython 2.7) | Corre FUERA (CPython 3) |
|---|---|
| `cantidades.py` — mide el modelo | `presupuesto_pdf.py` — PDF + XLSX |
| `laminas.py` — montaje de láminas | `presupuesto.py` — presupuesto en md/csv |
| `rotular_espacios.py` — nombre + área + N.P.T. | `cubicar_*.py` — cubicación por proyecto |
| `anotar_secciones.py` — secciones y cotas | `memoria.py` — memoria descriptiva |
| `validar_juego_planos.py` — normativa MOPC | `presentacion.py` — láminas de presentación |
| `cad_a_revit.py` — CAD → muros nativos | `normas_rd.py` — datos normativos (ambos) |
| `detalles_cocina_bano.py`, `auditar_*.py`, | |
| `rebuild_modelo.py`, `familias_2024.py`, | |
| `dump_modelo.py`, `op_engine.py` | |

En IronPython hay trampas que ya están resueltas dentro de cada módulo y documentadas en
sus docstrings: `str` es `unicode`, `json.dumps` necesita `ensure_ascii=False`, `ViewPlan`
no expone `GenLevelId`, `Document.Regenerate()` va dentro de transacción, y un
`IFailuresPreprocessor` propio cuelga la cola de Routes.

## Lo que falta para que esto sea producto

1. **`cubicar_*.py` es por proyecto.** Hay uno escrito a mano para Casa 32 Italiano y otro
   para Plantation. Generalizarlo es el cuello de botella que impide vender el presupuesto.
2. **Separar dominio de transporte.** La lógica (normas, cubicación, criterios de dibujo)
   no depende de pyRevit; solo la ejecución. Portar el transporte a `plugin-csharp/` no
   debería tocar el dominio.
3. **Datos de prueba.** Los volcados reales de clientes se quedaron fuera del repo a
   propósito; hace falta un modelo de ejemplo sintético.

## Lo que deliberadamente NO está aquí

Modelos `.rvt`, volcados de `built/` y `export/`, presupuestos de clientes y el juego de
planos de terceros (3770 SW 28th St, propiedad del estudio que lo compartió). Son datos de
cliente o de terceros y no pertenecen a un repositorio de producto.
