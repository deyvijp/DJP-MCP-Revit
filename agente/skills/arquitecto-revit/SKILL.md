---
name: arquitecto-revit
description: Criterio de arquitecto para diseñar y revisar plantas en Revit a través de los MCP revit-python y revitmcp. Úsalo SIEMPRE que se cree, modifique o revise una distribución, se coloquen muros, puertas, ventanas, sanitarios, cocina o mobiliario, o el usuario pida que el plano "quede bien distribuido".
---

# Arquitecto Revit

Aplica estas reglas antes de tocar el modelo y verifícalas después con una imagen exportada. No des por terminado nada sin mirar la imagen.

## 0. Manual de diseño paramétrico (leer primero)

- `C:\Users\deyvi\Documents\RevitMCP\engine\design_rules.json`: ontología por estancia (mínimos, ideales, ancho, componentes obligatorios, ventana), proporción del programa, matriz de adyacencia (2 obligatoria, -2 prohibida), puertas prohibidas, jerarquía de circulación desde la entrada, aberturas, ergonomía (cama-ventana-TV, sofá-TV, tomas e interruptores) y estructura.
- `plan_rules.py`: `validate(spec)` evalúa cualquier planta (rectángulos, puertas, aberturas, entrada) contra el manual y devuelve errores, avisos y nota automática. Ejecutar SIEMPRE antes de construir: `python3 plan_rules.py` recorre `specs.json`. Un ERROR se corrige en la spec antes de tocar Revit.
- `op_engine.py`: construye la spec en Revit (envolvente, muros, aberturas, habitaciones, amueblado) aplicando las reglas de las secciones 2 a 4. Las opciones comparativas van en retícula 5 x 2 en un solo archivo.
- Skills de apoyo instalados en el proyecto: `building-programming` (método Peña, cuadro de áreas, matriz de adyacencia), `spatial-planning` (arquetipos de planta, circulación, NTG), `architect-foundations` (reglas numéricas), `accessibility-design` (holguras y ergonomía).
- Referencia propia del usuario: `APARTAMENTO FACHADA.rvt`, Nivel 2: dos unidades en espejo compartiendo el muro de instalaciones, cocina contra baño (un bajante), baños de 1.45 m de fondo en línea, terraza como transición de entrada, cotas en todos los ejes. Imitar ese nivel de documentación.

## 1. Flujo de trabajo obligatorio

