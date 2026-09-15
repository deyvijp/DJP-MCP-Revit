---
name: memoria-descriptiva
description: Memoria descriptiva de un proyecto (formato de tramitación dominicana ante Ayuntamiento/MOPC) generada desde el modelo de Revit: datos generales, ubicación y solar, descripción por niveles con áreas, sistema constructivo y estructural, terminaciones, instalaciones, normativa aplicable, cuadro de áreas y costo estimado. Úsala cuando el usuario pida memoria descriptiva, memoria del proyecto, descripción técnica para permisos o licencia de construcción.
---

# Memoria descriptiva desde el modelo

## Postura

La memoria se redacta con los datos reales del modelo (áreas, niveles, estancias, estructura, carpintería) y con los datos administrativos del propietario y del solar, que no están en Revit: esos van en `built/datos_<slug>.json` y, si faltan, el documento los deja marcados **[POR COMPLETAR]** en vez de inventarlos. La estructura sigue la práctica dominicana para licencias (Ley 675, R-021, ordenanzas municipales) y cita la normativa técnica (R-001 sismo, R-033 hormigón armado, R-027 mampostería estructural, R-008 sanitarias, R-016 espacios mínimos, R-007 accesibilidad, R-031 circulación vertical, Código Eléctrico, Ley 64-00, Ley 6-86).

Los reglamentos citados no se citan de memoria: los PDF oficiales están en `/opt/revit/NORMAS` y los valores ya extraídos, en `engine/normas_rd.py`. Cada referencia normativa de la memoria lleva número de reglamento y artículo.

## Flujo (archivos en `C:\Users\deyvi\Documents\RevitMCP\engine`)

1. Tener `built/cantidades_<slug>.json` (skill `presupuesto-obra`, paso 1) y, si se quiere citar el costo, `built/presupuesto_<slug>.json` (paso 2 de esa skill). Si existe `estructura_<slug>.json` (skill `secciones-estructura`) se describe la cimentación con sus medidas reales.
2. Rellenar `built/datos_<slug>.json` con lo que dé el usuario: `nombre_proyecto`, `propietario`, `cedula`, `ubicacion`, `municipio`, `calle`, `parcela`, `area_solar_m2`, `lindero_norte/sur/este/oeste`, `topografia`, `retiro_frontal/lateral/posterior`, `proyectista`, `estructural`, `acometida`, `desague`. Lo que no se sepa se deja fuera (saldrá como [POR COMPLETAR]).
3. `/usr/bin/python3 memoria.py <slug> <carpeta_salida>` → `Memoria_Descriptiva_<slug>.md` y `.html` (imprimible a PDF desde el navegador con estilo de documento).
4. Leer el documento completo antes de entregar: que las estancias por nivel coincidan con las plantas, que las áreas cuadren con el cuadro de áreas de la lámina, que la descripción estructural coincida con lo modelado y que quede claro qué es prediseño.

## Secciones que genera

1. Objeto · 2. Ubicación y solar (área, linderos, retiros) · 3. Descripción del proyecto (huella, ocupación, m² construidos, estancias por nivel, criterio de zonificación) · 4. Sistema constructivo y estructural (zapatas, vigas de amarre, columnas, losas, bloque confinado, f'c y fy, suelo asumido, aviso de validación) · 5. Terminaciones · 6. Instalaciones (sanitaria, pluvial, eléctrica, gas) · 7. Normativa aplicable · 8. Cuadro de áreas y costo estimado.

## Reglas de redacción

- Frases cortas, tercera persona, presente. Cifras con dos decimales en m², sin inventar linderos ni números de parcela.
- Materiales y sistemas: los del modelo y los estándar de vivienda en RD (bloque 0.20, losas macizas 0.15, porcelanato, aluminio y vidrio, cisterna 3,000 gal); si el usuario indica otros, cambiar el texto en `memoria.py` o pasar los valores en `datos_<slug>.json`.
- Siempre la frase de que el dimensionado estructural es prediseño a revisar y firmar por el ingeniero responsable, mientras no se tengan sus planos.

## Relación con otras skills

`arquitecto-revit` (modelo), `secciones-estructura` (estructura y láminas de secciones), `presupuesto-obra` (cantidades y costo), `design` (láminas de presentación que acompañan la memoria).
