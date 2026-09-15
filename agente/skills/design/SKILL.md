---
name: design
description: "Presentación visual de proyectos hechos con el motor de Revit: láminas de planta tipo render cenital (claro, oscuro de lujo, gráfico de muros de color), estudio de referencias de Pinterest/Instagram (Sthaayi, CM2), y más adelante recorridos 3D. Úsala cuando el usuario pida \"una imagen como esta\", una lámina para el cliente, un plano renderizado, branding sobre la planta, o pregunte cómo lograr un estilo visual visto en redes."
---

# /design · Presentación visual de plantas

Convierte una opción construida por `op_engine` en una lámina de cliente. Revit no renderiza por API (no hay sombras ni oclusión exportables), así que el flujo es: **Revit aporta el mobiliario real** (vista 3D cenital exportada sin suelos, fondo blanco) y **`engine/presentacion.py` genera** suelos, muros, agua, sombras, vegetación, etiquetas, cotas y marca. El resultado es un render estilizado fiel a la geometría, no fotorrealismo de V-Ray ni IA: decirlo cuando el usuario compare con esas referencias.

## Catálogo de láminas (nombre de cada producto; usuario: "son plantas diferentes, debemos ponerle un nombre a cada una")

| Código | Nombre para el cliente | Qué es | Cómo se produce | Archivo |
|---|---|---|---|---|
| **PA** | Planta arquitectónica | Plano técnico: muros, puertas, ventanas, cotas, etiquetas de estancia. | Vista de planta de Revit (`Nivel 1/2`), exportada. | `<Proyecto>_N1_PA_arquitectonica.png` |
| **PAM** | Planta amueblada | La PA con el mobiliario en símbolo de línea, sin texturas. | Vista de planta de Revit en línea oculta con mobiliario. | `<Proyecto>_N1_PAM_amueblada.png` |
| **PG** | Planta gráfica | Muros de un color de acento sobre fondo liso, mobiliario en línea blanca, sin cotas, con marca (estilo Sthaayi 2D). | `presentacion.py … grafico <teal|naranja|marron|blanco|dorado> "Marca"` | `<Proyecto>_N1_PG_grafica_<acento>.png` |
| **P3D‑C** | Planta 3D clara | Render cenital de día: muros blancos con volumen (sombra proyectada, oclusión en la base y canto), suelos texturizados, mobiliario, vegetación, agua, cotas y área. | `presentacion.py … claro` | `<Proyecto>_N1_P3D_clara.png` |
| **P3D‑N** | Planta 3D nocturna | Igual que la clara en clave oscura de lujo: mármol, madera oscura, agua luminosa. | `presentacion.py … oscuro` | `<Proyecto>_N1_P3D_nocturna.png` |

Nombres correctos en arquitectura: *planta arquitectónica* (técnica), *planta amueblada / de distribución* (con mobiliario), *planta de presentación o renderizada* (materiales y sombras), *planta 3D / 3D floor plan / cutaway top view* (muros con altura y sombra, como las referencias de Pinterest, Sthaayi y CM2), *planta gráfica / stylized floor plan* (muros de color y línea blanca).

**Efecto de volumen de los muros (P3D)**: `presentacion.py` lo simula sin motor de render con tres capas sobre la unión de muros: oclusión ambiental en la base (dilatación 0.10 m + desenfoque, 30 %), sombra proyectada hacia abajo‑derecha (desplazamiento 0.16 m, 42 %) y un canto inferior‑derecho más oscuro (0.035 m) con un velo claro en el borde superior‑izquierdo (luz desde arriba‑izquierda). Parámetro `volumen` en `STYLES` (1.0 claro, 0.8 nocturna, 0.7 gráfica).

## Estilos disponibles (`presentacion.py … <estilo> [acento] ["Marca | línea 2"]`)

| Estilo | Referencia que lo originó | Qué hace |
|---|---|---|
| `claro` | Pinterest "GROUND FLOOR PLAN / AREA" (fondo gris perla, muros blancos, madera clara) | Muros blancos con borde fino, madera de tablas, piedra en terrazas y baños, césped, agua con cáusticas, sombra del volumen y de cada mueble, etiquetas NOMBRE + "ancho X fondo" en cm, cadenas de cotas finas por las cuatro fachadas, título serifa y área techada. |
| `oscuro` | Sthaayi Design Lab (piscina luminosa) y CM2 (mármol negro, LED cálido) | Fondo carbón, muros negros con borde dorado tenue, mármol oscuro con vetas, madera oscura, agua azul luminosa, mobiliario integrado, mismas etiquetas y cotas. |
| `grafico` | Sthaayi 2D: muros teal / naranja / marrón / blancos sobre fondo oscuro con mobiliario en línea blanca | Muros de color plano sin borde, suelos planos, mobiliario como dibujo de líneas blancas (bordes del render), solo nombres en versalitas, sin cotas, bloque de marca abajo a la derecha. Acentos: `teal`, `naranja` (fondo azul), `marron` (fondo chocolate), `blanco`, `dorado`. |

## Flujo (todo en `C:\Users\deyvi\Documents\RevitMCP\engine`)