1. Leer el estado: `get_revit_diagnostics` (documento activo, vista, si se puede abrir transacción).
2. Diseñar en papel primero como spec (rectángulos, puertas, aberturas, entrada) y pasarla por `plan_rules.validate`. Corregir errores y avisos de proporción antes de construir.
3. Construir con `execute_revit_code` en transacciones cortas (una por bloque: muros, carpintería, habitaciones, equipamiento). Cada bloque imprime lo que crea con ids y cajas envolventes en metros.
4. Colocar familias con el patrón **colocar, girar, ajustar por caja envolvente** (sección 4). Nunca dar por buena una orientación sin comprobarla.
5. Validar lo construido: `python3 plan_rules.py built` (specs imantadas que escribe el motor) debe dar 0 errores; cualquier "puerta movida por el motor" en el log se revisa. Exportar la vista (`ImageExportOptions` a 9000 px, `engine/tiles.py <png>` para recortar) y revisarla al edificio. Revisar la imagen elemento por elemento con la lista de la sección 5. Corregir y volver a exportar hasta que pase.
6. Guardar (`doc.Save()`) y entregar al usuario la ruta del `.rvt` y del `.png` en `C:\Users\deyvi\Documents\RevitMCP\`.

## 2. Reglas de distribución

- **Entrada**: la puerta principal abre SIEMPRE a un vestíbulo (recibidor, hall) o directamente a la sala. Nunca a una cocina, pasillo ciego, dormitorio o baño. Si se entra a la sala, la puerta queda en un extremo de la sala, no en medio de la zona de estar, y se deja un espacio de recibidor de al menos 1.2 x 1.2 m libre de mobiliario.
- **La mesa nunca dentro de la cocina (crítico)**: la zona de trabajo (nevera, fregadero, fuego, encimera) no comparte recinto con la mesa de comer. El comedor es pieza propia o parte de la sala; la cocina puede abrirse a él por un vano o barra. Los nombres "Cocina-Comedor" o "Comedor-Cocina" están prohibidos (regla `comedor_en_cocina`).
- **Un solo comedor**: una vivienda tiene una mesa de comedor. Si hay pieza "Comedor" o "Cocina-Comedor", la sala se llama "Sala" y no lleva mesa; "Sala-Comedor" solo cuando la mesa está en la sala. Nunca dos nombres con "Comedor" en la misma planta (regla `comedor_duplicado`).
- **Comedor nunca es recibidor**: no se recibe a nadie por el comedor. El recibidor es una pieza propia (mínimo 1.2 x 1.5 m, ideal 1.6 m de ancho) abierta a la sala; el comedor queda a un lado, cerca de la cocina, fuera del paso.
- **Programa por tamaño (bloqueante)**: hasta 55 m² cabe 1 dormitorio; de 55 a 85 m², 2; a partir de 85 m², 3 dormitorios y 2 baños (vivienda dominicana estándar). La sala o sala-comedor nunca supera el 32 % del área total. Una casa de 96 m² con un dormitorio y una sala de 36 m² es un error de programa, aunque la distribución sea correcta. Reglas `dormitorios_por_area` y `sala_comedor_max` del validador.
- **Proporción del programa** (jerarquía espacial): las áreas guardan relación entre sí. Referencia para vivienda: sala-comedor 25 a 35 %, dormitorio principal 12 a 16 m², secundario 9 a 12 m², cocina 8 a 14 m², baño 3.5 a 6 m², circulación 8 a 12 %. Un baño más grande que un dormitorio, o una cocina mayor que la sala, es un error de programa aunque todo "quepa".
- **Flujo continuo**: desde la entrada se llega a TODAS las estancias por puertas o aberturas declaradas, sin atravesar dormitorios, baños ni clósets. Un vestíbulo con puerta a la sala pero muro ciego hacia el pasillo deja media casa sin acceso. `plan_rules.validate` lo comprueba (regla `conectividad`) y es ERROR bloqueante.
- **Vestíbulo abierto a la sala**: el vestíbulo o recibidor se conecta con la sala por un paso libre (abertura de 1.2 m como mínimo o el frente completo), nunca por una puerta. Las puertas se reservan para dormitorios, baños, lavadero, despensa y clósets. Regla `vestibulo_cerrado` del validador: error.
- **Vestíbulo** de entrada que reparta a todo. Ninguna estancia se cruza para llegar a otra. Circulación total entre 8 y 12 % de la superficie.
- **Zonificación**: zona de día (sala, comedor, cocina) hacia la entrada y las mejores fachadas; zona de noche (dormitorios) al fondo, lejos de la entrada. Núcleo húmedo (cocina, baño, lavadero) compacto y con muros compartidos.
- **Medio baño (aseo de visitas)**: solo inodoro y lavabo, nunca ducha. Mínimo 1.4 x 1.9 a ejes.
- **Ducha proporcionada**: la ducha se dimensiona por su ANCHO (0.80 mínimo IRC, 0.90 ideal NKBA, 1.00 máximo) y su largo va de pared a pared del baño, ocupando todo el fondo (o todo el ancho) del recinto en el extremo opuesto a la puerta; la mampara cierra solo el lado abierto. Nunca un plato corto que deje un rincón sin uso detrás ni un plato más ancho de 1.0 que robe sitio al inodoro.
- **Puertas separadas (crítico, Alexander 127/144)**: dos puertas de estancias distintas nunca comparten esquina ni quedan a menos de 0.6 m entre marcos en la misma estancia. La puerta de entrada nunca abre junto a la puerta de un baño ni la estancia de entrada tiene puerta directa a un baño. La puerta de un dormitorio no va junto a la de su baño suite ni la de su vestidor. Reglas `puertas_juntas` y `entrada_bano`.
- **Suite y vestidor (crítico)**: el baño suite se entra desde el dormitorio principal y el vestidor TAMBIÉN se entra solo desde el dormitorio (secuencia dormitorio → vestidor → baño, Alexander 189-190). Nunca se llega al vestidor a través del baño ni el baño a través del vestidor. Ninguna pieza privada (baño, vestidor, clóset, estudio) tiene puertas a dos estancias distintas: sería un paso (reglas `vestidor_acceso`, `estancia_de_paso`, `suite_via_vestidor`). Una puerta nunca abre a la zona húmeda de un baño (plato o su mampara).
- **Dos baños = uno suite + uno general (crítico)**: en una vivienda de 3 dormitorios el dormitorio principal lleva su baño suite (puerta solo desde el dormitorio o su vestidor) y hay UN baño general desde el pasillo. Nunca dos baños generales, y nunca dos baños generales pared con pared. Reglas `banos_tipo` y `banos_juntos`.
- **Clóset en cada dormitorio (crítico)**: 0.60 m de fondo INTERIOR (0.55 mínimo absoluto: percha de 0.50 más holgura, Neufert), que a ejes son 0.65 con tabique detrás y 0.72 con fachada; un clóset de 0.60 a ejes deja 0.54 y el armario asoma al dormitorio (caso Clóset D2/D3, regla `closet_fondo`). El armario real LLENA el hueco sin holguras: de cara a cara de los muros laterales y desde el muro del fondo hasta la línea del vano, donde van las puertas correderas (W = largo interior, D = mín(0.60, fondo interior)); nunca cruza la línea del vano ni queda separado de los muros, porque en planta debe leerse como clóset empotrado y no como mueble suelto. FIGURA del clóset (convención de la referencia): contorno ceñido a las caras de los muros, rayado de perchas y línea de barra, SIN relleno de material ni líneas fuera de los muros; como la familia es una caja maciza, el motor la hace transparente en la vista (`closet_symbol`: `SetSurfaceTransparency(100)` y sin patrones) para que solo se vean el contorno y el rayado. En dormitorios casi cuadrados (lados que difieren menos de 0.5 m) el clóset va en el muro de la puerta (el del pasillo), que es interior, y la cama en el otro muro interior largo (caso D3: clóset de 3.0 en el muro del pasillo, cama en el muro del baño). Va en el LADO CORTO del dormitorio ocupando todo ese lado, de modo que la cama va en el lado largo y no se roba frente de ventana. Si los dos lados cortos son fachada o llevan las puertas, el clóset va en el lado largo INTERIOR (nunca en fachada). Su frente abierto no puede quedar en el barrido de una puerta. Se dimensiona por ocupantes: principal (pareja) 2.4 a 3.0 m lineales y ≥ 1.5 m²; secundarios ≥ 1.8 m y ≥ 1.1 m². Un clóset de 1.2 m² en un principal es desproporcionado. NUNCA se apoya en un muro de fachada: quitaría la ventana, la luz y la ventilación cruzada del dormitorio (regla `closet_en_fachada`); va en un muro interior (pasillo, baño, dormitorio vecino); largo ≥ 1.8 m (≥ 1.2 m²), puerta de 1.0 m que abre hacia el dormitorio, en el muro de la puerta o en un muro ciego, nunca en el de la ventana. Se llama "Clóset Dn", se resta del interior del propio dormitorio (nunca fuera, en el pasillo) y su área cuenta dentro del dormitorio. Puerta del clóset: el hueco abarca casi todo el largo (largo menos 0.15 por lado, mínimo 1.2 m) con hojas correderas o abatibles de 2 a 4 hojas de 0.45 a 0.60 cada una y 2.10 de alto; nunca una sola hoja de 0.7 a 0.9 en un clóset de 1.8 m, porque la ropa de los extremos queda inaccesible. En el modelo se representa como VANO ABIERTO (línea de separación de habitación, sin hoja ni barrido) hasta cargar una familia de puerta corredera o plegable; nunca una hoja batiente de 1.0 m hacia el dormitorio, que no existe en un clóset y ensucia la planta. El único clóset fuera de un dormitorio es el clóset de blancos ("Clóset") en el pasillo. Regla `closet`.
- **Mínimos de baño (crítico)**: 1.6 x 2.2 m a ejes (3.5 m²). Con menos no caben lavabo, inodoro y ducha sin solaparse; el validador comprueba los dos lados (`lado_minimo`) y el motor elimina el aparato que no cabe y avisa "baño insuficiente" en vez de superponerlo.
- **Baño** accesible desde vestíbulo o pasillo, nunca solo desde un dormitorio salvo baño en suite adicional. Desde la puerta se ve el lavabo, nunca el inodoro ni la ducha de frente. Inodoro en pared lateral, ducha en el rincón más alejado de la puerta. Mínimo 1.6 x 2.1 m; ideal 2.0 x 2.5 m. Ventana si hay fachada.
- **Colocación encadenada en el baño**: cada aparato se sitúa a partir de la caja real del anterior (lavabo → inodoro a 0.47 del borde del lavabo → papelera 0.35 → plato), nunca por medidas teóricas; si algo no cabe, el motor avisa "baño justo" o "baño insuficiente" en vez de superponer.
- **Orden en el baño (lineal)**: los tres aparatos en UN solo muro de instalaciones (un bajante, como recomiendan Neufert y las guías NKBA), en fila y en este orden desde la puerta: lavabo, inodoro, ducha al final. Si la puerta está en el lado corto, la fila va por el muro lateral opuesto a la bisagra; si está en el lado largo, la fila va por el muro del fondo con la ducha en el extremo opuesto a la puerta. Rincón o baño sin ducha solo como reserva cuando no cabe la fila. Nunca el inodoro antes que el lavabo. Ducha mínima 0.80 x 0.80 (ideal 0.90 x 1.20). Lavabo con 0.55 m libres a cada lado del eje.
- **Ducha**: es una ZONA, no un aparato. Siempre plato de 80x80 mínimo (ideal 90x120) en un rincón, con dos muros reales, mampara en el lado largo abierto y acceso por el lado corto. La columna de ducha va en el LADO CORTO del plato (el muro cuya longitud es la menor: en un plato de 1.49 x 1.00 va en un lado de 1.00), CENTRADA en ese lado, con las llaves pegadas al muro y el brazo del rociador saliendo a lo largo del lado largo, que es donde se para la persona (NKBA: rociador en el lado corto, opuesto o perpendicular a la entrada). Si los dos lados cortos son muro, se prefiere el que continúa el muro de aparatos (mismo bajante). Nunca en el lado largo, nunca en esquina, nunca junto a la mampara, nunca con el disco contra la pared. Una columna de ducha suelta en medio de una pared es un error grave. Sin familia de plato: suelo tipo "Solera - 8 cm" elevado 6 cm (`FLOOR_HEIGHTABOVELEVEL_PARAM`) y mampara con muro cortina "Muro cortina - simple" de 2.0 m, base 0.06 m, con `WALL_ATTR_ROOM_BOUNDING = 0`.
- **Lavabo** con 0.55 m libres a cada lado del eje y 0.7 m por delante. Inodoro con 0.35 m libres a cada lado del eje y 0.6 m por delante. Nada dentro del barrido de la puerta.
- **Zona de servicio sin pasos (crítico)**: cocina, lavadero y despensa cuelgan cada uno DIRECTAMENTE de la cocina (el lavadero también puede abrir al exterior). Nunca se llega al lavadero a través de la despensa ni a la despensa a través del lavadero; ninguna pieza de servicio es paso hacia otra (regla `estancia_de_paso` ampliada). Tamaños con tope: despensa 1.5 a 4 m², lavadero 2.4 a 6 m², aseo hasta 3.5 m²; por encima es desproporción (`sobredimensionado`). Fuentes: De Chiara y Callender, *Time-Saver Standards for Housing and Residential Development* (tamaños y relaciones de la zona de servicio), NKBA *Kitchen Planning Guidelines* (guía 1: sin tráfico a través de zonas de trabajo), Neufert.
- **Lavadero**: es área de servicio. SIEMPRE comparte muro con la cocina y se accede desde la cocina o desde el exterior (patio, galería). Nunca desde el vestíbulo, el pasillo de dormitorios ni un baño. Con ventana o salida exterior para ventilar la secadora. Regla `lavadero` del validador: error bloqueante.
- **Olores de cocina (crítico)**: el fuego va contra un muro de FACHADA, con campana extractora conducida al exterior (NKBA *Kitchen Planning Guidelines*, guía 19; Neufert: la zona de cocción junto a pared exterior). La cocina tiene ventana propia y, si es abierta, la cocción queda lo más lejos posible de la sala. Nunca el fuego en un muro interior hacia vestíbulo, pasillo o dormitorios: los olores se van a la casa. El motor puntúa la esquina de la L por tener el fuego en fachada y avisa si no lo consigue.
- **Cocina**: junto a la entrada. Triángulo de trabajo nevera, fregadero, fuego con lados entre 1.2 y 2.7 m y suma entre 4 y 8 m (hasta 9 en cocinas grandes). Nevera y fuego nunca adyacentes; fregadero entre ambos. Fuego nunca bajo ventana ni junto a puerta. Encimera en L con la esquina en la unión de dos muros reales.
- **Cama lejos de la puerta (crítico)**: cama y mesitas a 0.6 m como mínimo del barrido y de la zona de acceso de la puerta; al entrar no se tropieza con una mesita ni hay que rodear la cama. El motor infla las zonas de puerta 0.3 m al colocar camas y avisa "ERROR QA" si algo queda dentro. Si el único muro ciego lleva la puerta y no caben cama + mesitas + 0.6 m, el dormitorio se replantea (otro muro ciego o clóset en otro lado).
- **Muro ciego para la cama (crítico)**: todo dormitorio tiene un muro de al menos 2.4 m sin ventana, sin puerta y sin frente de clóset para el cabecero; la cama nunca tapa el frente del clóset ni invade el barrido de la puerta. Si el reparto no deja ese muro, el dormitorio está mal planteado y se rediseña (regla `sin_muro_cabecero`); no se resuelve moviendo la cama contra la ventana.
- **Dormitorio**: mínimo 9 m² sencillo, 12 m² principal. LA CAMA MIRA A UNA PARED LISA SIN VENTANA (usuario, regla que no hay que repetir): prioridad 1, el muro de enfrente (el de la TV) es interior y ciego, nunca una fachada aunque la ventana se corra a la esquina; prioridad 2, el cabecero sin ventana detrás, y puede ir en fachada porque esa fachada se deja ciega y la ventana del dormitorio va a otro muro; prioridad 3, cabecero en muro interior. El motor lo decide en `bed_plan` con esos pesos (TV lisa 3.0, con puerta 2.0, con frente de clóset 1.0, fachada 0.5) antes de repartir ventanas, y `build_windows` nunca pone ventana detrás del cabecero. El clóset se coloca de modo que no consuma el muro del cabecero ni el de la TV: en dormitorios casi cuadrados va en el muro de la puerta. Cabecero contra muro ciego, 0.6 m libres a cada lado, 0.9 m al pie. La pared FRENTE a la cama es la pared del televisor y también debe ser ciega (sin ventana ni puerta si es posible), a 2.0 a 3.5 m del cabecero. La ventana queda LATERAL a la cama, nunca de frente (deslumbra y anula la TV) ni detrás del cabecero. Ventilación cruzada: si el dormitorio está en esquina lleva dos ventanas en muros perpendiculares; la segunda se desplaza hacia la esquina común para dejar libre el centro de la pared de TV. La cama va en el muro ciego opuesto a la ventana principal o en el interior. Puerta sin barrer la cama ni mesitas; clóset de 0.6 m de fondo en el muro de la puerta o en el lateral.
- **Sala-comedor**: sofá contra muro o fachada mirando a la pared de TV, mesa de comedor cerca de la cocina y de una ventana. Paso libre de 0.9 m alrededor.
- **La hoja abierta descansa en un muro COMPLETO (crítico)**: en uno de los dos extremos de la puerta, la hoja abierta a 90° apoya contra un muro real en TODA su longitud (0.7 a 0.9 m). Un muro de 0.6 m (el testero de un clóset) NO sirve para una hoja de 0.8: la puerta sobresale del muro y estorba el frente del clóset (caso Clóset D3, corregido moviendo la puerta a la esquina del muro continuo y el clóset al lado corto interior). Si en ningún extremo hay muro completo, la puerta o el clóset están mal planteados: se mueve la puerta, se cambia el clóset de lado o se agranda la franja; nunca se relaja la regla (`hoja_sin_apoyo` es error; el motor avisa "hoja sin apoyo completo"). Excepción de rincón: dos puertas en muros perpendiculares que se encuentran en el final de un pasillo son válidas si ambas abren fuera del pasillo y sus barridos no se cruzan (Neufert, final de pasillo que reparte).
- **Bisagra: la esquina que trae la spec se respeta (crítico)**: el motor solo cambia la esquina de una puerta si esa esquina no tiene muro de apoyo completo. Para desempatar prefiere el muro perpendicular MÁS LARGO (el testero de un clóset de 0.65 pierde frente a un tabique de 3 m) y solo penaliza el barrido que toca el clóset de la PROPIA estancia servida, nunca el clóset del vecino que queda detrás del muro (caso opción 2: la puerta del baño general se corría a la esquina oeste por el clóset de D2, caía en la esquina de la puerta de D3 y esta cambiaba de bisagra hacia su clóset). El motor avisa en la fase `structure` de cada puerta que haya movido respecto a la spec ("AVISO puerta movida por el motor") y guarda la spec tal y como se construye en `engine/built/opNN.json`; después de construir se ejecuta SIEMPRE `python3 plan_rules.py built` para validar lo construido (IronPython no puede correr el validador dentro de Revit por un bug de closures). Lo que se valida es lo que se construye.
- **Sentido de la hoja (crítico)**: la bisagra va en la esquina cuyo muro perpendicular es real, de modo que la hoja abierta descanse contra ese muro y el barrido quede pegado a la pared, nunca girando hacia el centro del cuarto ni hacia la cama, las mesitas o el frente del clóset. El motor penaliza la esquina cuyo barrido toque un clóset (`swing_hits_closet`) y la revisión en imagen lo comprueba puerta por puerta.
- **Puertas en esquina (crítico)**: la puerta va SIEMPRE junto al muro perpendicular, con la jamba a 0.10 a 0.20 m de la esquina y la bisagra del lado de la esquina, para que la hoja abierta descanse contra esa pared. Nadie debe tener que cerrar una puerta para circular por la estancia o el pasillo. Una puerta en medio de un muro deja dos tramos de pared inútiles y un rincón muerto detrás de la hoja. La esquina de la bisagra tiene que estar formada por un MURO REAL: si el muro perpendicular en esa esquina es una abertura (vano abierto a la sala, línea de separación) la hoja quedaría flotando en medio del paso; entonces la puerta va al otro extremo. El motor imanta cada puerta al extremo de la arista compartida que tenga muro perpendicular y pone la bisagra hacia esa esquina; dos puertas nunca comparten esquina.
- **Barridos cruzados (crítico)**: dos hojas nunca barren la misma zona. Antes de colocar, se calcula el cuadrado de barrido de cada puerta (ancho x ancho hacia la estancia servida) y ningún par puede solaparse; si se cruzan, la segunda puerta se lleva al otro extremo de su arista y, si tampoco cabe, se centra. Cada puerta abre hacia la estancia más interior de la jerarquía: pasillo < sala < cocina < dormitorio < lavadero/despensa < baño/clóset/vestidor. Un baño suite abre hacia el baño, nunca hacia el dormitorio.
- **La puerta de cada estancia da a la estancia correcta (crítico)**: el segmento de puerta se apoya en la arista compartida entre las DOS estancias que conecta, con longitud de hoja completa dentro de esa arista. Una puerta de dormitorio no puede caer en el tramo compartido con el clóset del vecino ni con otra pieza (regla `puerta_prohibida` con comprobación de número Clóset Dn ↔ Dormitorio n; regla `estancia_de_paso` cuenta también los vanos abiertos).
- **La hoja abierta cabe entera (crítico)**: el cuadrado de barrido (ancho x ancho hacia el lado al que abre) tiene que quedar dentro de la estancia servida sin cruzar ningún muro; una puerta de 0.8 no puede abrir hacia una franja de 0.7 (junto a un clóset, por ejemplo). Toda franja de acceso a un dormitorio mide al menos el ancho de la hoja más 0.15 (hoja 0.80 → franja 0.95): el testero del clóset que remata la franja está a 0.0375 del eje y la hoja abierta necesita marco y holgura (caso D3: franja de 0.80 para hoja de 0.80, la hoja pegaba en el testero). El validador mide el barrido a hoja + 0.10 desde el eje de la puerta. Regla `barrido_choca_muro`; se comprueba en la spec antes de construir.
- **Nada delante de una puerta**: cada puerta reserva su barrido (ancho x ancho) del lado al que abre y 0.6 m de acceso del otro lado. Ningún mueble ni aparato (nevera, fuego, cama, mesa) se coloca en esas dos zonas. El motor las incluye en `door_rects`.
- **Puertas**: entrada 90 cm; salón 90 a 100; dormitorio 80; cocina 80 a 90; baño y lavadero 70. Todas abren hacia dentro de la estancia a la que sirven, nunca hacia el pasillo, y sin barrerse entre sí ni chocar con mobiliario. Bisagra en el lado que oculta la estancia al abrir.
- **Ventanas**: todas las estancias habitables con ventana; alféizar 0.9 m en salas y dormitorios, 1.1 m en cocina, 1.5 m en baño (opaca).
- **Numeración** de habitaciones en orden de recorrido desde la entrada, formato `01`, `02`...
- **Nombres** con acentos correctos. En IronPython construir la ñ y tildes con `unichr(241)`, `unichr(237)`, etc.; los literales no ASCII llegan corruptos.

## 2a. Clima, ventilación cruzada e iluminación (República Dominicana, cálido húmedo)

Fuentes: G. Z. Brown y Mark DeKay, *Sun, Wind & Light: Architectural Design Strategies* (reglas de ventilación cruzada y zona de luz natural); Victor Olgyay, *Design with Climate* (región cálido-húmeda: sombra y movimiento de aire por encima de todo); Koenigsberger, Ingersoll, Mayhew y Szokolay, *Manual of Tropical Housing and Building* (parte 2, "warm humid": aberturas del 20 al 40 % de la fachada, salida mayor que la entrada, planta de un solo fondo). En Revit se traducen así:

- **Ventilación cruzada**: toda estancia habitable con aberturas en dos muros distintos (opuestos o perpendiculares). Un dormitorio en esquina tiene DOS ventanas y nada las tapa; un clóset o un baño ciego nunca se apoya en una fachada disponible. Si solo hay una fachada: ventana más rejilla alta o puerta enfrentada hacia el pasillo. Error en dormitorio principal y sala, aviso en el resto (regla `ventilacion_cruzada`).
- **Iluminación**: la luz útil llega a 2 a 2.5 veces la altura del dintel; con dintel a 2.1 m ninguna estancia con una sola fachada tiene más de 5 m de fondo. Área de ventana al menos 1/8 del piso (1/5 mejor en trópico).
- **Orientación**: dormitorios al norte o este (brisa alisia ENE, sol de mañana); cocina y lavadero al oeste o sur como colchón térmico; fachada oeste con alero o celosía.
- **Aprovechamiento (crítico)**: antes de la primera línea se fija el programa completo (estancias, ocupantes, medidas objetivo) y se reparte la huella con una retícula; después no se admite espacio residual. Toda estancia es un rectángulo o una L cuyo brazo tiene uso (franja de puerta de hoja + 0.15 a 0.20, o clóset). Un recodo de menos de 0.9 m o menos de 0.8 m² sin uso es espacio perdido (aviso `espacio_perdido`).

## 2b. Flujo humano (UX de la vivienda)

Fuente principal: Christopher Alexander, *A Pattern Language* (1977). Patrón 112 Transición de entrada, 127 Gradiente de intimidad (las estancias se ordenan de lo público a lo privado y ninguna privada se atraviesa para llegar a otra), 130 Cuarto de entrada (el recibidor es la pieza más pública), 144 Cuarto de baño (los baños a medio camino entre lo común y lo privado, alcanzables desde ambos sin cruzar dormitorios), 185-191 sobre dormitorios, vestidores y ropa. Complementan: Susanka, *The Not So Big House* (recorridos y vistas desde la entrada) y Neufert (medidas).

Cada estancia se diseña siguiendo el recorrido que hace la persona, en este orden. El plano se revisa "caminándolo":

- **Llegar**: puerta de entrada → espacio de recibidor (dejar llaves, 1.2 x 1.2 libre) → sala a la vista → cocina a un lado, dormitorios fuera de la vista. Nunca ver un inodoro ni una cama desde la entrada.
- **Cocinar**: nevera (sacar) → fregadero (lavar) → encimera (preparar) → fuego (cocinar) → comedor (servir) a menos de 4 m. La nevera junto a la entrada de la cocina; el fuego al fondo, nunca junto a la puerta ni bajo ventana.
- **Baño**: puerta → lavabo (primero, siempre) → inodoro (detrás o al lado) → ducha (al fondo o en el rincón). Jamás pasar junto al inodoro para llegar al lavabo ni ver el inodoro de frente desde la puerta. Ducha mínima 0.80 x 0.80.
- **Dormir**: puerta → clóset (junto a la puerta) → cama (cabecero en muro ciego, ventana lateral) → TV enfrente. Mesitas a ambos lados sin invadir el barrido de la puerta.
- **Lavar**: cocina → lavadero → tendedero o patio, sin cruzar la sala ni la zona de dormitorios.
- **Recibir visitas**: entrada → sala → baño de visitas sin pasar por dormitorios.
- **Salir de noche**: dormitorio → baño con recorrido corto y sin atravesar la sala.

Cada uno de estos recorridos es una comprobación de la lista de la sección 5. `design_rules.json` los guarda en `flujos`.

## 2c. Tipologías y estándares aprendidos de referencias construidas

Referencia analizada: `C:\Users\deyvi\Downloads\PLANTA CASA 32 ITALIANO.rvt` (casa de dos niveles; imágenes en `Downloads\estilos a validar\referencia_casa_italiana\`). Está codificada en `design_rules.json` → `tipologias`, `ergonomia.vestidor`, `ergonomia.bano_lineal_180`, `ergonomia.bano_principal`, `ergonomia.sala_tv`, `familias`.

- **Casa de dos niveles**: nivel 1 = día + servicio (marquesina 2 autos → galería → sala → comedor y cocina con isla abiertos → estar → terraza y piscina; banda de servicio con lavado, baño de servicio y puerta de servicio lateral; escalera junto a la entrada, nunca al fondo; medio baño de visitas junto a la escalera). Nivel 2 = noche (el desembarco de la escalera es un ESTAR que reparte a los dormitorios, no un pasillo ciego; principal con vestidor en L + baño con bañera, vanity doble e inodoro + balcón; secundarios cada uno con armario propio y baño de 1.80; terraza sobre la galería). Baños de nivel 2 alineados sobre cocina y baños de nivel 1 (bajantes).
- **Baño lineal de 1.80 (estándar secundario)**: 1.80 de ancho por 3.4 a 3.9 de largo. Desde la puerta: mueble de lavabo de 1.00, inodoro, ducha de 0.80 a 1.00 por 1.80 de pared a pared con mampara. La persona se ducha a lo largo y la grifería va en el muro corto. Puerta en el extremo del lavabo.
- **Baño principal**: mínimo 2.0 x 3.46. Vanity doble (1.43), inodoro y bañera de 1.68 x 0.92 (o ducha de 1.0 x 1.8) al fondo. Acceso desde el dormitorio o desde su vestidor.
- **Vestidor proporcionado al dormitorio (usuario: "ese vestidor está demasiado grande para esa habitación")**: salvo que el cliente lo especifique, el vestidor no pasa del 35 % del área de su dormitorio ni de 6 m² (validador `vestidor_proporcion`, error). El área sobrante vuelve al dormitorio o al baño. Cerromar: D1 18.7 m² → vestidor 2.3 × 2.3 = 5.3 m².
- **Vestidor (walk-in, "W.C." en los planos)**: mínimo 1.80 x 1.80 en L (dos frentes de 0.55 más paso de 0.90), ideal 2.34 x 2.60; sin ventana; puerta de 0.70 solo desde el dormitorio. Es la versión "pro" del clóset lineal cuando el programa lo permite (≥ 110 m²); en 96 m² se mantiene el clóset lineal de 0.60 y se documenta.
- **Pared de TV**: la TV va FRENTE al sofá sobre una credenza de 2.00 x 0.50, a 1.6 a 2.5 veces la diagonal (42": 1.7 a 2.7 m), en un muro ciego de ≥ 2.4 m; nunca frente a una ventana (reflejos: la ventana queda lateral al eje sofá-TV). Si el único muro enfrente tiene ventana, la TV se descentra hacia el tramo ciego o se avisa.
- **Lavadero**: lavadora contra el muro opuesto a la puerta o el lateral, 1.0 m libre delante, nunca en el barrido; ventana o salida exterior.
- **Estacionamiento**: plaza 2.40 x 4.80; marquesina para 2 autos 5.5 x 5.0; coche de referencia 1.96 x 4.26.
- **Edificio de varias unidades por nivel (opción 11, lección de APARTAMENTO FACHADA N2)**: la spec admite `size` (envolvente distinta de 12 x 8), `origin` (posición en la retícula), varios balcones abiertos en la fachada sur y `units` (sufijo " A", " B" en los nombres de cada unidad; las comunes sin sufijo: "Pasillo común"). El validador evalúa cada unidad por separado sumando las comunes; el pasillo común reparte por puertas, no por vanos. Reglas de la tipología: vestíbulo común lo más corto posible desde la escalera (1.3 × 2.6); NUNCA un pasillo común de 12 m ni un patio de luz estrecho entre unidades (el usuario: "no tiene lógica un patio en medio"): la franja central se reparte a las unidades, que pasan a 5.45 de ancho por encima del vestíbulo; cada unidad con pasillo propio de 1.2 en la medianera, lavadero junto a la cocina, baño lineal de 1.6 a todo el ancho con ventana, dormitorio principal al fondo con clóset de 0.75 en la medianera y cabecero en muro interior. Con 4.7 m de ancho NO caben dos dormitorios si el baño y el segundo dormitorio comparten banda: el pasillo no llega a los tres.
- **Casa de dos niveles en el modelo (opciones 12 y 13, Casa Cerromar)**: cada nivel es una spec con `level` ("lvl1"/"lvl2"), `view` (id de la planta de ese nivel), mismo `origin` y `multinivel: true` (el programa de dormitorios se juzga sobre la casa, no por nivel). El solar se modela como envolvente completa: los retiros, el jardín, la marquesina, el deck y la piscina son estancias `ext` (el perímetro de la envolvente es el muro de cerca; la fachada se abre delante de cada porche con pilares); en el nivel 2 el aire sobre jardín y terrazas es zona `void` (sin suelo ni muro perimetral; los muros que lo separan de las estancias son fachada). Lecciones del motor: Revit toma la Z de la curva para muros y suelos (van a la cota del nivel) pero para familias basadas en nivel la Z del punto es un DESFASE (van a Z=0 relativo, `PL()`); las ventanas no pueden cortar un muro partido en dos, por eso el perímetro se construye en tramos continuos; "COMMIT OK" solo si `Transaction.Commit()` devuelve Committed (antes un fallo de Revit hacía rollback silencioso). Marquesina delante de la zona de servicio, no de la sala; el fuego en la fachada frontal bajo la marquesina es válido (muro exterior).
- **Baños siempre en fachada (crítico, usuario)**: todo baño toca un muro exterior (fachada, patio de luz o galería) y lleva ventana: los olores salen por donde entra el aire. Un baño céntrico rodeado de estancias está prohibido aunque tenga extractor (validador `bano_ventila`: error para Baño, aviso para Medio baño). En el nivel de dormitorios los baños en suite se ponen en las esquinas de fachada y el dormitorio se abre a la otra fachada.
- **Pasillos: espacio que se paga y no se vive**: circulación objetivo 4 a 10 % (máximo 12 %). Pasillo de 0.9 a 1.1, nunca más de 4 m, y cada metro reparte a dos puertas como mínimo. Preferir distribuidor cuadrado de 1.2 a 1.5 m, la sala o el estar como distribuidor, y vestidor y baño en suite pasantes desde el dormitorio. La escalera se cuenta como circulación: en una casa de dos niveles un 15 % de circulación con escalera + vestíbulo es el tope. Auditoría con `python3 plan_rules.py` (reparto: circulación %).
- **Librería de elementos**: primero lo nativo de Revit (escalera con `StairsEditScope` y dos tramos rectos + descanso automático, piscina como vaso a −1.50 más lámina "MCP agua" a −0.15, barandillas), después las familias ya cargadas (catálogo `design_rules.json` → `familias`: árboles RPC, sofás y butacas de exterior Talenti, mesa redonda, coche, plaza), y por último descargas: `libraryrevit.com`, `bimsmith.com`, `bimobject.com`, `cadblocksfree.com` piden registro; cualquier `.rfa` que se deje en `C:\Users\deyvi\Documents\RevitMCP\familias` se carga solo al construir (`load_families`). Todo elemento del programa (escalera, piscina, cuarto de bombas, marquesina) debe tener geometría, no solo una habitación con etiqueta.
- **Escalera: el recorrido para subir (crítico, usuario)**: el pie de la escalera se toma desde el vestíbulo, la sala, el comedor o el estar, a la vista desde la entrada; nunca se pasa por la cocina, el lavadero o un baño, ni por un pasillo de servicio (validador `escalera_acceso` = error; el motor arranca el primer tramo por el extremo que da a una estancia social y avisa si ninguno lo hace). En una escalera en U el desembarco cae en el mismo extremo que el pie: el nivel superior se organiza con el ESTAR FAMILIAR en ese extremo, envolviendo el hueco y repartiendo a todos los dormitorios, sin pasillos (Cerromar N2: circulación 5 %). Un vestidor lineal de 1.4 con barra a un lado es válido; en L, 1.8 × 1.8.
- **Exteriores se presentan amueblados (usuario: "que el cliente quede enamorado")**: terraza con grupo de estar (sofá contra la casa, mesa baja, dos butacas enfrente) y grupo de comer (mesa redonda de 4) más plantas en los extremos; balcón y deck con dos butacas y mesa; jardín con árboles; marquesina con los dos coches; la piscina se dibuja con su lámina de agua (no se le crea habitación encima, que taparía el agua) y una nota con el área. Nada delante de correderas ni puertas (0.9 libres). Reglas en `design_rules.json` → `ergonomia.exterior`; el motor las aplica en `do_exterior`.
- **Mobiliario real en planta**: el plano se entrega con clósets (armario lineal dentro del hueco), TV con credenza, mesa de comedor con sillas, lavadora, plato de ducha de familia y bañera/vanity donde corresponda. Un clóset vacío o una sala sin TV ya no se considera "amueblado".

## 3. Orientación de familias (aprendido a golpes)

`FacingOrientation` NO significa lo mismo en todas las familias. Comprobar siempre con la imagen o con la geometría (lado alto, lado del grifo, lado del respaldo).

| Familia | Orientación por defecto (sin girar) | Regla |
|---|---|---|
| `Fregadero de baño - De pie` | Cubeta y grifo hacia +Y. **Viene al revés.** | Girar 180° para pared norte; -90° pared oeste (grifo al oeste); +90° pared este; 0° pared sur. |
| `ADA_Tank_Toilet_4266` | Cisterna hacia -Y... el frente es opuesto a `FacingOrientation`. | -90° para pared este (cisterna al este); +90° pared oeste; 0° pared norte; 180° pared sur. |
| `Shower_columns_15486` | El cuerpo con las llaves va PEGADO al muro y el brazo con el rociador (disco grande) sale hacia el plato. Su vector "frente" no es fiable. | Se orienta por GEOMETRÍA: el arco de mayor radio es el rociador y debe apuntar hacia dentro del plato; el motor lo comprueba (`shower_head_vector`) y gira 180° si está al revés. Nunca el disco contra la pared. |
| `Encimera - Forma en L con fregadero` | Pata 1 a lo largo de X desde el punto de inserción (esquina NO de la pata 1). La pata 2 cae en el extremo OESTE. | Para esquina en muro este usar `flipHand()`. Parámetros de instancia: `Longitud - Pata 1`, `Longitud - Pata  2` (dos espacios), `Ubicación de fregadero` medido desde la esquina. |
| `Bosch FSR HGS3023UC` (fuego) | Panel trasero alto hacia +Y. | -90° pared este, +90° pared oeste, 0° pared norte. Verificar por geometría: vértices con Z > 1.05 m deben quedar del lado del muro. |
| `Bosch Refrigeration` | Puertas hacia -Y. | 0° pared norte, -90° pared este, +90° pared oeste. |
| `T70 - Lama divano` (sofá) | Respaldo hacia +Y. | +90° para respaldo al oeste; -90° respaldo al este; 0° respaldo al norte. |
| `Bed_simple_multiple_sizes` | Cabecero hacia +Y. | +90° cabecero al oeste; -90° al este; 0° al norte. |
| `ADBK_FURN_WardrobeI_I_20973` (armario lineal) | Inserción en el extremo oeste; cuerpo de 0.60 hacia -Y; puertas (frente) hacia +Y. Tipos por ancho: parámetro de tipo `W` (el motor duplica "MCP W=x.xx"). | Espalda (-Y) contra el muro del fondo del clóset; frente hacia el vano abierto. Girar según el lado del vano. |
| `AGRV_FURN_WardrobeL_L_20975` (armario en L, vestidor) | Inserción en la esquina NO; cuerpo hacia -Y; `W` en X, `D2` en Y, fondo `D` 0.55. | Encajar la caja en el hueco del vestidor; verificar en imagen qué muros ocupa la L. |
| `TV - Ecran plat` | Inserción en el centro del frente; cuerpo (0.21) hacia -Y; pantalla hacia +Y. | Espalda (-Y) contra el muro de TV: 0° muro sur, 180° muro norte, +90° muro este, -90° muro oeste. |
| `34` (credenza 2.00 x 0.50) | Centrada; el LARGO va en Y sin girar. | Girar 90° para dejarla paralela a un muro E-O; pegar por caja envolvente bajo la TV. |
| `Mesa Comedor 6 personas` | Centrada; tablero 1.60 en X con sillas (caja 2.36 x 1.59). | Girar 90° si el eje largo del comedor es N-S. Paso de 0.9 alrededor de la caja con sillas. |
| `Washer_320` | Esquina SO en (-0.2, -0.2); caja 0.91 x 0.89 incluye tapa abierta. | Pegar por caja al muro; frente hacia la habitación. |
| `Cubeta de ducha - Desagüe axial` (plato) | Centrada; `Anchura` en X (largo), `Profundidad` en Y (ancho). | El motor duplica el tipo "1200 x 800 mm" con las medidas reales y lo gira 90° si el largo va en Y. |
| `Bañera (1)` | Centrada, 1.68 en X. | Girar 90° si va a lo largo de un muro N-S. |
| `Vanity_double_525` | Esquina SO en (-0.2, -0.2); el LARGO (1.43) va en Y sin girar. | Girar 90° para muro E-O; comprobar en imagen el lado de los grifos la primera vez. |
| `Cama con respaldo de madera` | Cabecero en y = 0 (lado -Y), pies hacia +Y: al revés que `Bed_simple`. | 180° cabecero al norte; -90° al oeste; +90° al este. |
| `CAR_BMW_3_DOORS_10803` / `M_Plaza de aparcamiento` | Coche centrado con el largo en Y; la plaza cae hacia -Y desde su esquina NO. | Plaza 2.4 x 4.8; coche centrado dentro. |

Si una familia no está en la tabla: colocarla, exportar imagen y mirar. Añadirla aquí después.

**Verificación automática (obligatoria)**: el motor lleva la tabla `Engine.ORIENT` con el sentido del frente de cada familia respecto al muro de apoyo (+1 respaldo/cisterna/panel al muro, -1 cubeta/rociador hacia la habitación). `orient_check(inst, muro)` se ejecuta en toda colocación contra muro y gira 180° la pieza si está al revés, dejando un registro "ORIENTACION corregida". Ninguna pieza puede quedar al revés: si aparece una en la imagen, se añade la familia a `ORIENT` y a esta tabla, no se corrige a mano.

## 4. Patrón de colocación en IronPython

```python
M = 1.0/0.3048
def ft(m): return m*M
def P(x, y, z=0): return DB.XYZ(ft(x), ft(y), ft(z))
def place(sym, x, y, rot=0):
    if not sym.IsActive: sym.Activate()
    i = doc.Create.NewFamilyInstance(P(x, y), sym, lvl, DB.Structure.StructuralType.NonStructural)
    if rot:
        DB.ElementTransformUtils.RotateElement(doc, i.Id, DB.Line.CreateBound(P(x, y, 0), P(x, y, 1)), math.radians(rot))
    return i
