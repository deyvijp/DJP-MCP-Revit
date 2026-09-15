---
name: secciones-estructura
description: Secciones arquitectónicas y constructivas, cimentación (zapatas aisladas, vigas de amarre, columnas), planta de cimentación, detalles 1:20 y hojas en Revit 2025 vía MCP. Úsala cuando el usuario pida secciones "por cada lado", cortes, detalles de zapata o muro, planta de fundación, o cuando un proyecto sea "en zapata". Complementa a arquitecto-revit (distribución) y design (láminas).
---

# Secciones y cimentación en Revit (flujo probado 2026-09-06, "casa sobrina maria rodriguez")

## Postura profesional

**Normativa aplicable (PDF en `/opt/revit/NORMAS`):** R-001 sísmico, R-033 hormigón armado, R-027 mampostería estructural, R-028 acero, R-024 geotécnicos; y para el dibujo, **R-005**. De R-005 se derivan tres cosas que afectan a estas secciones:

- **Escalas admitidas** en dibujo arquitectónico: 1:1, 1:5, 1:10, 1:20, 1:50, 1:100, 1:200. No existe 1:25 ni 1:75. Un detalle constructivo va a **1:20**; una sección de vivienda a 1:50, y a 1:100 si no cabe.
- **Grosores (tabla 5.1)**, a 1:50 / 1:100: lo **cortado** 0.7 / 0.5 mm; aristas vistas 0.35 / 0.25; cotas y rótulos 0.25 / 0.18; ocultos a trazos 0.35 / 0.25; el plano de corte en planta 0.7 / 0.5; ejes 0.35 / 0.25. Es lo que separa una sección legible de un dibujo plano.
- **Acotación (7.2):** se acota en plantas, elevaciones **y secciones**. Una sección sin cadena vertical de niveles está incompleta.

El módulo `engine/normas_rd.py` tiene estos valores y `validar_juego_planos.py` los comprueba antes de entregar.

Se hace el modelo estructural y su representación completa; el dimensionado es **prediseño** con criterios habituales en República Dominicana (Reglamento R-001 MOPC, ACI 318) y queda rotulado "PREDISEÑO, VALIDAR ING. ESTRUCTURAL" en cada lámina. Las dimensiones del ingeniero de cabecera (cajetín) mandan cuando existan.

Supuestos por defecto (el usuario los aprobó para Casa Sobrina): columnas HA 0.30 × 0.30; zapatas aisladas 1.20 × 1.20 × 0.30 con fondo a 1.20 m bajo terreno natural; zapata combinada 1.20 × 2.50 cuando dos columnas quedan a menos de 1.5 m; vigas de amarre HA 0.25 × 0.40 con cara superior bajo la losa de piso; muros de bloque 0.20 confinados; losas 0.15; q_adm 1.5 kg/cm²; f'c 210, fy 4200.

## Antes de tocar nada

1. Copia de seguridad del `.rvt` (`cp … _BACKUP_antes_estructura.rvt`).
2. Inventario: niveles, vistas y hojas existentes, muros por nivel con sus ejes, losas (cotas Z), familias estructurales cargadas, materiales y patrones de relleno, tipos de texto y cota, cajetín. Detectar si el modelo tiene varias copias de la casa (aquí tres) y cuál es la definitiva (la que cortan las secciones existentes).
3. **Un solo agente escribiendo en Revit.** Si Codex u otro agente usa el mismo MCP, las respuestas se cruzan (llegó la salida de un script ajeno) y dos transacciones simultáneas corrompen el trabajo. Pedir al usuario que lo pause.

## Familias

- El proyecto puede traer `Pilar rectangular hormigón` (300 × 300) y `Hormigón-Viga rectangular` (duplicar tipo `250 x 400 mm`; parámetros `b`, `h`). La biblioteca de Revit 2025 instalada solo trae prefabricados: **no hay zapatas**.
- Zapatas: crearlas desde la plantilla `C:\ProgramData\Autodesk\RVT 2025\Family Templates\Spanish\Cimentación estructural métrica.rft` con `app.NewFamilyDocument`, una extrusión rectangular hacia abajo (nivel de referencia = cara superior), material hormigón, `FamilyManager.NewType`, `SaveAs` en `Documents\RevitMCP\familias` y `doc.LoadFamily`. Ya existen `Zapata_aislada_120x120x30.rfa` y `Zapata_combinada_120x250x30.rfa`.
- Coincidencias de nombres SIEMPRE con `startswith` ASCII (`"Pilar rectangular"`, `"Viga rectangular"`): los literales con tilde llegan corruptos a IronPython.
- `DB.ElementId(entero)` falla en Revit 2025 dentro de funciones ("expected BuiltInParameter"): usar `DB.ElementId(System.Int64(i))`.