1. Opción construida y validada (`arquitecto-revit`); existe `built/opNN.json`.
2. Vista 3D cenital por nivel (una vez; Cerromar: "MCP Presentacion N1" id 366493, "MCP Presentacion N2" id 367176): `View3D.CreateIsometric` + `SetOrientation(eye arriba, up +Y, forward −Z)`; caja de sección = envolvente ± 0.3 m, Z desde **cota del nivel + 0.05** hasta cota + 2.1 (más bajo deja ver las coronaciones de los muros y el mobiliario del nivel inferior; la escalera la dibuja el script); `Realistic`, detalle fino; fondo blanco `SetBackground(ViewDisplayBackground.CreateGradient(blanco×3))`; ocultar Levels, Grids, SectionBox, Rooms, RoomTags, TextNotes, Sections, RoomSeparationLines, Viewers, **Floors, Planting, Site**.
3. Exportar la capa: `ImageExportOptions` (`SetOfViews`, PNG, `FitToPage`, PixelSize 4000) → `export/layer_NX.png`.
4. Volcar elementos: `dump_elems.dump(D, DB, opt, ox, oy, W, H, z_nivel)` → `built/opNN_elems.json` (ventanas, puertas con bisagra y sentido, coches, árboles, macetas; filtra por la base del elemento).
5. Montar: `/usr/bin/python3 presentacion.py export/layer_N1.png built/op12.json built/op12_elems.json "Planta Nivel 1" salida.png claro` (CPython con PIL y numpy; el `python3` del venv no tiene PIL). Entregar en `Downloads\<proyecto>_laminas\` con nombre `Proyecto_Nivel_N_<estilo>.png`.
6. Revisar la imagen con la lista de abajo antes de entregar.

## Cómo calibra y dibuja `presentacion.py`

- Fondo del render = color más frecuente (el blanco). Ojo: calcular la clave de color en int64 (en int16 desbordaba y la máscara salía toda a 1 → suelos invisibles). Caja de contenido = cara exterior de los muros perimetrales (eje ± 0.115) → escala metro/píxel. La esquina de la imagen no vale: la cerca llega al borde.
- Muros desde la spec construida (fachada 0.23, tabique 0.085, barandilla, cerca); hueco en puertas; frentes de clóset/vestidor no son muros. Los vacíos se pintan de fondo **después** del mobiliario (si no, se ve el nivel de abajo).
- Suelos procedurales por estancia; agua con cáusticas; sombra del volumen y sombra suave de cada mueble (máscara desplazada y desenfocada).
- Etiquetas con halo; verticales en piezas estrechas. Cotas: línea fina, ticks oblicuos; cadena por fachada + total.

## Detalles que se escapaban (revisión del usuario 2026-09-06: "mira los detalles bien")

Revisar SIEMPRE la lámina por cuadrantes a resolución real, no solo la miniatura. Lo que falló y cómo quedó resuelto en `presentacion.py`:

- Etiquetas pisando muebles → búsqueda del punto más libre de la estancia sobre la máscara de ocupación (mobiliario + coches + árboles + macetas); letra reducida cuando el nombre no cabe (Cuarto de bombas).
- Ventanas como "tubos" fuera del muro → se dibujan por punto + normal del muro con el ancho real (caja a lo largo del muro; el parámetro de tipo no es fiable), dentro del espesor: hueco + tres líneas de vidrio + jambas.
- Correderas a terraza/balcón invisibles → vano entre estancia interior y exterior = puerta corredera de vidrio (dos hojas desfasadas).
- Hojas de puerta duplicadas y caras cortadas amarillas del render → la máscara de mobiliario borra bandas de muro (±0.17), cajas de puertas y ventanas y píxeles amarillo saturado.
- Cerca asomando en marrón → cerca a 0.23 y todo lo que no es estancia construida vuelve al fondo (también tapa la cerca del nivel inferior vista desde el N2).
- Escalera invisible o cortada por la caja → tramos y descansos volcados desde Revit (`GetStairsRuns`, `GetStairsPath`, `ActualRisersNumber`) y dibujados con peldaños y flecha de subida.
- Cota total inferior pisando el título → margen inferior 4.3·escala.
- Agua "de manchas" → cáusticas de frecuencia alta y umbral alto.
- Muros sin continuidad en esquinas y encuentros en T (usuario) → los tramos NO se dibujan uno a uno con su borde: se acumulan en una máscara única (cada tramo prolongado medio espesor), se rellena la unión y se traza UN solo contorno (máscara menos su erosión) después de abrir ventanas y correderas; el vidrio y las hojas van encima.
- Lavabo cortado (usuario: "¿por qué se corta?") → el trazo 2D de la familia sobresale de su caja 3D; el recorte de la capa de sanitarios usa ahora 0.12 m de margen y borra las bandas de muro (0.16) que entren en ese margen.
- Coches "de juguete" (usuario: "mira el símbolo de esos carros jeje") → se usa el dibujo en planta real de la familia `CAR_BMW`: vista de planta "MCP sprite coche" (duplicado de Nivel 1, HLR, escala 1:20, recorte a un coche, suelos/muros ocultos) exportada a 2400 px y convertida en `engine/assets/car_top_lines.png` + `car_top_body.png` (frente hacia +Y, 921 px/m). `presentacion.py` lo escala a la caja real, lo gira según `facing`, pinta carrocería, líneas y sombra. Cualquier otro símbolo que Revit dibuje bien en 2D (motos, bicis) se puede convertir igual en sprite.

## Librería propia de símbolos (`engine/simbolos.py`, 2026-09-06: "esos muebles no son apropiados")

El mobiliario del render 3D (camas como bloques, sofás como cajas) se sustituyó por símbolos de planta dibujados por código, orientados con la instancia real de Revit (`dump_elems` → `furniture`: familia, caja, `facing`, `hand`, parámetros de la encimera). Tipos: cama (cabecero, almohadas, edredón con doblez), mesita con lámpara, sofá (respaldo, brazos, cojines), butaca, silla, mesa redonda con 4 sillas, comedor de 6, mesa de centro de vidrio, armario con barra y perchas, credenza, TV, lavadora, nevera, fuegos, encimera en L con fregadero y grifo (esquina en la caja más cercana al punto de inserción, `Ubicacion de fregadero`), tumbona, escritorio. Paletas por estilo en `PAL`; en `grafico` solo línea. Cada símbolo se dibuja con el respaldo hacia +Y y se gira según `BACK[familia] × facing` (tabla medida en Revit con la geometría alta: Bed/T70/Talenti/Poltrona/17/Silla comedor = +facing; M_Silla-Breuer, armarios y TV = −facing). La capa 3D de Revit queda solo para familias sin símbolo. Para añadir una familia: `kind_of` + `BACK` + (si hace falta) un `kind` nuevo en `draw`.

### Vegetación y agua en el mismo lenguaje (usuario: "árboles y piscina no están homologados a esos estilos")

Árboles, macetas y agua son también símbolos de `simbolos.py` (`tree`, `plant`, `water`) con paleta por estilo (`VEG`, `WATER`): copa festoneada con radios y tronco, tiesto con follaje, agua con base degradada hacia el borde y líneas discontinuas de oleaje; en `grafico` solo línea. Las familias RPC (macetas `3d_flower`, árboles `M_RPC`, coches) se excluyen siempre de la capa 3D, y en las vistas de capa están ocultas las categorías FurnitureSystems, Planting, Entourage y Site: el render de un RPC deja elipses grises fuera de su caja.

### Mobiliario "con su estilo" en la P3D (usuario: "cada planta lleva mobiliario con su estilo")

En P3D clara y nocturna los símbolos se sombrean como render: relleno con luz arriba‑izquierda, sombra interior abajo‑derecha y grano de tela (`simbolos._rr` con `soft=True`), embozo y pliegues en el edredón, hendiduras entre cojines, alfombra bajo cada cama (0.5 a los lados, 0.7 a los pies) y bajo el grupo sofá + mesa de centro (`simbolos.rug`), cortina ondulada en la cara interior de las ventanas de dormitorios y salas. En PG todo queda en línea (sin relleno, sin alfombras ni cortinas). Referencia: C/R Ingeniería (Pinterest, 264 likes): muros oscuros, madera clara, textil claro, cotas en cm con el espesor de muro (15).

### Planta 3D axonométrica (P3D‑AX, referencia "Noman"): lo que da Revit y lo que no

Vista "MCP Axonometria N1" (id 367433): `View3D` con `forward = (−0.30, 0.75, −0.60)`, caja de sección con Z de −0.10 (para incluir los suelos; a 0.05 se cortan) a 1.5 m, Realistic, fondo blanco. Da la geometría real en axonometría con materiales planos: muros, mobiliario 3D, escalera. NO da la iluminación, sombras suaves, cortinas ni vegetación de la referencia: eso exige Twinmotion/D5/Lumion (sección Recorridos 3D). Ofrecerla como paso intermedio, no como equivalente.

## Librería de mobiliario para las láminas (petición del usuario 2026-09-06: "buscar la mejor librería, hará la diferencia")

Tres fuentes, de mejor a peor control:

1. **Símbolos 2D de las propias familias de Revit** (lo que ya se usa para coches y sanitarios): una vista de planta HLR por nivel con solo la categoría deseada ("MCP sanitarios N1/N2", id 367205/367215, escala 1:25, muros visibles para calibrar) exportada a 4000 px; `presentacion.py` recorta cada aparato por su caja (`dump_elems` → `plumbing`), cierra las líneas, rellena el cuerpo y pinta la línea. Los sanitarios en 3D salían con cromo y sombras negras; en 2D salen limpios. Extender a cualquier categoría que se vea mal en 3D (cocina, lavadora, TV) es cuestión de volcar sus cajas y hacer otra vista HLR.
2. **Cutouts PNG en planta (render)**: para el estilo claro/oscuro tipo render, packs de vista cenital con sombra: Vecteezy (furniture top view PNG, licencia libre), CleanPNG, PNGEgg/PNGWing, AGCAD Designs (coches, árboles, mobiliario). Guardarlos en `engine/assets/<tipo>.png` con su tamaño real en un `.json` (como `car_top.json`) y mapearlos por familia en `presentacion.py`. Comprobar licencia antes de usarlos en entregas comerciales.
3. **Mejores familias RFA** (mejoran el modelo, no solo la lámina): RD Studio (packs de baño con líneas simbólicas limpias en planta), BIMobject, BIMsmith Market, revitfamiliesfree.com, libraryrevit.com, bimshares.com. Descargar a `Documents\RevitMCP\familias` y el motor las carga solo; luego actualizar `design_rules.json` → `familias` y la tabla de orientación de `arquitecto-revit`.

## Lista de revisión

- [ ] Todas las estancias con textura y etiqueta; texto sin pisar muebles clave.
- [ ] Muros continuos; puertas con hoja y arco; ventanas como doble línea en fachada.
- [ ] Piscina con agua; coches en la marquesina; árboles y macetas verdes; nada del nivel inferior visible en vacíos.
- [ ] Cotas coherentes con `size`; título, área y marca correctos.

## Lo aprendido de las referencias (estudio 2026-09-06)

- **Sthaayi Design Lab (Kerala)**: dos familias. (a) Gráfico 2D: fondo liso (carbón, azul, chocolate), muros en un solo color de acento (teal, naranja, blanco, gris cálido), mobiliario y sanitarios en línea blanca fina, nombres en versalitas dentro de cada pieza, vegetación en gris claro dibujada, sombra suave del volumen, marca abajo. (b) Render oscuro de lujo: mármol negro, agua turquesa luminosa, vegetación saturada, LED cálido en remates.
- **CM2 architects (Kerala)**: render cenital nocturno (3ds Max + V-Ray/Corona o D5/Lumion): tiras LED emisivas cálidas (3000–3500 K) en la coronación de muros, luces IES en cabeceros y baños, suelo de mármol negro con reflejo, fondo negro sólido, marca vectorial, coches con sombra de contacto, etiquetas de carpintería W1/W5/KW/MD/D1 y orientación al canal. Nuestro equivalente: estilo `oscuro` + etiquetas de carpintería (pendiente: volcar `Mark` de puertas y ventanas en `dump_elems` y pintarlo junto al hueco).
- Factor común de todas: la planta flota sobre un fondo liso con sombra, cada pieza lleva su nombre dentro, el mobiliario es real y completo (nunca una pieza vacía), y el exterior está vivo (plantas, agua, coches).

## Acabado fotorrealista por IA (P3D‑IA) — por qué ChatGPT "lo hace" y nosotros no

El usuario llevó nuestra P3D a ChatGPT y obtuvo un render fotorrealista. Eso es un modelo generativo de imágenes (imagen→imagen): repinta con texturas e iluminación aprendidas, no dibuja el plano. Nosotros producimos la geometría exacta; el acabado de IA es una **capa final opcional** sobre nuestra lámina, nunca la fuente. Riesgos vistos en el ejemplo del usuario: la IA movió y cambió muebles (sofá del balcón → comedor), quitó cotas y símbolos, alteró puertas y añadió vegetación no modelada. Regla: la P3D‑IA se entrega junto a la P3D exacta y se revisa contra ella; si cambia distribución, no se entrega.

Flujo: `/usr/bin/python3 engine/restyle_ai.py <lamina P3D> <salida> claro|nocturno` (OpenAI `gpt-image-1`, endpoint `images/edits`, prompt que exige conservar distribución y etiquetas; reduce a 2048 px y restaura tamaño). Requiere `OPENAI_API_KEY` en el entorno o en `Documents\RevitMCP\.env`. Alternativas si se prefiere no depender de OpenAI: Stability (img2img con ControlNet para respetar líneas), o un render real con Twinmotion/D5 (sección siguiente), que sí es fiel a la geometría.

## Cotas en vistas inclinadas

Las cadenas de cotas deben seguir la proyección de la planta: líneas paralelas a los ejes proyectados correspondientes y auxiliares que partan de las esquinas o caras realmente acotadas. No superponer un marco de cotas ortogonal de una vista cenital sobre una casa en perspectiva. Conservar los valores reales del modelo, sin recalcular medidas a partir de píxeles deformados. Para cotas exactas usar la misma transformación o cámara que la geometría y componerlas de forma determinista. Si solo hay un render IA, la alineación visual no certifica precisión métrica. Revisar extremos, paralelismo y correspondencia con la planta antes de aprobar.

## Fidelidad al modelo en renders de presentación

Cuando el usuario exige conservar medidas y evitar choques, distinguir geometría del modelo, holguras verificadas y parecido visual del render. La conexión MCP por sí sola no demuestra estas condiciones. No declarar «sin colisiones» a partir de una imagen ni dar una imagen generativa por geométricamente exacta.

- Fijar opción, nivel y entrada: Casa Cerromar opción 12 = N1; opción 13 = N2. Una referencia estética aporta cámara, luz y materiales; la distribución procede del proyecto.
- Si se exige geometría exacta, priorizar un render de la geometría exportada del modelo y mantener cotas y etiquetas como capa determinista. Comprobar qué motor de render está realmente disponible antes de prometer resultados. Si el alcance es solo imágenes, conservarlo y comunicar su límite de fidelidad.
- Cuando esté autorizada la consulta geométrica, resolver Plano_10_Opciones por título y recoger ids, posiciones, orientación, tamaños y huecos de la opción y nivel. Las cajas envolventes detectan candidatos a colisión; comprobar sólidos cuando proceda. Revisar aparte barridos y circulación con el validador del core. Documentar lo realmente comprobado.
- Revisar la salida por cuadrantes a resolución nativa contra la entrada exacta: contar sillas, sofás, tumbonas, coches y plantas; comprobar mesas, TVs/credenzas, cocina, sanitarios, peldaños, huecos, bisagras y textos. Escalar una salida no recupera detalle ni precisión.
- Si falla, un único segundo intento con «preserve every line and every object of the input drawing exactly». Si persisten diferencias, guardar con sufijo `_descartada.png`, explicar los cambios en QA_P3D_IA.md y detener la iteración generativa. No cambiar el modelo para ajustarlo a la IA.
- Guardar imágenes y QA en la carpeta indicada por el usuario y verificar su existencia. Comunicar si son propuestas o entregas aprobadas. Informar si se usó generación integrada sin proporcionar una clave de API; una llamada exitosa no prueba las condiciones comerciales del plan.

Lección comprobada con opción 12: el primer intento quitó la maceta del deck, abrió la cerca frontal y cambió la cota del cuarto de bombas; el segundo añadió sillas al comedor y un hueco en el cuarto de bombas. Un prompt más estricto no aseguró fidelidad. Las skills y el MCP permiten detectar y rechazar alteraciones, sin garantizar que el generador nunca las produzca.

## P3D‑Blender y video (flujo de Codex, 2026-09-06, asumido por nosotros)

Es la vía correcta para el render de planta 3D y los videos: geometría real de Revit renderizada con Cycles, sin depender de Revit para la luz.

- **Blender como módulo de Python** (`bpy 4.5.3`), persistente en `/opt/revit/tools/blender_py` (PYTHONPATH) con libs de sistema en `/opt/revit/tools/blender_libs/usr/lib/x86_64-linux-gnu` (LD_LIBRARY_PATH); intérprete `/usr/bin/python3.11`. La GPU (RTX 4070 Ti) aparece en Cycles como CUDA/OptiX. No hay `ffmpeg` en el sistema, pero Blender codifica MP4 (H.264) por sí mismo.
- **Scripts** en `/opt/revit/tools/revit_video/`: `export_meshes.py` (IronPython dentro de Revit: triángulos por elemento y material de una vista → `nivel1_meshes.json`), `build_scene.py` (escena: materiales por categoría/nombre de material de Revit, muros y pilares cortados a 1.5 m con `bmesh.bisect_plane` y tapa, puertas/ventanas a 1.65, escalera a 2.7, bevel de aristas, mobiliario 2D elevado como cajas, agua de piscina, sprites de coches desde `engine/assets`, base de estudio, sol cálido, cámara ortográfica cenital; guarda `Maria_N1_scene.blend` y renderiza `preview_native.png`), `render_gpu.py` (nuestro: abre el `.blend`, activa CUDA/OptiX, render fijo a resolución completa o `MODE=video` con órbita de cámara de 60° y ligera bajada, 24 fps, MP4). Salidas en `/opt/revit/output/video_maria_n1/`.
- Regla: **una sola herramienta escribe en Revit a la vez**; el exportador de mallas es de solo lectura pero comparte la cola del MCP: no lanzarlo mientras otro agente modela.
- Recorrido con personaje: `CesiumMan.glb` (licencia en `CesiumMan_LICENSE.md`) importa con animación de andar (48 frames); pendiente colocarlo sobre una trayectoria (Follow Path) por el recibidor‑sala‑terraza y una cámara que lo siga.
- **GPU en WSL**: Cycles solo usa la RTX si `LD_LIBRARY_PATH` incluye `/usr/lib/wsl/lib` (libcuda); si no, cae a CPU en silencio (los renders de Codex iban en CPU). Usar siempre el lanzador `tools/revit_video/run_bpy.sh <script> [args]`, que fija PYTHONPATH, LD_LIBRARY_PATH y XDG_CONFIG_HOME. Medido: 32 muestras al 50 %: 2.9 s GPU frente a 6.6 s CPU por frame.
- Tiempos medidos: still 864×1536 a 96 muestras en CPU, 60 s; video de 24 frames (32 muestras, 50 %) en CPU, 2 min 20 s. Para video, calcular frames × tiempo/frame antes de lanzar; usar `percent` 50–60 y 32–48 muestras con denoise para previsualizar.

## Recorridos 3D (siguiente etapa, por investigar)

Para animaciones y recorridos, la geometría del motor ya está en Revit, así que la ruta es un visualizador en tiempo real conectado a Revit, no la API:

1. **Twinmotion** (incluido con la suscripción de Revit vía Datasmith; exporta el modelo con materiales, permite vídeo y panorámicas). Primera opción a probar.
2. **D5 Render** (versión Community gratuita, plugin de sincronización con Revit, buen resultado nocturno con emisivos: el look CM2).
3. **Enscape** (prueba 14 días) y **Lumion** (de pago).
Pasos para arrancar: instalar Twinmotion + Datasmith exporter, exportar `Plano_10_Opciones.rvt` con la vista 3D de la opción, asignar materiales por nombre ("MCP parquet", "MCP piedra", "MCP agua", "MCP cesped"), añadir tiras emisivas en coronación de muros y luces IES, grabar recorrido. Documentar aquí lo que funcione.

## Regla de guardado (obligatoria)

`doc` en `execute_revit_code` es el documento ACTIVO de la UI y el foco cambia entre llamadas (abrir/activar documentos, crear vistas, exportar). **Nunca** `doc.Save()` ni transacciones sobre `doc` a secas: resolver por título en cada llamada y comprobar antes de guardar:

```python
docs = {d.Title: d for d in uidoc.Application.Application.Documents}
D = docs["<titulo>"]; assert D.Title == "<titulo>" and D.Title not in ("PLANTA CASA 32 ITALIANO", "APARTAMENTO FACHADA")
D.Save()
```

Archivos que jamás se guardan: `PLANTA CASA 32 ITALIANO.rvt`, `APARTAMENTO FACHADA.rvt`. Incidente 2026-09-06: un `doc.Save()` destinado al solar guardó la casa modelo (sin cambios de contenido, respaldo `.0002.rvt`).

## Pase IA por chat (flujo por defecto)

El usuario NO usa APIs de imagen (costosas); tiene ChatGPT y Gemini por chat. Por eso el pase fotorrealista se prepara como **paquete** y lo ejecuta él a mano:

1. Base exacta desde Revit/Blender en `<proyecto>/pase_ia/<nombre>.png` (2000–2400 px de ancho, fondo limpio, sin marcos ni marcas de agua).
2. `pase_ia/<nombre>_PROMPT.txt` con: estilo objetivo (referencia Sthaayi/CM2, cenital, luz), **qué respetar** (posición de muros, puertas, muebles, norte, proporciones, textos si los hay), **qué puede inventar** (materiales, vegetación, sombras, agua), formato y tamaño de salida, y la frase "no muevas ni añadas elementos".
3. Decir al usuario: subir imagen + prompt al chat (Gemini/Nano Banana para plantas y láminas porque respeta la geometría; ChatGPT o Gemini para renders de ambiente) y guardar el resultado como `pase_ia/<nombre>_IA.png`.
4. Revisar el resultado contra el modelo (superponer con la base al 50 %: nada movido) y montarlo en la lámina con `presentacion.py` (marca, título, catálogo). Si movió algo, repetir con el prompt corregido.

`restyle_ai.py` (OpenAI API) y una futura variante Gemini API quedan solo para cuando el usuario lo pida expresamente.

## Fachadas completas: cubierta verificada (Casa Maria)

Antes de presentar una fachada exterior completa, consultar cubiertas y losas de todo el documento resuelto por titulo, delimitadas por la implantacion correcta: una exportacion de planta no demuestra ausencia de cubierta. Para casa sobrina maria rodriguez, implantacion X 87.836–97.776 m: losa 250467 a 6.00 m y remate 250491 a 7.30 m; no confundir las otras casas copiadas en el documento. Exportar geometria real sin transacciones, deduplicar por id y conservar cotas absolutas. Scripts: tools/revit_video/render_complete_house.py, export_meshes.py. No pedir a IA que invente la cubierta existente. El acabado de concurso es una aspiracion visual, no certificacion estructural ni garantia de premio.

## Post ESTAR: corrediza y frente de TV
Al preparar el antes/despues del ESTAR, conservar las DOS corredizas (superior y lateral izquierda) y el muro continuo detras del TV. No confundir cortes bajos de presentacion con puertas nuevas. La primera imagen IA cerro la corrediza e invento una abertura junto al TV: descartada. Revisar huecos individualmente contra captura original; panel tecnico y logo deben proceder del original, pues la regeneracion puede modificar sus trazos. V2 recupera visualmente corrediza y frente continuo; sigue siendo propuesta conceptual, no verificacion metrica.

## Mobiliario fiel y fuentes solicitadas por el usuario

Fuentes para buscar mobiliario 3D: https://www.cgtrader.com/3d-models/modular-sofa , https://3dwarehouse.sketchup.com/ y https://www.chaos.com/cosmos . Comprobar formato compatible, unidades, dimensiones, licencia y materiales antes de incorporar; no comprar automaticamente. Buscar primero la familia original de Revit. La biblioteca aporta acabado, nunca autoriza cambiar tipologia o huella.

Correccion ESTAR: comparar el inicio y FINAL de ambos brazos del sofa con el plano, su longitud, profundidad, modulos terminales, respaldos, orientacion y separacion respecto a paredes. El sofa generativo anterior prolonga/cambia los modulos y ocupa la franja libre superior: no aprobado. No basta con describirlo como sofa en L. Mantener las esquinas extremas y el contorno completo; no transformar terminales en chaise longue ni completar huecos. Verificar huella en vista cenital en la misma escala antes de renderizar en perspectiva; las posiciones en pixeles de vistas con camaras distintas no son comparables directamente. Si solo hay captura sin cotas, no inventar dimensiones ni dar por identificada la familia 3D. No alterar Revit para acomodar un modelo descargado.


## Control obligatorio de accesos y circulación en dioramas

Corrección ESTAR confirmada por el usuario: Screenshot_3.png identifica puertas corredizas tanto arriba como a la izquierda. No representar la superior como ventana con antepecho. El sofá del render invadía el recorrido; las versiones generativas anteriores quedan descartadas como representación fiel.

Antes del acabado:
1. Inventariar cada hueco con tipo, ubicación, ancho, altura de antepecho y apertura útil, desde Revit cuando esté disponible. Las flechas y símbolos de capturas se contrastan; no suponer que todo vidrio es ventana.
2. Trazar recorridos continuos desde cada puerta hacia los demás accesos y la zona de estar. Revisar acceso al hueco y estrechamientos junto a extremos de sofá, mesa, TV y otros objetos. Un espacio detrás del sofá sin conexión lateral NO resuelve circulación.
3. Comprobar anchos libres con geometría y escala del modelo. Aplicar la regla interna ya existente de vanos libres (0.90 m y margen de 0.20 m en extremos) como criterio del estudio, no como certificación normativa universal. Sin medidas: estado NO VERIFICADO, nunca inventar holguras desde píxeles en perspectiva.
4. Conservar huella, módulos y posición originales del mobiliario. Comparar en cenital a igual escala antes de elegir cámara. Verificar todos los extremos, no solo el centro. No sustituir por un sofá mayor que estreche pasos.
5. Si el obstáculo lo inventa el render, corregir escena derivada. Si existe en Revit, documentar el conflicto y proponer una alternativa por separado: una tarea de presentación no autoriza redistribuir el proyecto.
6. Renderizar la base geométrica comprobada. Revisar salida por cuadrantes contra esa base: dos corredizas accesibles, paso continuo, sofá correcto, ninguna abertura inventada. No aprobar por estética.
7. Tras un intento y una corrección fallidos, detener nuevas regeneraciones sobre el mismo post; resolver geometría en Blender/Revit de solo lectura. Registrar la causa en QA. Conservar el plano técnico y el logo originales mediante composición determinista; no regenerarlos como parte del acabado.

Entregable QA mínimo: fuente/documento/vista, huecos identificados, dimensiones comprobadas o pendientes, recorridos y cuellos de botella, objetos implicados, diferencias del render y estado APROBADO/DESCARTADO/NO VERIFICADO. Una imagen bonita no acredita accesibilidad ni ausencia de choques.


## Fidelidad por elemento: cambio de cámara, nunca de distribución

Regla del usuario para presentación profesional desde Revit: TODAS las piezas conservan posición, orientación, escala, huella y relaciones espaciales. Una perspectiva distinta solo cambia su proyección. No afirmar que la imagen es fiel por conservar la distribución general.

- Antes de renderizar, crear un manifiesto por ElementId: documento, vista/nivel, categoría/familia/tipo, posición de instancia, transformación, dimensiones, huella, geometría disponible y estado (original/proxy/pendiente). Coordenadas en unidades explícitas. Los vectores de orientación son adimensionales: normalizarlos, no tratarlos como puntos ni restarles el origen del nivel.
- Si una familia se ve en planta pero no exporta triángulos (coches RPC, símbolos de muebles, etc.), NO dejar un espacio vacío para que la IA la invente. Usar geometría de familia disponible o un proxy de presentación con dimensiones, posición y orientación documentadas. Identificar el proxy como aproximación de apariencia; la caja envolvente no prueba identidad de la silueta ni de los detalles.
- Biblioteca externa: no ubicar a ojo. Ajustar pivote, unidades, orientación y dimensiones contra el elemento de origen. No estirar sin control un modelo para hacerlo encajar: comprobar la huella y documentar equivalencias. Nunca alterar Revit para adaptar un recurso de biblioteca.
- Revisión previa en planta ortográfica a escala común: carros dentro de sus huellas, extremos de sofá, puertas, ventanas, pilares, mesas y sillas, sanitarios, isla, escaleras, piscina, vegetación. Revisar objetos omitidos, duplicados y añadidos. Registrar diferencias medidas, no tolerancias inventadas.
- Renderizar todos los elementos con UNA cámara y conservar esa cámara para cualquier comparación del resultado. Comparar un render en perspectiva con un plano por coordenadas proyectadas, no por distancia directa entre píxeles de ambas imágenes.
- Para exigencia de posición EXACTA, el resultado final debe venir del render determinista de Blender. IA puede aportar texturas/materiales para esa escena. Un repintado generativo completo es solo propuesta: no se convierte en entrega fiel porque el prompt diga 'exactamente'. Mantener plano técnico y logo como originales, sin regenerarlos.
- Puerta y vano: conservar tipo, altura, apertura y recorrido útil. Mueble y carro: conservar extremos y orientación. No basta con contar objetos. Comparar cada cuadrante a resolución nativa y documentar fallos antes de entregar.

Caso Italiano N1: carros 398376 y 398481 (CAR_BMW_3_DOORS_10803), categoría Emplazamiento. Exportación con cero triángulos pero bbox disponible. La IA los añadió con ubicación distinta: imagen Italiano_Nivel_1_ambiental_REVISION.png NO APROBADA. El manifiesto geométrico debe gobernar su ubicación; no reutilizar esta imagen como nueva fuente de verdad.

Puertas en cutaway: no aplicar un recorte global a hojas de acceso que las haga ilegibles o desaparecer. Italiano N1: acceso 736935, familia Door-TruStile_Doors-TM5100, altura bbox 2.5016 m. Restaurar malla original completa en escena derivada y revisar bisagra y apertura con el modelo, sin modificar Revit. Una hoja completa en muros cortados es una convención de presentación que debe conservar su posición.

## Posts sobrios y cambio de proyecto

Escaleras en perspectiva: verificar eje, cota de arranque, llegada y sentido real de ascenso con GetStairsPath y geometría. Antonio Fresa: tramo 483629, eje X=-12.414689 m, desde Y=-1.528076 hasta -5.278076 m, ascenso hacia frente desde el fondo. El escorzo frontal puede hacer parecer pasarela un tramo correcto. Corregir primero la cámara de la escena derivada; no alargar ni invertir el tramo para hacerlo legible. Si dos pases IA invierten la pendiente, descartarlos y proporcionar una nueva base geométrica desde otra cámara.

Corrección Antonio Fresa: antes de un acabado generativo verificar nevera y despensa como pareja contra el muro cocina/baño. Documentar frente funcional además de caja: el repintado puede mostrar puertas del aparato en su cara posterior o desplazarlo hacia la isla. No aprobar solo porque despeje el paso. Si el usuario señala una piscina ausente y la fuente muestra jardín, confirmar versión/documento antes de añadirla; nunca importar la piscina de otro proyecto por memoria visual.

Preferencia del usuario: posts profesionales con colores planos, tipografía legible y logo original; sin degradados gráficos ni ornamentación generativa. Componer en PDF/SVG conservando el render y el arte original del logo. Si pide una sola vista, no añadir comparativa de antes. No publicar externamente sin autorización.

Al cambiar de documento, verificar título, vista, nivel y manifiesto antes de copiar una imagen al destino. La carpeta nueva no convierte un render del proyecto anterior en una entrega válida. Antonio Fresa es un proyecto distinto de Casa Italiano y Casa María. Etiquetar los archivos ajenos ya entregados para evitar su uso por error.

Mapeo de materiales: reconocer `Glazing` y el campo `transparency` además de `Glass`/`Vidrio`; un color azul de representación en Revit no justifica vidrio azul opaco en Blender. Los vehículos representados mediante cajas suavizadas siguen siendo aproximaciones y no deben llamarse fotorrealistas.


## Pascore: habitación 3D abierta hacia la cámara (2026-09-12)
Corrección del usuario: las vistas automáticas deben permitir ver completo el interior, como la vista «Pascore Sala 3D» 183245 de Casa_4_dormitorios. El margen exterior por todos los lados deja muros delanteros que ocultan mobiliario. La referencia usa límites X/Y delanteros 0.01 m hacia dentro de la cara interior; conserva las paredes del fondo. No copiar coordenadas absolutas entre habitaciones.

Criterio permanente: generar una presentación abierta hacia la cámara mediante visibilidad/recorte SOLO de la vista; nunca borrar muros ni cambiar alturas del modelo. Mantener fondo y laterales que explican la estancia. Clasificar lados respecto a la cámara, no asumir siempre frente sur/oeste. Verificar cajas y geometría del mobiliario antes del recorte; un corte global también afecta puertas, ventanas y muebles. Los huecos en lados retirados deben documentarse como omitidos por corte, no como inexistentes. Revisar imagen final y comparar inventario antes/después. La referencia es de encuadre, no aprobación de materiales ni de todas las familias 3D.

Estado (actualizado 2026-09-12): implementado en `vistas3d.habitacion_3d` (cortar_cercanos, 3 cm por dentro de los dos lados de la cámara) y en el botón 3D Habitación; probado en Casa_4_dormitorios.

## Láminas Pascore desde el chat (2026-09-12)

Tres láminas que el chat monta solo, con base exacta de Revit (módulos del motor) y composición fuera de Revit (CPython con PIL):

| Lámina | Referencia | Base de Revit | Composición |
|---|---|---|---|
| **Pinterest** (exterior arriba, planta 3D abajo, fondo carbón) | Pinterest, casa de una planta con apliques | `vistas3d.camara_fachada` → `exterior_3d(esquina=d)` + `planta_3d(nivel, esquina=d)` | `componer_lamina3d.py ext planta salida --titulo` |
| **Concepto** (perspectiva, plantas, paleta con códigos, título y marca, papel crema) | "SMALL SPACE DESIGN", CivilMix | `exportar.plano_principal(nivel)` por nivel (HLR), `paleta.materiales` | `componer_concepto.py salida --exterior --planta "NOMBRE=png" --paleta --titulo --subtitulo --marca` |
| **Rótulos** (planta 3D desde arriba con pastillas de estancia) | planta 3D nocturna con BATHROOM/KITCHEN | `planta_3d(esquina=camara_fachada(giro=0), caida=2.4)` encuadrada + `vistas3d.rotulos` con las posiciones de los textos (`habitaciones_auto.crear` → `rotulos`) | `componer_etiquetas.py planta rotulos.json salida` |

Aprendido al construirlas en PROYECTO PLANTATION (Revit 2024, todo en grupo de transacciones deshecho):
- **Cámara**: la fachada principal es la de puertas exteriores (la entrada), no la de más ventanas; solo cuentan huecos de la envolvente (desde el hueco, 2 m hacia fuera se sale de la casa) y la normal se orienta hacia fuera con el centro (FacingOrientation apunta distinto según la familia). A 45° una fachada corta sale pequeña: la cámara va a tres cuartos (`giro` 0.55).
- **Encuadre**: `vistas3d.encuadrar` fija el recorte de la vista a la caja de sección proyectada; la imagen exportada corresponde a ese rectángulo y `rotulos()` da u, v exactos. Probado: los cinco rótulos caen dentro de su estancia.
- **Planta principal**: la de más cotas NO sirve (en Plantation salió un detalle de baño para el N2 y el conjunto para el N1). `plano_principal` descarta conjunto, detalles y baños, exige que el recorte cubra el 60 % de la huella y prefiere «dimensionada».
- **IronPython y JSON**: `json.dumps` con acentos o eñes falla ('unknown codec') y los canales de `Color` son Byte de .NET; usar `exportar.guardar_json` e `int()`.
- **Fondo**: la imagen de `Image.fromarray` comparte memoria con numpy y `ImageDraw.floodfill` no escribe en ella: `.copy()` antes de rellenar (el fondo blanco no se quitaba).
- Nombres de archivo exportados llevan «·»: buscarlos con glob de Python, no con `ls` en shell.
- Paleta: excluir materiales analíticos; los «por defecto» salen si el modelo no tiene materiales (vestir.py lo arregla).

### Pase IA automático con la suscripción de ChatGPT (2026-09-13)

`python3 engine/render_ia.py <base.png> <salida.png> --estilo nocturno|dia|acuarela|maqueta [--nota "..."]` usa Codex (sesión ChatGPT del usuario, sin API) y su herramienta interna de imágenes; 1 o 2 min. Probado con `lamina_rotulos_base.png` de PLANTATION: respetó muros, huecos y muebles. Flujo con rótulos: renderizar la `_base.png` y después `componer_etiquetas.py render.png rotulos.json final.png --ia`. Sigue vigente la revisión contra la base (superponer al 50 %) y el descarte si movió algo. Sin Codex con sesión, queda el `_PROMPT.txt` para pegar a mano.

