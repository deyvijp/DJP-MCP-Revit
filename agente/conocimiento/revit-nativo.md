---
nombre: Herramientas nativas de Revit para vistas, presentación y cómputos
siempre: no
cuando: el usuario pide vistas 3D, renders, calidad de imagen, estilos visuales, sombras, cámaras, láminas de presentación, esquemas de color, exportar imágenes o PDF, o cómputos de materiales para presupuesto
---

# Lo que Revit ya hace solo, y cómo pedírselo por API

Regla general: antes de dibujar nada a mano o de pedir a un modelo de imagen que "invente", preparar la vista perfecta con las herramientas nativas de Revit. Un modelo de imagen mejora una base exacta; no arregla una base mala.

## Vistas 3D

- Isométrica: `View3D.CreateIsometric(doc, tipo3d)`; perspectiva (cámara): `View3D.CreatePerspective(doc, tipo3d)`. Orientación con `SetOrientation(ViewOrientation3D(ojo, arriba, frente))`; `arriba` y `frente` perpendiculares. Para mirar una habitación desde arriba y el suroeste: frente (1, 1, −1), arriba (1, 1, 2).
- Caja de sección: `SetSectionBox(BoundingBoxXYZ)` + `IsSectionBoxActive = True`. Para una habitación: su caja más 0.35 m de margen (para que entren sus muros), del nivel a su altura. Ocultar la categoría `OST_SectionBox` en la vista.
- **Fase**: una vista nueva nace con la fase por defecto de su tipo; si los elementos están en una fase posterior, la vista sale vacía (solo la línea del nivel). Heredar siempre la fase (`VIEW_PHASE`) de la habitación o de la vista de planta de referencia.
- Ocultar en la vista 3D: niveles, rejillas, separaciones de habitación y habitaciones (`SetCategoryHidden`).
- Botón Pascore › Vistas › **3D Habitación** y `engine/vistas3d.py` hacen todo esto en un paso.

## Estilos visuales y calidad

- `DisplayStyle`: `Wireframe`, `HLR` (línea oculta), `Shading`, `ShadingWithEdges`, `FlatColors` (colores coherentes), `Textures`, `Realistic`, `RealisticWithEdges`, `Rendering`.
- Plantas y láminas técnicas: **HLR**. Presentación 3D: **Realistic** (materiales con textura) o **Textures**. En Sombreado la losa sale del color del material (gris) y la exportación va con el fondo del lienzo.
- Nivel de detalle: `vista.DetailLevel = ViewDetailLevel.Fine` (Alto) para presentación; `Coarse` (Bajo) para planos rápidos.
- Sombras proyectadas y ambientales: **la API no las enciende** (comprobado en Revit 2025 por tres vías). No hay miembro en el DLL; `GRAPHIC_DISPLAY_OPTIONS_SHADOWS` no existe en una `View3D` y en una plantilla es de tipo `None`; y el botón de la barra de vista, `ID_IMAGE_SHADOW_ON`, es un comando interno que `PostCommand` rechaza. La vía que funciona es una **plantilla de vista** con las sombras encendidas a mano una vez, que solo controla las opciones de visualización de gráficos: se copia entre proyectos con `ElementTransformUtils.CopyElements` y se aplica con `ViewTemplateId` (probado: pasa los ajustes y la vista conserva estilo y caja de sección). Pascore la trae de `recursos\Pascore_Presentacion_3D_<año>.rvt` con `vistas3d.asegurar_plantilla`. Por API sí se controlan la intensidad (`SunlightIntensity`, `ShadowIntensity`, enteros 0-100) y el sol (`SunAndShadowSettings`: `SharesSettings = False`, `StillImage`, `RelativeToView`, `Azimuth` y `Altitude` en radianes).
- Siluetas y bordes: `GetViewDisplayModel()` › `EnableSilhouettes`, `SilhouetteEdgesGStyleId` (estilo de línea; `<Líneas medias>` se busca por nombre, no hay categoría fija en la API), `SmoothEdges`; se aplica con `SetViewDisplayModel`.
- Vista de habitación tipo casa de muñecas: caja de sección con margen por los lados lejanos y cortada 3 cm **por dentro** de la habitación en los dos lados de la cámara. Así los muros cercanos no tapan el interior. Es lo que hace `vistas3d.habitacion_3d` (por defecto `cortar_cercanos=True`).
- Texturas: Realista solo pinta vetas si está instalada la biblioteca de imágenes de materiales de Autodesk; en este equipo no lo está y la madera sale en color plano. Por eso `vestir.py` usa colores del estudio y no busca materiales con textura.
- Materiales: en Realista solo se ve lo que el modelo tiene asignado. Un modelo con muros "por defecto" sale gris; asignar materiales del tipo (`WallType` › `GetCompoundStructure` › capas › `MaterialId`) o pintar caras (`Document.Paint`).
- Mobiliario que no aparece en 3D: la familia es solo de planta (símbolo 2D). Hay que sustituirla por una con geometría 3D antes de presentar.