## Estructura (una transacción)

- Nivel `Cimentación` a la cota del fondo de zapata (−1.30). Columnas: `NewFamilyInstance(punto, símbolo, nivel, StructuralType.Column)`, base = Cimentación + 0.30, tope = nivel de techo. Vigas: `NewFamilyInstance(línea, símbolo, Nivel 1, StructuralType.Beam)` y `STRUCTURAL_BEAM_END0/END1_ELEVATION = −0.30`. Zapatas: `StructuralType.Footing` en Cimentación con `INSTANCE_FREE_HOST_OFFSET_PARAM = +0.30`; la combinada se gira 90° si su lado largo va en Y.
- Columnas donde se cruzan muros portantes con luces ≤ 5 m; en marquesinas abiertas se aceptan 6 m con viga peraltada y se anota. Vigas de amarre bajo TODOS los muros de planta baja y en las líneas de columnas abiertas. Verificar después con cajas envolventes (zapata −1.30..−1.00, columna −1.00..techo, viga −0.70..−0.30).
- Ejes: `DB.Grid.Create` (números en X, letras en Y) y `Maximize3DExtents()` a ejes y niveles para que aparezcan en las secciones de la casa que toque.
- Material estructural: `STRUCTURAL_MATERIAL_PARAM` = "Hormigón, Moldeado in situ, gris" (id 9995 aquí).

## Secciones

- `ViewSection.CreateSection(doc, tipoSección, BoundingBoxXYZ)` con `Transform`: Origin en el plano de corte a media altura, BasisZ = dirección de vista, BasisY = Z, BasisX = derecha del papel = `(dy, −dx)` de la dirección. Caja: ancho de la casa + 2 m, Z de −2.2 a +8.2, profundidad 12 m (longitudinales) o 20 m (transversales). Escala 1:50, detalle fino.
- Cuatro cortes estándar: A‑A y B‑B longitudinales (uno por cada mitad de la casa, mirando hacia dentro), C‑C y D‑D transversales (zona de servicio/marquesina y zona de dormitorios). Ampliar las secciones existentes por abajo hasta la cimentación (`CropBox.Min.Y`).
- **Terreno**: no usar un suelo de tierra (oculta la cimentación y su patrón de modelo se ve como baldosas). Usar una región rellena por sección, tipo `MCP Terreno` (patrón de dibujo "Tierra" id 158731, `IsMasking = True`), polígono desde −0.40 (bajo la losa del solar) hasta el fondo del recorte, con **huecos** para cada elemento estructural que el plano corta (caja ∩ plano), fusionando cajas solapadas. Así el terreno oculta lo que queda detrás del corte y deja ver lo cortado, como en obra.
- Hatch de materiales por vista (`SetCategoryOverrides`): muros → "Albañilería - Bloque de hormigón" (7607); losas, escaleras, columnas, vigas, zapatas → "Hormigón" (117773). Ocultar `OST_Sections` (las marcas de las otras secciones ensucian), mostrar niveles y ejes.
- Cotas: cadena de ejes perpendiculares arriba (`NewDimension(vista, línea, ReferenceArray(Reference(grid)))`, tipo "Diagonal centímetros" 24232) más la total; cadena de niveles a la derecha con `Reference(level)`. Marcar todo lo creado con Comentarios = "MCP" para poder regenerarlo.
- Nombres de estancias: se toman de las notas de texto de las plantas (el modelo no tiene habitaciones), se proyectan al corte si quedan entre 0 y 6 m detrás del plano y se escriben a +1.5 m del nivel. Nota de especificación estructural abajo a la izquierda.

## Planta de cimentación, detalle y hojas

