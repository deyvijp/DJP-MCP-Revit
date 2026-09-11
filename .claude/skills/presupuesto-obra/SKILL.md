---
name: presupuesto-obra
description: Presupuesto de obra (República Dominicana) a partir de las cantidades del modelo de Revit vía MCP: volcado de cantidades, clasificación de losas/muros/carpintería/estructura, partidas por capítulos con precios unitarios de referencia en RD$, indirectos dominicanos (dirección técnica, ITBIS, Ley 6-86, CODIA), memoria de cantidades. Úsala cuando el usuario pida presupuesto, costo estimado, cantidades de obra, cubicación, o "cuánto cuesta" un proyecto modelado.
---

# Presupuesto de obra desde el modelo

## Postura

El presupuesto sale del modelo, no se inventa: cada cantidad se mide en Revit (`cantidades.py` dentro de Revit) y cada regla de medición está escrita junto a su partida (`precios_rd.json`). Los precios unitarios son de **referencia** (RD$, materiales + mano de obra + equipo, sin indirectos, base 2026) y se rotulan así; antes de entregar al cliente se actualizan con cotizaciones locales o la lista del ingeniero. Lo que no está modelado (cisterna, acometidas, mobiliario) va como partida alzada o se declara excluido.

## Flujo (archivos en `C:\Users\deyvi\Documents\RevitMCP\engine`)

1. **Volcar cantidades** dentro de Revit (`execute_revit_code`), resolviendo el documento por título y acotando la casa con límites en metros si el archivo tiene varias copias:
   ```python
   import sys; sys.path.append(r"C:\Users\deyvi\Documents\RevitMCP\engine")
   D = {d.Title: d for d in uidoc.Application.Application.Documents}["<titulo>"]
   import cantidades; reload(cantidades)
   print(cantidades.dump(D, DB, "<slug>", xmin=85.0, xmax=101.0, ymin=-16.0, ymax=17.0))
   ```
   Produce `built/cantidades_<slug>.json`: niveles, suelos (área, volumen, espesor, cota, caja), muros (longitud, altura, espesor, área neta, exterior), puertas y ventanas (ancho × alto), escaleras, estructura (zapatas, columnas, vigas con volumen), estancias (habitaciones o, si no hay, textos de las plantas). Todo ASCII (la ñ rompe el JSON en IronPython).
2. **Presupuesto**: `/usr/bin/python3 presupuesto.py <slug> <carpeta_salida> [--precios otro.json]` → `Presupuesto_<slug>.md` (tabla por capítulos + resumen con indirectos + notas), `Presupuesto_<slug>.csv` (para Excel, separador `;`), `Cantidades_<slug>.md` (memoria de cálculo: criterios y magnitudes) y `built/presupuesto_<slug>.json` (lo lee la memoria descriptiva).
3. **Revisar** la memoria de cantidades: que las losas estén bien clasificadas (piso bajo la huella del techo, entrepiso, techo, aceras), que la cerca no se haya sumado a los muros de la casa, que los baños y balcones detectados coincidan con la planta. Ajustar reglas en `clasificar()` si el proyecto se sale del patrón.
4. Entregar `.md` y `.csv` en la carpeta del proyecto en `Downloads`.

## Criterios de medición (en `clasificar()`)

- Losas: área < 200 m² = casa (el solar se modela como losa grande); piso = losas a cota 0 cuyo centro cae bajo la losa de techo; el resto a cota 0 = aceras/accesos; entrepiso 2.4–3.6 m; techo 5.4–6.6 m.
- Muros de bloque: espesor 0.14–0.26; cerca = tramos > 15 m o de altura ≤ 2.1 y > 8 m (se separa, no se suma a la casa). Área neta de Revit (descuenta huecos).
- Excavación: (lado + 0.60)² × profundidad hasta el fondo desde terreno −0.10 por zapata + zanja de vigas 0.65 × 0.60; relleno 0.30 m bajo losa de piso; bote 35 %.
- Carpintería: corredera si ancho ≥ 1.5 o el nombre contiene "corred"; puerta principal ancho ≥ 0.95; ventanas por área.
- Baños = nombres con "BANO"; revestimiento 14 m² por baño + 6 m² de cocina; barandas 6 m por escalera + 4 m por balcón; 4 bajantes si hay techo.
- Pisos interiores = área construida − 25 % de la huella (marquesina/terraza); exteriores = ese 25 % + aceras modeladas.

## Indirectos dominicanos (`precios_rd.json → indirectos`)

Dirección técnica 10 %, gastos administrativos 4 %, transporte 3 %, seguros y fianzas 2 %, imprevistos 5 %, supervisión 3 %, Ley 6-86 1 %, CODIA 0.1 %, ITBIS 18 % sobre el 60 % del costo directo (materiales) más la dirección técnica. Todos editables.

## Lista de precios

`precios_rd.json`: capítulos 01 Preliminares, 02 Movimiento de tierra, 03 Hormigón armado, 04 Mampostería, 05 Terminaciones, 06 Carpintería y herrería, 07 Instalaciones, 08 Misceláneos. Cada partida: `cod`, `desc`, `ud`, `precio`, `regla` (nombre de magnitud, `fijo:N`, `magnitud_x:factor`, `+plafones`). Para otro proyecto o cotización: duplicar el archivo y pasar `--precios`.

## Formato del cliente en PDF (ejemplo-presupuesto.pdf) y precio objetivo