## Exportar

- Imagen: `Document.ExportImage(ImageExportOptions)` con `SetViewsAndSheets`, `PixelSize`, `FitToPage`, PNG en `HLRandWFViewsFileType` y `ShadowViewsFileType`. **Revit exporta con el color del lienzo**: con tema oscuro sale fondo oscuro. Usar siempre `engine/exportar.py` (`vista_en_blanco`), que pone el lienzo claro un instante (`UIThemeManager.CurrentCanvasTheme`).
- PDF: `Document.Export(carpeta, ViewSet, PDFExportOptions)` (desde Revit 2022): `Combine`, `FileName`, `PaperFormat`, `ZoomType`, `HideCropBoundaries`, `HideScopeBoxes`, colores `ColorDepth`. Sirve para entregar el juego de láminas sin imprimir a mano.
- DWG: `Document.Export(carpeta, nombre, ViewSet, DWGExportOptions)` con la configuración de capas del estudio.
- Render nativo: la API no renderiza directamente; se puede lanzar el comando de la cinta con `PostCommand(RevitCommandId.LookupPostableCommandId(PostableCommand.Render))`, pero abre el diálogo y necesita a la persona. Para imágenes de presentación: vista Realista exportada + pase de imagen a imagen con un modelo de IA, manteniendo la capa de rótulos y cotas dibujada por nosotros.

## Presentación 2D

- Esquemas de color por habitación (relleno de color por nombre, uso o área): `ColorFillScheme` (API desde 2022) y `View.SetColorFillSchemeId(categoría OST_Rooms, esquema)`; leyenda con `ColorFillLegend.Create`.
- Plantillas de vista: `View.ViewTemplateId`; crear una plantilla del estudio y aplicarla a todas las plantas garantiza el mismo aspecto (escala, detalle, categorías, filtros).
- Filtros de vista (`ParameterFilterElement` + `View.AddFilter` + `SetFilterOverrides`): resaltar muros nuevos, un uso, un nivel.
- Región de recorte: `CropBoxActive`, `CropBox`; ocultar el borde con `CropBoxVisible = False`.
- Etiquetas de habitación: `NewRoomTag`; textos de área y N.P.T. con la convención del estudio (`rotular_espacios.py`).

## Cómputos para presupuesto

- Tablas de planificación por categoría: `ViewSchedule.CreateSchedule(doc, categoría)`; campos con `Definition.AddField(SchedulableField)`; filtros, orden y agrupación en `ScheduleDefinition`; totales con `ShowGrandTotal`. Columnas a medida con `engine/tablas.py`.
- Cómputo de materiales: `ViewSchedule.CreateMaterialTakeoff(doc, categoría)` da área y volumen **por material** (bloque, hormigón, pañete, pintura), que es lo que cubica un presupuesto de verdad. Exportar con `ViewSchedule.Export(carpeta, nombre, ViewScheduleExportOptions)` a texto/CSV para alimentar el presupuesto.
- Cantidades directas por API: `HOST_AREA_COMPUTED`, `HOST_VOLUME_COMPUTED` en muros, suelos y cubiertas; `ROOM_AREA`; `CURVE_ELEM_LENGTH`; puertas y ventanas por tipo (`SYMBOL_NAME_PARAM`, nunca `.Name` del tipo en IronPython).
- Fases: cantidades "nuevo" frente a "existente" con `PHASE_CREATED` / `PHASE_DEMOLISHED`: lo que se demuele también se cubica.
- Ensamblajes (`AssemblyInstance`) y partes (`PartUtils`) para despiezar un muro en sus capas cuando el presupuesto lo pide por capa.