- `ViewPlan.Create(doc, tipo "Plano estructural" 902, nivel Cimentación)`, rango de vista: corte a +0.40, fondo −0.50; ocultar suelos, mobiliario, puertas, ventanas. Tabla `ViewSchedule.CreateSchedule(OST_StructuralFoundation)` con Familia y tipo, Recuento, Nivel, Volumen, no detallada.
- Detalle 1:20: `ViewSection.CreateCallout(doc, sección padre, tipo "Vista de detalle" 904, p1, p2)` alrededor de una zapata cortada; misma región de terreno y overrides; notas de armado (parrilla Ø1/2" @ 0.15, 4Ø5/8" + estribos Ø3/8", viga 4Ø1/2", losa 0.10 con malla, solado 0.05, relleno compactado). Ø = `unichr(216)`.
- Hojas: `ViewSheet.Create(doc, cajetín)` (aquí "MARCO PROMOTORA ELIAN 24 X 36"), `Viewport.Create` en fracciones de la caja del cajetín, `ScheduleSheetInstance.Create` para la tabla. Numeración continua (06, 07, 08).

## Lecciones de la primera ejecución (2026-09-06)

- Los `TextNote` no tienen parámetro Comentarios (`get_Parameter` devuelve None): no marcar anotaciones por comentario; usar **tipos de texto propios** (`MCP 2.5 mm opaco`, `MCP 2.5 mm recuadro`) y borrar por tipo al regenerar. En las vistas creadas por nosotros todo texto es nuestro.
- Texto sobre hatch no se lee (usuario): rótulos con **fondo opaco** (`TEXT_BACKGROUND = 0`) y **línea de referencia** (`tn.AddLeader(TNLT_STRAIGHT_L)`, `leader.End`, `leader.Elbow`) apuntando al elemento cortado; la nota general corta y en recuadro (`TEXT_BOX_VISIBILITY = 1`) en la esquina inferior izquierda; nunca un bloque largo de especificaciones dentro del dibujo.
- Nombres de estancias: solo los que el plano corta (0 a 2.5 m detrás), 2.5 mm, opacos, y con control de colisión horizontal (ancho ≈ caracteres × 0.62 × 2.5 mm × escala); si dos chocan se conserva el más cercano al plano ("nombres encima no podemos permitirlo").
- Región de terreno: los bucles de una misma `FilledRegion` no pueden tocarse; **una región por banda horizontal** (entre cotas de los elementos cortados), cada banda con sus tramos libres entre huecos; líneas de contorno invisibles. Fusionar cajas envolventes deja rectángulos vacíos: no hacerlo.
- El detalle de zapata se saca de una **sección propia por el eje de una columna** (no de una llamada sobre otra sección, que cortaba la zapata descentrada sin columna); notas fuera del recorte (u = ±1.7…3.3 m) con líneas de referencia; cota vertical con referencias de caras (`Options.ComputeReferences = True`, `PlanarFace.Reference` de zapata, viga y losa) → 0.30 / 0.30 / 0.40 / 0.30.
- Planta de cimentación: plano de corte a +0.75 sobre el nivel de cimentación para cortar las vigas de amarre (si no, no se dibujan); marcas Z1/Z2 como texto junto a cada zapata y `ALL_MODEL_MARK`; tabla agrupada por "Familia y tipo" (`AddSortGroupField`) con anchos de columna (`GridColumnWidth`).
- `DB.ElementId(int)` dentro de funciones resuelve a `BuiltInParameter` en Revit 2025: usar `System.Int64`.
- Respuestas cruzadas del MCP mientras Codex trabajaba en el mismo Revit: pausar cualquier otro agente antes de escribir.

## Revisión obligatoria

Exportar cada sección y hoja, mirar por cuadrantes: cimentación visible y cortada donde toca, terreno opaco detrás, hatch en muros y hormigón, niveles y ejes con sus cabezas, cotas legibles, textos sin solaparse con muebles, nota de prediseño presente. Guardar solo cuando todo pase (`doc.Save()`), nunca los otros documentos abiertos.

## Relación con otras skills

`arquitecto-revit` (distribución y modelo), `presupuesto-obra` (las zapatas, columnas y vigas creadas aquí alimentan el capítulo de hormigón armado vía `cantidades.py`), `memoria-descriptiva` (lee `engine/estructura_<slug>.json` para describir la cimentación), `design` (láminas de presentación).