def fit(i, xmin=None, xmax=None, ymin=None, ymax=None, cx=None, cy=None):
    # pega la caja envolvente al valor pedido (metros)
    doc.Regenerate(); b = i.get_BoundingBox(None); dx = dy = 0.0
    if xmin is not None: dx = ft(xmin) - b.Min.X
    if xmax is not None: dx = ft(xmax) - b.Max.X
    if cx is not None: dx = ft(cx) - (b.Min.X + b.Max.X)/2
    if ymin is not None: dy = ft(ymin) - b.Min.Y
    if ymax is not None: dy = ft(ymax) - b.Max.Y
    if cy is not None: dy = ft(cy) - (b.Min.Y + b.Max.Y)/2
    DB.ElementTransformUtils.MoveElement(doc, i.Id, DB.XYZ(dx, dy, 0)); doc.Regenerate()
    return i.get_BoundingBox(None)
```

- Cara interior de muro exterior de 23 cm: eje ± 0.115. Tabique PYL 7.5 cm: eje ± 0.0375. Dejar 2 cm de holgura.
- Puertas y ventanas: `NewFamilyInstance(punto_en_el_eje_del_muro, simbolo, muro, nivel, NonStructural)`. Alféizar con `INSTANCE_SILL_HEIGHT_PARAM`. Sentido de apertura: comprobar `FacingOrientation` y corregir con `flipFacing()`; lado de bisagra con `flipHand()`.
- Copiar familias desde otro documento abierto con `ElementTransformUtils.CopyElements(src, ids, doc, Transform.Identity, opts)` y **siempre** `opts.SetDuplicateTypeNamesHandler(...)` devolviendo `UseDestinationTypes`; si no, Revit abre un diálogo modal y la conexión se bloquea hasta que el usuario lo cierre.
- Nombres de tipo: `e.get_Parameter(DB.BuiltInParameter.SYMBOL_NAME_PARAM).AsString()`; `Element.Name` falla en IronPython.
- Habitaciones: `doc.Create.NewRoom(nivel, UV)` y etiqueta `NewRoomTag(LinkElementId, UV, vista.Id)`.
- Cambiar vista activa y `ZoomToFit()` fuera de la transacción.
- Tras crear suelos o muros llamar a `doc.Regenerate()` antes de leer `get_BoundingBox`; si no, devuelve `None`.
- Orientar por vector en vez de por ángulo: `rot_to(inst, fx, fy)` gira hasta que `FacingOrientation` coincide con el vector deseado, y luego se comprueba en la imagen qué lado es realmente el frente (tabla de la sección 3).
- Etiquetas de habitación: texto de 2.5 mm con fondo TRANSPARENTE (nunca opaco: tapa puertas y aparatos) y vista a escala 1:50 para plantas de vivienda. Colocarlas en suelo libre, después de amueblar, evitando mobiliario, aparatos y barridos de puerta (`Engine.retag`). En estancias estrechas (< 1.5 m) el texto desborda: mover la etiqueta a una franja libre o desplazar la vecina. Si el usuario dice que las etiquetas tapan cosas, primero reducir texto y quitar fondo, no mover elementos.
- Un `.rvt` guardado con `doc.Save()` genera copias `.0001.rvt`... en la misma carpeta; avisar al usuario.

## 5. Lista de revisión sobre la imagen exportada

Recorrer estancia por estancia y responder sí o no:

- [ ] Cada puerta abre hacia dentro de su estancia, con la bisagra en una esquina de muro real, y ningún barrido cruza otro barrido, un mueble ni un aparato.
- [ ] Lavabos: grifo pegado al muro, cubeta hacia la habitación.
- [ ] Inodoros: cisterna contra el muro.
- [ ] Ducha no visible de frente desde la puerta del baño.
- [ ] Ducha de pared a pared (ancho 0.80 a 1.00), mampara solo en el lado abierto, columna centrada en el lado CORTO del plato con el rociador saliendo a lo largo del lado largo. Nunca una columna suelta, en esquina o con el disco contra la pared, ni un plato que deje rincón detrás.
- [ ] Etiquetas pequeñas, sin fondo opaco, sin tapar puertas, aparatos ni mobiliario, y sin solaparse entre sí.
- [ ] Encimera en L con la esquina en la unión de dos muros; nevera y fuego pegados a la encimera, no sueltos.
- [ ] Fuego no bajo ventana.
- [ ] Sofá con respaldo al muro; cama con cabecero al muro y mesitas fuera del barrido de la puerta.
- [ ] Ninguna pieza cruza un muro ni queda en el hueco de una puerta.
- [ ] Etiquetas con nombre correcto (acentos) y numeración 01..n.
- [ ] Todas las estancias tienen ventana.

Si algo falla, corregir y exportar de nuevo. Presentar al usuario la imagen recortada y una tabla de estancias con áreas.

## 6. Comparar varias opciones

Cuando el usuario pide varias distribuciones, van todas en UN solo archivo de Revit, una al lado de otra, en retícula de 5 columnas x 2 filas (opciones 1 a 5 arriba, 6 a 10 abajo), separadas 4 m, cada una con su envolvente, suelo y una nota de texto con "Opción NN · nombre" encima. Así se comparan a la misma escala en una sola vista. Los archivos por opción sueltos no sirven para elegir. El motor `C:\Users\deyvi\Documents\RevitMCP\engine\op_engine.py` y `specs.json` hacen esto a partir de rectángulos de estancias, puertas, aristas abiertas y entrada.

- **Casa en lote estrecho 6 a 7 × 15 (factor común de plantas bien valoradas: JERARK 6×15 con 203 likes, Corte Architecture 6.9×15)**: dos bandas paralelas al fondo: banda social de 3.5 a 3.7 (sala → comedor → cocina en línea, sin muros, y ella misma es la circulación: pasillos 0 %) y banda privada/servicio de 2.5 a 3.3 (dormitorios, baño de 2.0 × 1.6 ENTRE los dormitorios con puerta desde un micro-vestíbulo de 1 × 1 abierto a la sala, escalera al centro tomada desde la sala, lavado al fondo junto a la cocina). Marquesina en el retiro frontal de 4 a 4.5 m; patio posterior de 1.6 a 2.0 que da luz y ventilación al fondo de la banda social. En dos niveles: baños espalda con espalda sobre un solo muro de instalaciones, principal con vestidor sobre el garage, vacíos sobre terraza y garage. Codificado en `design_rules.json` → `tipologias.casa_lote_estrecho_6x15`.
- **Cocina acotada**: encimera 0.97 de alto y 0.65 de fondo; 0.60 entre encimera y altos; altos de 0.33 de fondo y 0.90 de alto; nevera 0.70 × 2.00 con 0.05 laterales y 0.10 sobre ella; 1.60 desde la nevera hasta el final de la zona de cocción (`ergonomia.cocina.alturas`).
- **Mueble de TV de pared**: 2.90 × 0.45 × 2.30 (base 0.48, panel 1.12, torres de 0.28) cuando el muro de TV mide ≥ 3.2; si no, credenza de 2.00 (`ergonomia.mueble_tv`).
- **Sofá flotante**: si la TV queda a más de 3.5 m del sofá pegado a la fachada, el sofá se adelanta hasta 3.2 m dejando ≥ 0.9 de paso detrás (motor `do_living`). Balcón estrecho con corredera central: sillas ligeras en la barandilla mirando afuera + mesita; la corredera solo bloquea una franja de paso de 0.6. Piscina: además del vaso y el agua, una región rellena azul "MCP Piscina" en la vista (el vaso queda bajo el rango de vista). Jardín: ningún árbol en la franja de 1.2 que va de la puerta de entrada a la calle.
- **Deck de piscina con tumbonas (usuario: "mira esto qué mal" ante dos butacas y un disco verde)**: el deck que toca la piscina lleva tumbonas (familia `17`, 0.65 × 1.63) perpendiculares al borde del agua con los pies hacia la piscina, mesita entre ellas y macetas en las esquinas lejanas. Elegir familias por su lectura en planta sombreada: `Table ronde - Petit` se ve como un disco verde y `Seating-LAMMHULTS` como una caja, así que en exteriores se usan `Poltrona Febo` (butaca), `Table basse - Verre` (mesa baja), `HAY CPH20` (mesita) y `M_Silla-Breuer` (silla ligera). Manual: `ergonomia.exterior.deck_piscina` y `simbolos_planta`.
- **Vanos abiertos son entradas (usuario: "no permitir muebles así en la entrada")**: una corredera al balcón o terraza, o una abertura sin puerta entre estancias, deja una franja de paso de 0.9 m a cada lado (+0.2 en los extremos) libre de mobiliario. El motor esquiva esas franjas con el sofá (también cuando flota), la mesa de centro, el comedor y los exteriores (`pass_zones`), y el control de calidad marca ERROR para cualquier mueble que las pise (`design_rules.json` → `circulacion.vanos_libres`).
- **Ventanas nunca sobre un vano abierto (usuario: "¿es correcto esto?" ante una ventana pintada encima de la corredera del balcón)**: en `build_windows` los vanos de `open` bloquean el muro igual que las puertas, con 0.30 m de margen a cada lado; la ventana se centra en el tramo ciego que queda. El muro ya se construye partido en el vano (la corredera es hueco real), así que el error era solo de colocación de la ventana. `build_openings` queda como red de seguridad si algún vano exterior cayera sobre un muro continuo.
- **Cama y puertas**: el plan de cama descuenta las zonas de acceso de TODAS las puertas de la habitación (también las que entran por un nicho) sobre la franja de 1.91 desde el cabecero; cabe con dos mesitas (2.32) o, penalizado, con una (1.91). Si la única fachada es el muro del cabecero, la ventana va alta (alféizar 1.5) sobre la cama. Las tres puertas de un dormitorio con vestidor y baño en suite se agrupan en la misma esquina (Cerromar D2) para dejar el resto del muro libre.

## 6c. Lámina de presentación por nivel (render cenital con cotas)

El cliente recibe una lámina por nivel al estilo "render cenital sobre fondo oscuro con nombre y medidas en cada estancia y cotas totales" (petición del usuario, 2026-09-06). Flujo, todo en `Documents\RevitMCP\engine`:

1. Vista 3D cenital por nivel: `View3D.CreateIsometric` + `SetOrientation(eye arriba, up +Y, forward -Z)`, caja de sección = envolvente de la opción + 0.3 m en planta, Z desde 0.05 (para ver la escalera del nivel de abajo) hasta cota del nivel + 2.1 (corta muros y deja ver el mobiliario), `DisplayStyle.Realistic`, detalle fino, ocultas Levels/Grids/SectionBox/Rooms/RoomTags/TextNotes/Sections/RoomSeparationLines. Exportar con `ImageExportOptions` (SetOfViews, PixelSize 4000). Vistas ya creadas: "MCP Presentacion N1" y "MCP Presentacion N2".
2. Volcar ventanas, puertas, coches, árboles y plantas de la opción: `dump_elems.dump(D, DB, opt, ox, oy, W, H, z_nivel)` desde `execute_revit_code` → `built/opNN_elems.json` (filtra por la BASE del elemento, no por el centro).
3. Montar la lámina: `/usr/bin/python3 presentacion.py <render.png> built/opNN.json built/opNN_elems.json "Título" salida.png`. Calibra con la caja de contenido del render (cara exterior del muro perimetral = eje ± 0.115), pinta fondo oscuro, tapa los vacíos, dibuja muros (fachada 0.23, tabique 0.085, barandilla, cerca) a partir de la spec construida, ventanas y hojas de puerta con su arco desde Revit, coches, árboles y macetas en planta (las familias RPC salen como manchas rojas en el render), etiqueta nombre + "ancho x fondo" en cada estancia, cota total arriba (verde) e izquierda (dorado) y cadenas parciales por la fachada norte y oeste.
4. Suelos por uso para que el render se lea: el motor crea tipos "MCP cesped" (Hierba), "MCP deck" (Tablones de madera), "MCP pavimento" (Asfalto gris claro) y "MCP vaso" (Smooth - Aqua, fondo de la piscina visto a través del agua) y los asigna por nombre de estancia (`FLOOR_MATS`). La piscina no lleva forjado a cota 0.

## 6b. Referencias de UX residencial (para seguir aprendiendo)

El libro que tiene claras las reglas de recorrido y privacidad es **Christopher Alexander, *A Pattern Language*** (patrones 112, 127, 130, 144, 185-191); las medidas salen de **Neufert** (clóset 0.60 de fondo, 0.55 mínimo; percha 0.50) y de las **NKBA Bathroom Planning Guidelines** (ducha 0.80 x 0.80 mínimo, 0.90 x 0.90 recomendada; holguras de lavabo e inodoro). Libros que fundamentan estas reglas y de los que se sacan las siguientes: Christopher Alexander, *A Pattern Language* (patrones 127-200: secuencia de intimidad, entrada, cocina-comedor, dormitorios, baños); Ernst Neufert, *Arte de proyectar en arquitectura* (medidas y holguras de cada aparato y mueble, baños en un solo muro de instalaciones); Julius Panero, *Las dimensiones humanas en los espacios interiores* (antropometría de baños, cocinas y dormitorios); NKBA *Kitchen & Bathroom Planning Guidelines* (triángulo de trabajo, distancias a puertas, 31 reglas de baño); Sarah Susanka, *The Not So Big House* (recorridos, vistas desde la entrada, espacios de uso real); Francis Ching, *Arquitectura: forma, espacio y orden* (circulación, aproximación, entrada); Alain de Botton, *La arquitectura de la felicidad* (experiencia). **Criterio de fuentes (usuario)**: se aprende de planos VALORADOS (Pinterest con ≥ 80 likes, ideal ≥ 100; ArchDaily con planta publicada, cuenta del usuario; Houseplans/HomePlans más vendidas), y se extrae el factor común de aprovechamiento del espacio, nunca el estilo ni el coste de obras de autor ("no enfocarnos en estructuras tan caras o elogiadas, sí aprender cómo aprovechan los espacios"). Cada lámina analizada se anota en `design_rules.json` → `fuentes_referencia.laminas_analizadas` y su regla va a `ergonomia`/`tipologias` y a `plan_rules.py`. Tablero de referencia: https://co.pinterest.com/cortearchitecture/. Pinterest es una buena fuente de plantas de baños y cocinas bien valoradas (buscar "bathroom layout 1.6 x 2.8", "planos de baños pequeños medidas", "cocina en L medidas"): se usan para contrastar disposiciones, nunca para copiar medidas sin verificar con Neufert/NKBA. Colecciones de plantas bien valoradas para comparar: Houseplans.com y HomePlans.com (más vendidas, con reseñas), ArchDaily (proyectos con planta), RoomSketcher (galería de 3 dormitorios). Cada regla nueva que salga de ahí se añade a la sección 2 y a `design_rules.json`.

## 7. Familias disponibles en este equipo

`Plano_10_Opciones.rvt` ya contiene, además de las de `APARTAMENTO FACHADA` (inodoro, lavabo de pie, columna de ducha, encimera en L, fuego y frigorífico Bosch, sofá T70, mesa de centro, mesa redonda, cama, mesita), las 84 familias importadas de `PLANTA CASA 32 ITALIANO.rvt`: armarios lineal y en L, TV (32 a 50"), credenza `34`, mesa de comedor de 6 con sillas, sillas, escritorio, estantes, lavadora (`Washer_320`, carga superior), lavavajillas, nevera side-by-side, campana, módulos de cocina Miele e isla, platos de ducha (axial parametrizable y en ángulo 0.80 a 1.80), bañera, vanity doble, lavabo con mueble, inodoro suspendido, armario de baño, sofás (Sleeve, Blade, seccional, esquinero), butacas, mesas auxiliares, coche BMW y plaza de parqueo. Catálogo con cajas, inserción y parámetros en `design_rules.json` → `familias`. Para importar más desde otro `.rvt` abierto: `CopyElements` de los `FamilySymbol` con `SetDuplicateTypeNamesHandler` → `UseDestinationTypes`, resolviendo los documentos POR TÍTULO (`uiapp.Application.Documents`), nunca con `doc`, porque `doc` es el documento activo y el usuario puede cambiarlo entre llamadas. Fuentes para buscar familias mejores: `design_rules.json` → `fuentes_familias` (libraryrevit.com, revitfamiliesfree.com, boracity.com, rdstudio.co, bimobject.com, revitcity.com).

## Regla de guardado (obligatoria)

`doc` en `execute_revit_code` es el documento ACTIVO de la UI y el foco cambia entre llamadas (abrir/activar documentos, crear vistas, exportar). **Nunca** `doc.Save()` ni transacciones sobre `doc` a secas: resolver por título en cada llamada y comprobar antes de guardar:

```python
docs = {d.Title: d for d in uidoc.Application.Application.Documents}
D = docs["<titulo>"]; assert D.Title == "<titulo>" and D.Title not in ("PLANTA CASA 32 ITALIANO", "APARTAMENTO FACHADA")
D.Save()
```

Archivos que jamás se guardan: `PLANTA CASA 32 ITALIANO.rvt`, `APARTAMENTO FACHADA.rvt`. Incidente 2026-09-06: un `doc.Save()` destinado al solar guardó la casa modelo (sin cambios de contenido, respaldo `.0002.rvt`).


## Revisión de circulación para vistas ambientales
Aplicar también a dioramas y antes/después las reglas de vanos libres y sofá flotante: comprobar recorridos continuos y anchos libres, no solo ausencia de intersección física. Para ESTAR se confirmaron DOS corredizas, superior e izquierda; no convertir la superior en ventana. No modificar un modelo fuente en una tarea de presentación. Seguir el control obligatorio de accesos y circulación en ../design/SKILL.md y registrar limitaciones de medición.


## Presentación fiel por elemento
En imágenes derivadas, la distribución original es invariante: preservar ElementId, posición, huella, orientación y escala al cambiar cámara. Aplicar «Fidelidad por elemento» de ../design/SKILL.md. Las familias de símbolo/RPC sin triángulos requieren proxy documentado en la escena de presentación, no colocación generativa a ojo. Distinguir posiciones medidas de apariencia aproximada y no modificar el modelo fuente.

## Entregar a una version anterior de Revit

Un `.rvt` **nunca** baja de version (no existe "guardar como 2024"). Cuando alguien pida el modelo en una version anterior, exportar los tres formatos a una carpeta `<proyecto>_para_<version>` y acompanarlos de un LEEME:

```python
docs = {d.Title: d for d in uidoc.Application.Application.Documents}
D = docs["<titulo>"]
# IFC: exige transaccion; hacer RollBack para no dejar el documento modificado
opt = DB.IFCExportOptions(); opt.FileVersion = DB.IFCVersion.IFC2x3CV2; opt.ExportBaseQuantities = True
t = DB.Transaction(D, "Export IFC"); t.Start(); D.Export(carpeta, "nombre", opt); t.RollBack()
# DWG de hojas (sin transaccion)
dwg = DB.DWGExportOptions(); dwg.FileVersion = DB.ACADVersion.R2013; dwg.MergedViews = True
D.Export(carpeta, "Hoja", List[DB.ElementId]([s.Id for s in hojas]), dwg)
# PDF combinado de hojas
pdfo = DB.PDFExportOptions(); pdfo.Combine = True; pdfo.FileName = "planos"; pdfo.HideCropBoundaries = True
D.Export(carpeta, ids, pdfo)
```

IFC 2x3 CV2 lleva geometria completa y medible (se abre con Archivo > Abrir > IFC o se vincula), pero deja de ser familias parametricas. El DWG sirve para vincular en CAD y el PDF para revisar sin Revit. Decir siempre al usuario que la unica via para conservar el modelo parametrico es que el destinatario instale la version igual o superior.

## Traspaso completo a una version anterior (2025 -> 2024)

Cuando el destinatario necesite **editar** y no pueda instalar la version del archivo, se reconstruye el modelo como nativo. Scripts: `engine/dump_modelo.py` (vuelca), `engine/rebuild_modelo.py` (reconstruye: `crear` esqueleto, `completar` carpinteria y estructura, `documentar` vistas y hojas), `engine/familias_2024.py` (genera .rfa desde las plantillas metricas de la version destino). Resultado medido en Casa Sobrina: 205 muros, 36 losas, 84 de 85 huecos, 21 pilares, 22 vigas, 20 zapatas, 16 vistas, 8 hojas, 169 textos, 30 regiones.

**Lecciones que cuestan horas si se ignoran:**
- **Dos Revit a la vez**: el primero toma el puerto 48884 y el segundo el 48885. `tools/rvt.py <puerto> <script.py>` habla con cualquiera por HTTP (`POST /revit_mcp/execute_code/`). Aun asi es mas fiable dejar **una sola instancia** abierta y usar el canal normal.
- **Cuadros modales = cuelgue total**: cualquier aviso de Revit bloquea la cola de pyRevit Routes para siempre. Diagnostico: `EnumWindows` por PowerShell y leer el contenido con `AutomationElement.FromHandle`. Solucion: un vigilante que acepte los avisos (`scratchpad/nanny3.ps1`).
- **Nunca un `IFailuresPreprocessor` propio en IronPython**: al llamar Revit de vuelta a Python se bloquea la cola. Y `SetForcedModalHandling(False)` + `SetDelayedMiniWarnings(True)` provocan "An internal error has occurred" al guardar.
- **Una transaccion por elemento**: un error del tipo "No es posible cortar del muro el ejemplar de ..." anula la transaccion entera; con transacciones individuales solo se pierde ese elemento.
- **Documento huerfano con transaccion abierta** = todo lo posterior falla ("El archivo esta abierto por otro usuario", "internal error" al guardar). Cerrar siempre el documento tras guardar y comprobar `app.Documents`.
- **SaveAs sobre un .rvt existente de otra estirpe** falla: borrar el destino antes.
- **Geometria**: volcar puntos con 9 decimales (5 rompe `CurveLoop.Create`); admitir contornos de 2 arcos (circulos); encadenar el inicio de cada curva al final de la anterior.
- **Tipos de sistema**: `CompoundStructure.CreateSimpleCompoundStructure` (no `CreateCompoundStructure`); en suelos y cubiertas `cs.EndCap = NoEndCap`; al duplicar un tipo de suelo evitar los de losa de cimentacion o los suelos nacen en la categoria equivocada.
- **Texto**: en IronPython `str` YA es unicode; las cadenas de Revit no se decodifican. `json.dumps(ensure_ascii=True)` revienta con acentos: escribir el JSON en UTF-8 con `ensure_ascii=False`.
- **Lo que no se puede traspasar**: las cotas (dependen de referencias de geometria) y las familias cargables guardadas en la version nueva (un .rfa tampoco baja de version). Las familias se regeneran desde `Metric *.rft` de la version destino.

## Reglas de estudio para la documentacion

- **Lineas de corte y ejes: solo en la planta ARQUITECTONICA** (la que va en la hoja 02). En el resto de plantas, incluida la dimensionada, y en secciones y detalles se ocultan `OST_Sections` y `OST_Grids` por vista. Las lineas de seccion cruzan todas las plantas y se confunden con ejes.
- **Nombres de espacio en todas las secciones**, en texto pequeno (2 mm) para no tapar el dibujo. Si el modelo no tiene habitaciones, se leen de los textos que el autor puso en planta.
- **Las secciones llevan informacion de material de lo que el corte secciona**, con directriz corta junto al elemento.
- **Antes de dar por bueno un dibujo, exportar la vista o la hoja y mirarla.** En esta sesion, cinco problemas seguidos (encuadre, recorte de anotacion, extension de niveles, cotas borradas, viewports fuera del marco) solo se vieron en la imagen, no en los contadores del script.
- **Comprobar la version del .rvt antes de nada** con `DB.BasicFileInfo.Extract(ruta).Format`. Abrir un archivo de 2024 en 2025 y guardarlo lo convierte a 2025 sin vuelta atras: si el destinatario usa 2024, trabajar en 2024 desde el principio.

## Normativa dominicana: los reglamentos estan en `/opt/revit/NORMAS`

**Consultar siempre el PDF antes de afirmar un valor.** Estan los reglamentos oficiales del MOPC: R-001 sismico, R-002 estacionamiento, R-005 dibujo de planos, R-007 sin barreras arquitectonicas, R-008 sanitarias, R-016 espacios minimos, R-024 geotecnicos, R-027 mamposteria, R-028 acero, R-031 circulacion vertical, R-033 hormigon armado. Varios estan escaneados (R-005, R-002, R-003, R-009, R-010): no tienen texto extraible, hay que **renderizar la pagina y leerla** con `pymupdf` (`d[i].get_pixmap(dpi=110).save(...)`).

Los valores numericos ya extraidos estan en `engine/normas_rd.py` y los usa el validador.

### R-005 · Dibujo de planos

- **Escalas admitidas en dibujo arquitectonico (tabla 4.1): 1:1, 1:5, 1:10, 1:20, 1:50, 1:100, 1:200.** No admite 1:25 ni 1:75. Un detalle de cocina o bano se dibuja a **1:20**, no a 1:25; una seccion larga va a **1:100**, no a 1:75.
- Las escalas se indican **en el cajetin**, la principal en letra grande y las secundarias en letra menor, **repetidas junto a cada dibujo**.
- **Formatos DIN serie A** (tabla 2.1): A4 210x297 margen 5 mm; A3 297x420, A2 420x594, A1 594x841, A0 841x1189, todos con margen 10 mm.
- **Cajetin (tarjeta)**: maximo 165x185 mm con los sellos encima, o 120x275 mm con los sellos a la izquierda. Contenido obligatorio (3.4): nombre del proyecto y direccion de obra; nombre y firma del cliente **en todos los planos**; nombre, firma, colegiatura, direccion y telefono del responsable **en todos los planos**; y nombre, firma y colegiatura de cada proyectista en los planos de su area (arquitectura, estructural, electromecanica).
- **Grosores de linea (tabla 5.1)**, a 1:50 / 1:100: superficies cortadas 0.7 / 0.5; aristas vistas 0.35 / 0.25; cotas, reticula y rotulos 0.25 / 0.18; partes ocultas a trazos 0.35 / 0.25; planos de corte 0.7 / 0.5; ejes 0.35 / 0.25.
- **Acotacion (7.2)**: se acota **en plantas, elevaciones y secciones**. En plantas se inscriben todas las dimensiones exteriores e interiores, disponiendolas de modo que **quede libre la superficie central de los espacios**. Esa frase es la que justifica la regla de rotulacion: el centro del espacio se reserva para el nombre, el area y el N.P.T.

### R-016 · Espacios minimos de la vivienda urbana

Valores criticos y satisfactorios (lado minimo, area critica, area satisfactoria):

| Espacio | Lado min. | Critico | Satisfactorio |
|---|---|---|---|
| Sala (hasta 3 pers.) | 2.40 m | 5.76 m² | 6.48 m² |
| Comedor (hasta 3 pers.) | 2.40 m | 5.76 m² | 6.48 m² |
| Cocina paralela (hasta 4) | 1.80 m | 3.78 m² | 4.32 m² |
| Cocina lineal (hasta 4) | 2.70 m | 4.05 m² | 4.86 m² |
| Cocina en L (hasta 4) | 2.10 m | 4.41 m² | 5.04 m² |
| Sala-comedor (1-2 pers.) | 2.10 m | 6.93 m² | 7.92 m² |
| Dormitorio sencillo sin closet | 1.80 m | 5.94 m² | 6.76 m² |
| Dormitorio doble sin closet | 2.40 m | 7.92 m² | 9.10 m² |
| Dormitorio matrimonial sin closet | 2.40 m | 8.64 m² | 9.54 m² |
| Closet | 0.60 m | 0.42 m² | 0.52 m² |
| Patio de servicio | 1.10 m | 2.31 m² | 3.15 m² |

**Altura libre: 2.40 m critica, 2.60 m satisfactoria.** El closet **no se incluye** en el area del dormitorio: se suma aparte, su alto no baja de 1.50 m, y su N.P.T. respecto al del dormitorio esta entre 0.05 y 0.30 m.

### R-007 · Sin barreras arquitectonicas

Puerta **0.85 m** libre en cualquier punto del edificio; quicio maximo 0.02 m; manillas entre 0.90 y 1.20 m. Pasillo **1.10 m** (1.80 m si cruzan dos sillas), 0.90 m dentro de la vivienda. Giro de silla 1.50x1.80 a 90 grados y 1.80x1.90 a 180. Rampa al **8 %** en edificios y **12.5 %** dentro de vivienda, ancho 1.30 m (0.85-0.95 en vivienda), descansos de 1.50-2.00 m cada 9.00 m y pasamanos a ambos lados desde 1.50 m de longitud. Escalera accesible: huella 0.32 y contrahuella 0.14, pasamanos prolongado 0.45 m arriba y abajo, cambio de textura 1.20 m antes del arranque. Inodoro accesible a 0.46-0.60 m con barras a 0.10-0.15 m del borde. Acera de 1.20 m con pendiente transversal maxima del 1 %.

### R-002 · Estacionamiento

Una plaza por vivienda unifamiliar y por apartamento (0.80 si es de una habitacion); a partir de **20 unidades**, una plaza de visitantes por cada 10. Plaza **2.50 x 5.00 m** con pasillo de 6.00 m en doble linea. Calle cerrada de mas de 50 m: area de retorno. Plazas reservadas (R-007 4.7): 1 por cada 50 hasta 100 plazas, luego 2 + 1 por cada 100; ancho 3.30 m al aire libre y 3.50 m en garaje, siempre en planta baja.

### R-031 · Escaleras y rampas

- **Escalera recta: huella 0.27 a 0.31 m; contrahuella 0.16 a 0.18 m** (art. 48).
- Altura libre minima sobre la huella: **2.10 m** (art. 50).
- **Maximo 14 contrahuellas seguidas sin descanso en edificios residenciales**, 17 en los demas (art. 36).
- Profundidad del descanso: **igual al ancho libre del tramo** (art. 34).
- Pasamanos a **0.90 m** maximo (+0.05 de holgura), separados 40-50 mm de la pared (art. 21 y 25).
- **Rampas: pendiente maxima 8 %**, con L ≥ 12.5 H; descansos de 1.50 m cuando el tramo supera 9.00 m o al cambiar de direccion; altura libre 2.10 m; piso antideslizante (art. 57 a 62).

## Juego de planos: contenido, N.P.T. y validacion

### Contenido minimo por dibujo

| Dibujo | Escala (R-005) | Debe llevar |
|---|---|---|
| Planta arquitectonica | 1:50 o 1:100 | Nombre, area y **N.P.T.** de cada espacio; cotas exteriores e interiores dejando libre el centro de los espacios; marcas de seccion y de detalle; carpinteria identificada; norte; escalera con flecha de subida |
| Planta de conjunto | 1:100 o 1:200 | Retiros, linderos, acceso, areas exteriores |
| Planta de techos | 1:100 | Pendientes, bajantes, pretiles, cota de coronacion |
| Elevaciones (las 4) | 1:50 o 1:100 | Terreno natural, N.P.T. de cada planta con su cota, altura total y entrepiso, materiales, alfeizares y dinteles |
| Secciones | 1:50 o 1:100 | Niveles con cota, cadena vertical, **materiales de lo seccionado**, nombres de espacio |
| Detalles de cocina y banos | **1:20** | Cotas entre caras, aparatos, revestimientos con altura, topes y gabinetes |

### El N.P.T. no es la cota del nivel

El nivel de Revit suele coincidir con la **cara superior de la losa estructural**, y el N.P.T. cambia de un espacio a otro. Se mide la losa que hay debajo de cada espacio y se rotula esa cota. En Casa Sobrina las losas interiores coronan a 0.00 y las **exteriores a -0.10**: doce espacios llevan `N.P.T. -0.10`. Rotular todo a ±0.00 habria sido un error de obra.

### Rotulacion de espacios

Un solo texto por espacio, **tres lineas centradas**: nombre, area y N.P.T.

- Tamano **proporcional al espacio**, probando de 2.5 mm hacia abajo, **minimo 1.8 mm**: por debajo no se lee impreso.
- No puede pisar muros, mobiliario, aparatos, escaleras ni el barrido de las puertas. Se busca hueco libre con una rejilla y se comprueba la caja del texto contra la de cada elemento.
- Los rotulos ya colocados cuentan como obstaculo.
- Si no cabe dentro (banos, vestidores), se coloca **fuera con directriz**.
- Nunca meter `OST_Site` ni `OST_Parking` entre los obstaculos: la losa del solar bloquearia todas las posiciones.
- Las habitaciones de Revit se crean solo para **medir**; despues se borran, porque su relleno interior tapa el dibujo.
- **Al cambiar la escala de una vista hay que recolocar los rotulos**: su tamano en el modelo es proporcional a la escala.

### Validador

```python
import validar_juego_planos as V, rotular_espacios as R
print(V.validar(doc, DB, rotulador=R))
```

Comprueba escalas contra R-005, N.P.T. y areas en plantas, cotas en plantas, elevaciones y secciones, niveles, notas de material, escala de detalles, cajetin y formato, vistas fuera del marco o solapadas, numeros de hoja repetidos, rotulos que pisan geometria, **areas de espacio contra R-016** y **escaleras contra R-031**. Ademas lista lo que solo puede revisar una persona: firmas y sellos CODIA, coherencia entre disciplinas, que cada marca apunte a su lamina, cuadros de areas y carpinteria, norte y escala grafica, y una impresion de prueba a tamano real.

**Ejecutarlo antes de cerrar cualquier juego** y dejar el informe junto a los entregables.


## Montaje de láminas: `engine/laminas.py`

Todo el montaje del juego está en un solo módulo, para no repetirlo:

```python
import laminas as L
L.acotar_niveles(doc, DB, v)      # extensión de los niveles al ancho del recorte
L.ocultar_ayudas(doc, DB, v)      # cámaras y marcadores de vista fuera del dibujo
L.limpiar_fuera(doc, DB, v)       # borra anotación abandonada fuera del recorte
L.cotas_de_niveles(doc, DB, v, dtipo)   # cadena vertical en elevación o sección
L.cotas_planta(doc, DB, v, dtipo)       # cadenas de paños y cota total en planta
L.notas_material(doc, DB, v, tt)        # notas de material con directriz
L.ajustar_titulo(doc, DB, vp)     # la línea de título al ancho del dibujo
L.acomodar(doc, DB, hoja)         # reparte los viewports en filas dentro del área útil
L.revisar(doc, DB, hoja)          # ¿se sale del marco? ¿se solapan?
```

### Siete trampas que costaron una sesión entera

1. **La línea de título del viewport entra en su caja.** Si mide 1.29 m y el dibujo 0.37 m, la vista "se sale del marco" aunque el dibujo quepa de sobra. `vp.LabelLineLength = ancho_del_recorte / escala`.
2. **Los niveles no los recorta el crop.** Hay que darles extensión específica de vista. Y `SetCurveInView` exige una curva **coincidente** con la del datum: se reutiliza su recta y solo se mueven los extremos. Si la vista arrastra una extensión 2D antigua que quedó fuera del recorte actual, `GetCurvesInView` devuelve vacío y Revit responde *"curve not coincident"*: **primero se devuelve la extensión a `Model`, se regenera, y luego se pasa a `ViewSpecific`**.
3. **`FilteredElementCollector(doc, vista.Id)` devuelve 0 elementos de modelo si la vista no se ha dibujado nunca en la sesión.** Para medir o acotar hay que recorrer el documento y filtrar por nivel y por el recorte; para contar anotación, filtrar por `OwnerViewId`.
4. **Los elementos pueden estar ocultos uno a uno en la vista.** `IsHidden(v)` lo dice. En este archivo había 112 elementos de modelo ocultos en la planta de Nivel 1 y 123 en la de Nivel 2: la planta salía **vacía** y ningún contador lo delataba. Antes de dar por buena una vista, **exportar la imagen y mirarla**.
5. **Revit separa las líneas de un `TextNote` con `\r`, no con `\n`.** Con `\n` el texto sale todo pegado.
6. **Una cota abandonada a 60 m del dibujo** no se ve trabajando pero engorda la caja del viewport. Se borra por criterio de *sobresalir*, no de *estar entera fuera*.
7. **El recorte de anotación no puede ser más estrecho que la anotación.** Si la cadena de cotas cae fuera, no se dibuja y el validador la da por inexistente. Holgura típica: 2.0-2.6 m a izquierda y abajo, 4.2 m a la derecha si hay notas de material.

### Notas de material cuando el modelo no las tiene

Los tipos genéricos de Revit (`Por defecto - 20 cm`) no llevan material asignado. Escribir el nombre del tipo en el plano no informa de nada. Se **mide el espesor real** en el modelo y se completa con la especificación del proyecto, la misma redacción que llevan las secciones. En puertas y ventanas sí hay materiales reales cargados en la familia y se usan.


## Cómo dibuja este estudio (leído de `PROYECTO PLANTATION`, Promotora Elián)

Esto no es teoría: está medido sobre el archivo del arquitecto responsable (Arq. Ricardo Javier, CODIA 11496). **Cuando haya conflicto entre esta sección y un criterio general, manda esta sección.**

### El juego completo son 21 láminas, no 6

La lámina 1 lleva un **ÍNDICE** (una leyenda, franja vertical a la izquierda) que enumera todo el expediente por disciplina:

| # | Disciplina | Contenido |
|---|---|---|
| 1 | **A. Arquitectónicas** | Índice de dibujos · localización en el Caribe · en la República Dominicana · en Puerto Plata · ubicación del proyecto · planta de conjunto · vistas exteriores |
| 2 | | Plantas arq. **amuebladas** 1er y 2do nivel |
| 3 | | Planta de techo |
| 4 | | Plantas **dimensionadas** 1er y 2do nivel |
| 5 | | Elevación frontal · elevación posterior |
| 6 | | Elevación lateral izquierda · lateral derecha |
| 7 | | Sección A-A · sección B-B · **detalles cocina** · **detalles baño** |
| 8 | | Render exteriores |
| 9-14 | **E. Estructurales** | Especificaciones · losa de fundación (zapata) · zapata muro de mampostería · zapata de columnas y muros de hormigón · refuerzo de losas · detalle columna · aberturas en mampostería · conexión muro no estructural · encofrados (viga, losa, escalera, columna, andamios) |
| 15-17 | **IS. Sanitaria** | Agua potable 1er/2do nivel · agua residual 1er/2do · desagüe pluvial · detalles típicos · leyenda sanitaria |
| 18-21 | **IE. Eléctrica** | Luminarias 1er/2do · TC/TV/teléfono 1er/2do · diagrama unifilar · elevación de alimentación · alimentación A/A split · paneles · leyenda eléctrica |

La parte arquitectónica que se entrega en Revit son **6 láminas**: 1 localización/ubicación, 2 planta de conjunto, 3 plantas 1er-2do nivel, 4 elevaciones frontal-posterior, 5 elevaciones izquierda-derecha, 6 secciones + detalles.

### Formato y escalas reales

- **Cajetín `MARCO PROMOTORA ELIAN 24 X 36`, tipo `A0 portrait 000`: 0.91 × 0.61 m** — es una hoja **24"×36" (ARCH D)**, apaisada, no un A0. El cajetín es la franja derecha.
- Escalas en uso: **1:25** (detalles y alzados de cocina y baños), **1:50** (plantas y elevaciones), **1:75** (planta de conjunto y secciones), **1:100** (conjunto reducido), **1:200** (planimetría).
- **1:25 y 1:75 no están en la tabla 4.1 del R-005** (que admite 1:20 y 1:100). El estudio las usa igualmente y el juego se aprueba. Regla: **respetar la escala del estudio y no "corregirla" a R-005 sin preguntar**; si se hace un juego nuevo desde cero, usar las de R-005.
- Cada dibujo lleva su título en texto de **5 mm**, subrayado con una línea, y `ESC. 1:50` en **2.3 mm** al final de esa línea. **No se usan los rótulos de viewport de Revit** (todos vienen vacíos).

### Rotulación de espacios: dos textos, no uno

El estudio **no usa habitaciones de Revit**: cero habitaciones, cero etiquetas de habitación en todo el archivo. Cada rótulo son **dos notas de texto sueltas**:

```
NOMBRE            <- tipo "Arial 2.4 mm", 1.50 mm, dos líneas: nombre + área
21.62 M2
◔ N.P.T+0.15 →    <- tipo "NPT", 1.40 mm, texto aparte, con su símbolo de nivel y flecha
```

- El área se escribe **`21.62 M2`** (M2 en mayúsculas), no `m²`.
- El nivel se escribe **`N.P.T+0.15`**: sin espacio, sin `±`, con el signo pegado. Los baños llevan **`N.P.T+0.13`** — el estudio sí distingue el espesor del acabado por espacio.
- **Los espacios que no cierran (COMEDOR, LAVADO, COCINA CALIENTE, BBQ, PISCINA) van sin área.** El propio autor los deja sin medir. No inventar un área para ellos.
- Cuerpo de letra **1.40-1.50 mm**, mucho menor que los 2.5 mm que parecen razonables a ojo: a 1:50 el bloque queda diminuto y se lee perfecto impreso.

### Planta arquitectónica: amueblada y sin cotas

- La planta de la lámina 3 es la **amueblada**: mobiliario completo dibujado (camas con ropa de cama, sofás, comedor con sillas, isla de cocina, electrodomésticos, **los dos carros en la marquesina**), aparatos sanitarios, y **símbolos eléctricos** (tomacorrientes, interruptores) sobre los muros.
- **No lleva cadenas de cotas.** Las cotas van en la vista duplicada `Nivel 1 Dimensionada` y en su propia lámina (índice 4). Una planta amueblada sin cotas **no es una incidencia**: es la organización del juego.
- **Toda puerta y ventana etiquetada** con `M_Etiqueta de puerta1` / `M_Etiqueta de ventana1`: un círculo con tres líneas — ancho / alto / marca (`0.90 / 2.10 / P3`, `1.20 / 1.20 / V2`).
- **Las tablas van en la lámina de plantas**: `Tabla de planificación de puertas` (Marca, Anchura, Altura, Recuento — total 25) y `Tabla de ventanas` (Marca, Altura, Anchura, Recuento — total 15).
- **Marcas de sección 1 y 2** con línea de trazo y punto cruzando toda la planta y su tag en los dos extremos.
- **Marcadores de alzado interior**: un círculo con el número de lámina (`6`) y las letras `A`, `B`… en las puntas, colocados dentro de cocina, baños y vestidores.
- **Escalera con las contrahuellas numeradas** (1…18), línea de corte y la palabra `ARRIBA` con flecha.
- **Símbolo de norte** (`Norte2`) en la planta y en el conjunto.
- Área total del nivel escrita bajo el título: `PLANTA ARQUITECTONICA PRIMER NIVEL` / `166.89M2` / `ESC. 1:50`.

### Planta de conjunto (lámina 2, 1:75)

Solar completo con **linderos, la CALLE rotulada** como banda gris, acceso y rampa, piscina y BBQ dimensionados, y sobre todo **los retiros acotados a las cuatro colindancias** (2.89, 2.00, 2.60, 2.00, 5.75, 5.10, 3.05, 3.10). Los espacios llevan **solo el nombre**, sin área ni N.P.T. En la lámina 1 se repite reducida a 1:100 con `AREA DE CONSTRUCCION 365.64M²` y `AREA DEL SOLAR: 305.08M²`.

### Elevaciones (láminas 4 y 5, 1:50)

- **No llevan cadena de cotas.** La altura se comunica con **banderolas de nivel**: `Nivel 4 – 7.30`, `Nivel 3 – 6.00`, `Nivel 2 – 3.00`, `0.00 – Nivel 1`, con su símbolo de triángulo. Las de la frontal van a la izquierda y las de la posterior a la derecha.
- **3 a 5 notas de material** en mayúsculas, 1.2-1.5 mm, con directriz de flecha fina apuntando al elemento: `REVESTIMIENTO PORCELANATO`, `CRISTAL FIJO`, `PUERTA DE CRISTAL CON PERFILES DE ALUMINIO`, `PAÑETE LISO`, `BARANDILLA`.
- **Línea de terreno**: banda maciza bajo el edificio que se prolonga más ancha que la casa a ambos lados.
- Se dibujan los carros dentro de la marquesina.
- Título `ELEVACION FRONTAL` / `ELEVACION POSTERIOR` / `ELEVACION LATERAL IZQUIERDA` / `DERECHA` — así se nombran en la lámina aunque la vista de Revit se llame Norte/Sur/Este/Oeste.

### Secciones (lámina 6, 1:75)

- **Las losas y vigas cortadas van con trama de hormigón** (punteado grueso). Es lo que hace legible el corte.
- **Cadena vertical de cotas en los dos extremos**, alternando espesor de losa y altura libre: `1.00` (pretil) · `0.15` (losa) · `2.85` (entrepiso) · `0.15` · `2.85`. Más cotas parciales dentro: `2.10` (altura de puerta), `1.00` (alféizar), `0.75` (baranda), `0.40` (viga de borde).
- **Solo el nombre del espacio**, sin área ni N.P.T.: `SALA`, `SALA DE ESTAR`, `ESCALERA`, `DORMITORIO`, `FAMILY ROOM`, `BAÑO`.
- **Sin notas de material.** El material se explica en los detalles y en las elevaciones, no en la sección. Una sección sin notas de material **no es una incidencia** en este estudio.
- **El mobiliario se dibuja seccionado** (camas, sofás, jardineras, muebles de TV) y la escalera con todos sus peldaños y su losa inferior; las barandillas con sus balaustres.
- Banderolas de nivel a la izquierda (`Nivel 3 – 6.00`).
- Línea de terreno continua por debajo.

### Detalles de cocina y baños (lámina 6, 1:25)

El detalle **no es un dibujo, son tres o cuatro**:

1. **Planta ampliada** (llamada desde la planta general) con los **muros a poché macizo gris**, y **todo acotado**: cadena exterior con espesores (`0.20 / 1.15 / 0.80 / 1.15 / 0.20` y el total `3.50`), fondo de cada mueble (`0.60`, `0.95`, `1.00`, `1.35`), y la posición de isla, fregadero y nevera respecto a los muros (`1.12`, `3.54`, `1.26`, `3.10`, `1.66`, `1.13`). Dentro va el **marcador de alzados** (círculo con el número de lámina y las letras A, B…).
2. **Dos a cuatro alzados interiores** de las paredes marcadas, a 1:25, con las **etiquetas de acabado con flecha corta**: `GABINETE DE PARED`, `GABINETE DE PISO`, `CUARZO`, `FREGADERO`, `EXTRACTOR`, `ESTUFA`, `VENTANA`, `ISLA`, `MAMPARA DE CRISTAL`. Y sus cotas verticales: altura de tope, de gabinete alto, de mampara.

En Revit los alzados interiores se nombran `Alzado 1 - a`, `Alzado 1 - d`, `Alzado 8 - b`, y la planta ampliada `D-COCINA`, `D-BAÑO PRINCIPAL`, `Nivel 2 - Llamada 1`.

### Cifras de referencia del estudio

| Concepto | Valor |
|---|---|
| Cotas en todo el archivo | ~1063 (planta 133, sección 138, detalle de cocina 36, de baño 45, alzado 21) |
| Tipo de cota dominante | texto **2.40 mm**, estilo lineal |
| Texto de nombre de espacio | **1.50 mm** Arial |
| Texto de N.P.T. | **1.40 mm** Arial |
| Título de dibujo | **5.00 mm** |
| Escala bajo el título | **2.30 mm** |
| Notas de material | **1.20-1.50 mm** |
| Altura de entrepiso | 2.85 m libre + 0.15 de losa = 3.00 |


### Vista por vista: qué lleva cada dibujo (las 27 vistas de `PROYECTO PLANTATION`)

| Vista | Escala | Qué lleva | Qué NO lleva |
|---|---|---|---|
| `Nivel 1` / `Nivel 2` (amuebladas) | 1:50 | Mobiliario completo, aparatos, símbolos eléctricos, nombre + área + N.P.T., etiquetas de puerta y ventana, marcas de sección, marcadores de alzado, escalera numerada con ARRIBA/ABAJO, norte | **Cotas** |
| `Nivel 1 Dimensionada` | 1:50 | Igual pero **sin área ni N.P.T.**, solo nombres | Áreas, N.P.T. |
| `Nivel 1 -De conjunto dimensionada` | 1:75 | Solar completo, CALLE, piscina y BBQ, **retiros acotados a las cuatro colindancias**, nombres de espacio | Áreas, N.P.T. |
| Copia a 1:100 | 1:100 | La misma reducida para la lámina 1, con área de construcción y área del solar escritas al pie | |
| `Norte` / `Sur` (frontal y posterior) | 1:50 | Banderolas de nivel, **4-5 notas de material con flecha**, línea de terreno maciza, carros en la marquesina | Cadenas de cotas |
| `Este` / `Oeste` (laterales) | 1:50 | Banderolas de nivel, **1-2 notas**, línea de terreno | Cotas, casi todo texto |
| `Sección 1` / `Sección 2` | 1:75 | Losas con trama de hormigón, muros con trama de bloque, **tres cadenas verticales** (paños, parciales y total), banderolas de nivel, nombres de espacio, mobiliario y aparatos seccionados, escalera completa, barandillas con balaustres | **Notas de material**, áreas, N.P.T. |
| `D-COCINA`, `D-BAÑO PRINCIPAL`, `Nivel 2 - Llamada 1` | 1:25 | **Poché macizo gris** en los muros, cadena exterior con espesores + total, fondo de cada mueble, posición de cada aparato respecto al muro, ancho de puerta, marcadores de alzado | Nombres de espacio |
| `Alzado 1 - a/d`, `Alzado 8 - b`, `BAÑO` | 1:25 | Cotas verticales **franja por franja**, etiquetas de acabado con flecha corta, mobiliario y aparatos dibujados de verdad, espejo con las dos rayas de cristal, losa y plafón como banda maciza | Cotas horizontales |
| `Nivel 1/2` techo reflejado | 1:100 | **Vacías**: solo los marcadores. La «planta de techo» del índice está pendiente de dibujar | Todo |
| `Planimetría general`, `{3D}`, `Vista 3D 1/2` | — | Vistas de trabajo, no van a lámina. El render exterior de la lámina 1 es una **imagen insertada**, no una vista de Revit | |
| `INDICE` (leyenda) | 1:20 | Las 21 láminas del expediente por disciplina, con círculo numerado | |

### Alturas de referencia del estudio (medidas en el archivo)

| Elemento | Cota |
|---|---|
| Entrepiso | **2.85 libre + 0.15 de losa = 3.00** |
| Losa de piso sobre terreno | 0.10 |
| Puerta | 2.10 |
| Pretil de azotea | 1.00 |
| Baranda / antepecho interior | 0.75 |
| Alféizar de ventana de sala | 1.00 |
| Tope de cocina | **0.90** |
| Separación tope → gabinete de pared | 0.60 |
| Alto del gabinete de pared | 0.70 |
| Ventana sobre el tope de cocina | 0.60 |
| Tope de lavamanos | **0.85** |
| Alto del espejo | 1.06 |
| Mampara de ducha | **1.50** |
| Ventana alta de baño | 0.85, con 0.50 hasta el plafón |
| N.P.T. de planta baja | +0.15 (baños +0.13) |
| N.P.T. de planta alta | +3.00 (**baños +3.03**) |

El N.P.T. **cambia dentro del mismo nivel**: el estudio rotula +3.00 en dormitorios y +3.03 en los baños de ese mismo piso. Rotular todo con la cota del nivel es un error de obra.

### Simbología

- **Marca de sección**: línea de trazo y punto que cruza toda la planta, con su tag circular en los dos extremos (`1`, `2`).
- **Marcador de elevación exterior**: círculo con el número de la vista y, debajo o al lado, el número de la lámina donde está dibujada (`4/2`, `1/5`).
- **Marcador de alzado interior**: círculo con el número de lámina (`6`) y las letras `A`, `B`… en las puntas de flecha, una por pared. Se colocan en cocina, baños **y vestidores**.
- **Etiqueta de puerta / ventana**: círculo de tres líneas — ancho / alto / marca (`0.90 / 2.10 / P3`, `1.20 / 1.20 / V2`). Alimentan las tablas de la lámina de plantas.
- **N.P.T.**: círculo de cuadrantes medio relleno + flecha, seguido del texto `N.P.T+0.15` a 1.40 mm.
- **Norte**: familia `Norte2`, en la planta baja y en el conjunto.
- **Tramas de corte**: losas y vigas → **hormigón** (punteado grueso); muros cortados en sección → **bloque** (rayado fino); muros en detalle 1:25 → **poché macizo gris**.

### Trampa encontrada en el archivo del propio autor

`Nivel 1` guarda **133 cotas** y `Nivel 1 Dimensionada` **85**, y **ninguna se dibuja**: no están ocultas, no están en una opción de diseño, no están en un subproyecto. Son **cotas huérfanas** — sus referencias se perdieron al arrastrar el archivo entre versiones, y Revit las conserva sin pintarlas. En la vista de conjunto sobreviven 18, que son justamente los retiros que sí se ven en la lámina 2.

Consecuencias prácticas:

1. **`NumberOfSegments == 0` con `References.Size == 2` es normal** en una cota lineal de un solo tramo; no significa que esté rota.
2. **`get_BoundingBox(vista) is None` no prueba que una cota no se dibuje**: si la vista no se ha abierto en la sesión, devuelve `None` para todo. La única prueba es **exportar la imagen y mirarla**.
3. Al auditar un archivo heredado, contar las **cotas huérfanas** (existen pero no se dibujan) y decirlo: son trabajo perdido que el cliente cree tener.

## 7. Tablas de planificación en láminas

Toda tabla que se cree o se coloque en una lámina pasa por `engine/tablas.py` dentro de la misma transacción: `tablas.ajustar_anchos(doc, DB, tabla)` o `tablas.ajustar_todas_en_lamina(doc, DB, lamina)`. Ensancha cada columna hasta que quepan el encabezado y el valor más largo en una línea (solo ensancha; respeta columnas que el autor dejó más anchas). Motivo: la tabla de puertas del archivo de referencia salía con «Cantida / d» partido. Comprobar siempre en la imagen exportada de la lámina, no en la vista de tabla.

## 8. Plantas en Línea oculta, sobre fondo blanco

Al reconstruir una planta desde una imagen (Proyecto1, 2026-09-12) la planta salió gris: la vista estaba en **Sombreado**, que pinta la losa con el color de su material y exporta con el fondo del lienzo (oscuro en el tema oscuro de Revit). Antes de entregar o exportar una planta:

```python
vista.DisplayStyle = DB.DisplayStyle.HLR          # línea oculta: losa blanca, líneas negras
ogs = DB.OverrideGraphicSettings()
ogs.SetSurfaceForegroundPatternVisible(False)     # por si el tipo de suelo trae patrón
ogs.SetSurfaceBackgroundPatternVisible(False)
vista.SetCategoryOverrides(DB.ElementId(DB.BuiltInCategory.OST_Floors), ogs)
```

Exportar siempre con `engine/exportar.py` → `exportar.vista_en_blanco(doc, DB, vista, ruta, pixeles)`: pone el lienzo en claro (`UIThemeManager.CurrentCanvasTheme = Light`) un instante, exporta en PNG y lo devuelve; sin eso, con el tema oscuro toda imagen (plantas, láminas, tablas) sale sobre fondo oscuro. Al filtrar vistas por nombre, distinguir la planta del plano de techo: `v.ViewType == DB.ViewType.FloorPlan`. Comprobar en la imagen exportada, no en pantalla.

## 9. Puertas: hacia dentro y sin barrer nada (comprobación automática)

Después de colocar puertas o mobiliario, siempre:

```python
import sys; sys.path.append(r"C:\Users\deyvi\Documents\RevitMCP\engine"); import puertas
puertas.revisar(doc, DB)            # [(id, nombre, [ids que barre], aviso)]
# dentro de una transaccion "Pascore: ...":
puertas.corregir(doc, DB)           # prueba bisagra / sentido; solo acepta sin barrer y hacia dentro
```

`corregir` prueba mano, frente y mano+frente y se queda con la primera combinación **sin barrer nada y abriendo hacia dentro** (nunca hacia pasillo, vestíbulo, hall, antesala, recibidor, entrada). Si no la hay, no toca la puerta y dice qué mueble estorba en la orientación correcta: entonces se mueve ese mueble (sofá fuera del barrido, lavamanos al otro paño) o se cambia la puerta de sitio. Visto en Proyecto1 (2026-09-12): sofá de la Sala y lavamanos del baño de visitas dentro del barrido.