Cuando el usuario entregue un PDF de ejemplo y un "precio bruto" objetivo, el flujo es otro:

1. **Leer el ejemplo** (`fitz`/`pypdf` en WSL) y calcar su estructura: capítulos I PRELIMINARES, II MOVIMIENTO DE TIERRA, III CIMENTACIÓN, IV ESTRUCTURA, V ALBAÑILERÍA, VI TERMINACIONES, VII ELÉCTRICAS, VIII SANITARIAS (+ IX PISCINA si aplica); columnas ÍTEM / DESCRIPCIÓN / CANT. / UND. / P.A. / VALOR / SUB-TOTAL; encabezado PROVINCIA / MUNICIPIO / SECTOR, barra azul con título y FECHA; indirectos en % (dirección técnica 3, personal fijo 2, imprevistos 2) y TOTAL GENERAL.
2. **Preguntar antes de cubicar** lo que no está en el modelo: estructura (prediseño o planos), a qué total corresponde el objetivo (directo o total), alcance (piscina, cerca, cisterna) y datos del encabezado. Nunca inventarlos.
3. **Cubicar** con un script por proyecto (`cubicar_<slug>.py`, modelo: `cubicar_casa_32_italiano.py`) que lee `built/cantidades_<slug>.json` + ejes de muros y escribe `built/presupuesto_spec_<slug>.json` con partidas, `medidas` (valor + criterio de cada magnitud), `fuentes` de precios y `notas`. Prediseño estructural: retícula deducida de los ejes de muros (columnas 0.30, zapatas 1.20×1.20×0.30 a −1.30, vigas 0.25×0.40, losas macizas 0.15), acero 10.3 kg/m en columnas y vigas, 20 kg/m² en losas, 17.5 kg por zapata; encofrado = fondo de losas + 1.05 m²/m viga + 1.20 m²/m columna.
4. **Precios**: unitarios de hormigón "solo hormigón" (acero y encofrado son partidas aparte, como en el ejemplo) a partir de RD$ 8,500/m³ de hormigón mezclado en obra; materiales y jornales actualizados por web (controlobra.ai, ferreterías, resolución de salario mínimo). Construcosto.do es de pago (no se puede leer sin cuenta): si el usuario la tiene, que pase la lista y se carga con `--precios`.
5. **Objetivo**: `presupuesto_pdf.py <slug> <carpeta>` escala todos los unitarios por un factor único (objetivo / referencia), redondea (RD$ 100 en PA, 5 en ≥ 1,000, entero el resto) y absorbe el residuo en la partida `ajuste_en`; `--sin-ajuste` deja precios de referencia. **Siempre** decir al usuario el directo real y el factor antes de generar: en Casa 32 Italiano el real 2026 fue RD$ 9.90 M (≈ 28,500/m²) y el objetivo 7.0 M obligó a un factor 0.707; el usuario eligió forzarlo. Después pidió que el PDF **no mencione el ajuste**: `mostrar_ajuste: False` en la spec quita la sección "Ajuste de precios", y en `fuentes`/`notas` no debe quedar nada que delate el factor (ni el costo de mercado por m² ni el precio base del hormigón). El factor queda solo en `built/presupuesto_<slug>.json` para nosotros.
6. Salida: `Presupuesto_<slug>.pdf` **y** `Presupuesto_<slug>.xlsx` (mismo formato, con fórmulas vivas: VALOR = CANT × P.A., SUM por capítulo, indirectos en %, totales y × unidades; openpyxl) en la carpeta que pida el usuario (`Downloads\<proyecto>\presupuesto\`). Banderas de la spec: `mostrar_memoria`, `mostrar_fuentes`, `mostrar_notas`, `mostrar_ajuste` (todas False en Casa 32 Italiano: el cliente quiere **solo las 2 páginas de la tabla**, sin memoria de cantidades ni notas); `unidades: N` añade la barra final "TOTAL GENERAL N VIVIENDAS IGUALES (x N)"; `encabezado.proyecto` va como primera línea del encabezado y la fecha es la del día.

## Relación con otras skills

`arquitecto-revit` produce el modelo; `secciones-estructura` añade cimentación y estructura (sin ella el capítulo 03 sale casi vacío: hacerla antes); `memoria-descriptiva` consume `built/presupuesto_<slug>.json` para citar el costo estimado.

## Primera ejecución (2026-09-06, Casa Sobrina)

Tercera casa del solar acotada con x 85–101 / y −16–17: 166.9 m² de huella, 162.0 de entrepiso, 169.7 de techo, 328.9 m² construidos; 20 zapatas, 21 columnas, 22 vigas de amarre; la cerca (29 m, h 2.0) quedó separada. Salidas en `Downloads\casa_cerromar_laminas\casa_sobrina_secciones\`.

## Segunda ejecución (2026-09-06, PLANTA CASA 32 ITALIANO, formato del cliente)

Casa de 2 niveles 309 m² techados + piscina 5.60×2.50 + cerca 52.7 m; el modelo no tenía estructura ni habitaciones (estancias = textos). Prediseño 15 columnas / 15 zapatas / 126 m de viga de amarre / 201 m de vigas. Directo de referencia RD$ 9,901,950 → forzado a 7,000,000 (factor 0.7069), total con indirectos 7,490,000. PDF en `Downloads\PLANTA CASA 32 ITALIANO\presupuesto\Presupuesto_Casa_32_Italiano.pdf`. El archivo `.rvt` no se guarda nunca (regla del usuario).