## Regla de guardado (obligatoria)

`doc` en `execute_revit_code` es el documento ACTIVO de la UI y el foco cambia entre llamadas (abrir/activar documentos, crear vistas, exportar). **Nunca** `doc.Save()` ni transacciones sobre `doc` a secas: resolver por título en cada llamada y comprobar antes de guardar:

```python
docs = {d.Title: d for d in uidoc.Application.Application.Documents}
D = docs["<titulo>"]; assert D.Title == "<titulo>" and D.Title not in ("PLANTA CASA 32 ITALIANO", "APARTAMENTO FACHADA")
D.Save()
```

Archivos que jamás se guardan: `PLANTA CASA 32 ITALIANO.rvt`, `APARTAMENTO FACHADA.rvt`. Incidente 2026-09-06: un `doc.Save()` destinado al solar guardó la casa modelo (sin cambios de contenido, respaldo `.0002.rvt`).

## Secciones, detalles y hojas por código: lo que hay que saber

Aprendido montando 12 secciones, 4 detalles y 7 hojas en el proyecto de Promotora Elián (3 casas en un mismo archivo, Revit 2024). Cada punto costó al menos un intento fallido.

### Crear la sección

`ViewSection.CreateSection(doc, vftId, bbox)` con un `Transform` donde `BasisX = dirVista.CrossProduct(XYZ.BasisZ)`, `BasisY = XYZ.BasisZ`, `BasisZ = BasisX.CrossProduct(BasisY)`.

- **Revit reancla la caja**: al crear la vista mueve el origen a una esquina y puede invertir `BasisX`. El `Min/Max` que pasaste deja de significar lo que creías y la sección sale descentrada, mostrando solo una franja del edificio. **Siempre** reajustar el recorte después de crear, calculando en coordenadas reales:
  ```python
  cb = v.CropBox; tr = cb.Transform
  ox, oy, oz = tr.Origin.X*M, tr.Origin.Y*M, tr.Origin.Z*M
  l0 = (h0 - ox) * tr.BasisX.X      # transversal (eje horizontal = X del mundo)
  l1 = (h1 - ox) * tr.BasisX.X      # en longitudinal usar (h - oy) * tr.BasisX.Y
  nb = DB.BoundingBoxXYZ(); nb.Transform = tr
  nb.Min = DB.XYZ(min(l0,l1)*FT, (z0-oz)*FT, cb.Min.Z)
  nb.Max = DB.XYZ(max(l0,l1)*FT, (z1-oz)*FT, cb.Max.Z)
  v.CropBox = nb
  ```
- `View.ViewDirection` apunta **hacia el observador**, no hacia donde se mira. Si quieres mirar al norte, pasa `XYZ(0,-1,0)`. Comprobarlo siempre exportando una imagen.
- **El recorte de anotación**: `VIEWER_ANNOTATION_CROP_ACTIVE = 1` y `GetCropRegionShapeManager()` con holgura (0.9 m en secciones, 2.2 m en detalles). Sin esto el viewport en la hoja sale 4 veces más ancho de lo que toca, porque las anotaciones lejanas estiran la vista.
- Ocultar en cada sección `OST_Sections`, `OST_Elev`, `OST_Callouts` y `OST_Grids`: las marcas de las otras secciones del archivo aparecen a decenas de metros y descuadran el encuadre.

### Niveles y cotas verticales

- Los niveles **deben verse** en la sección o la cota apoyada en sus referencias no se dibuja.
- **Nunca `Maximize3DExtents()`**: extiende los niveles por todo el solar y estropea el encuadre de todas las vistas. Usar extensión por vista:
  ```python
  l.SetDatumExtentType(DB.DatumEnds.End0, v, DB.DatumExtentType.ViewSpecific)
  l.SetDatumExtentType(DB.DatumEnds.End1, v, DB.DatumExtentType.ViewSpecific)
  l.SetCurveInView(DB.DatumExtentType.ViewSpecific, v, linea)
  ```
- **Orden importante**: crear las cotas de nivel *después* de fijar las extensiones. Si cambias las extensiones luego, Revit borra las cotas por referencia inválida y no avisa.

### Cotas horizontales y detalles ampliados

La línea de localización de un muro no sirve como referencia de cota. Hay que sacar las **caras** de la geometría:
```python
op = DB.Options(); op.ComputeReferences = True; op.View = vista
for w in muros:
    for obj in w.get_Geometry(op):
        if isinstance(obj, DB.Solid):
            for f in obj.Faces:
                if isinstance(f, DB.PlanarFace) and abs(f.FaceNormal.Z) < 0.2 and f.Reference:
                    ...   # filtrar por normal (±X o ±Y) y por posición dentro del recorte
```
Deduplicar por posición (2 cm) y ordenar antes de montar el `ReferenceArray`. Así salen cadenas correctas (0.20 / 2.11 / 0.80...).

Los detalles de cocina y baños se crean con `ViewSection.CreateCallout(doc, planoId, vftId, p1, p2)` a 1:25. Si el tipo de vista da "Callouts of the supplied ViewFamilyType are not allowed in the parent view", probar con otro `ViewFamilyType` (Detail o FloorPlan): depende de la vista padre.

### Rótulos de espacio y notas de material

- Si el modelo no tiene habitaciones de Revit (habitual en archivos heredados), los nombres se leen de los **textos que el autor puso en las plantas** y se reproyectan sobre la sección.
- Rotular solo lo que el corte atraviesa: banda de ±2.6 m respecto al plano de corte, y descartar los que caigan a menos de 1.6 m entre sí en el mismo nivel para que no se solapen.
- Tamaño 2 mm para los espacios y 1.8 mm para las notas: el usuario pide expresamente que no tapen el dibujo.
- Las notas de material van **junto a su elemento** con directriz corta. Ponerlas todas en una columna lateral hace que las directrices crucen el dibujo entero y queda ilegible.

### Hojas

- Medir el marco real: `titleblock.get_BoundingBox(hoja)`. Los tipos de un mismo cajetín (A0 portrait, A1, A3...) tienen la geometría en sitios distintos, así que las coordenadas del editor de familia no valen para colocar viewports.
- La franja del cajetín ocupa el 13,5 % derecho: el dibujo se centra en el resto.

### Ejes y cortes en las plantas

Las líneas de sección cruzan todas las plantas y parecen ejes. Regla del estudio: **se ven solo en la planta arquitectónica** (la de la hoja 02); en el resto, incluida la dimensionada, ocultar `OST_Sections` y `OST_Grids` por vista. Identificar la planta arquitectónica por las vistas colocadas en esa hoja, no por el nombre.

### Alinear un cajetín heredado

1. Abrir la familia con `doc.EditFamily(family)` y leer las líneas para deducir la retícula de celdas (verticales y horizontales).
2. Los rótulos de cabecera a la izquierda con margen fijo; los nombres y cargos centrados en la celda.
3. `TextNote.Width` marca la caja de ajuste, **no** el ancho de las letras: `get_BoundingBox` devuelve esa caja. Ajustar `Width` al ancho de la celda antes de centrar, y solo reducir el tipo de texto si las letras siguen saliéndose.
4. Recargar con `fd.LoadFamily(d, opciones)` implementando `IFamilyLoadOptions` (`OnFamilyFound` devuelve `True, True`). Sin opciones lanza "Family loading failed".

### Transacciones

Un ayudante `tx(nombre, fn)` debe devolver **True si se confirmó**, no el valor de `fn()`: una función sin `return` devuelve `None` y se cuenta como fallo aunque todo haya ido bien (así se perdieron 63 elementos de estructura en un intento).


## Montaje y encaje de las hojas

El módulo `engine/laminas.py` monta el juego completo (extensión de niveles, limpieza de anotación abandonada, cotas verticales, notas de material, línea de título del viewport y reparto de vistas en la hoja). Las trampas están documentadas en la skill `arquitecto-revit`, sección «Montaje de láminas»; la que más tiempo cuesta es que **`FilteredElementCollector(doc, vista.Id)` devuelve 0 elementos de modelo si la vista no se ha dibujado nunca**, y la que más daño hace es que **los elementos pueden estar ocultos uno a uno en la vista** y la lámina sale vacía sin que ningún contador avise. Exportar la imagen y mirarla antes de entregar.
