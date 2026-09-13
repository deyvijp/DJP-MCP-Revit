---
nombre: r003-electrico-parte1
siempre: no
cuando: instalación eléctrica de vivienda: acometida, medidor, cálculo de carga, circuitos ramales, tomacorrientes, alumbrado, conductores y ampacidad, caída de tensión, protecciones, puesta a tierra, planos eléctricos exigidos; citar el R-003
---
Extracto del R-003 «Reglamento para instalaciones eléctricas en edificaciones, Parte I» del MOPC (República Dominicana), leído por OCR del PDF escaneado /opt/revit/NORMAS/r-003.pdf y confirmado con la imagen en las tablas. Cada valor lleva su artículo, tabla y página. Al PDF le faltan los folios 32, 39 y 40 (lavandería, secadoras, notas de la Tabla 4.9): eso no se afirma. Lo que no aparece, no lo trata (sección final).

# Extracto del R-003 — Reglamento para Instalaciones Eléctricas en Edificaciones, Parte I, 2.ª edición (SEOPC / DGRS, febrero 1990)

Fuente: OCR de `/opt/revit/NORMAS/r-003.pdf` (79 páginas). «p. N» = página del PDF/OCR; el folio impreso del reglamento va entre paréntesis cuando ayuda. Todo lo que sigue es texto del reglamento; no se añade nada del NEC ni criterio propio. Las tablas dudosas se confirmaron mirando la página renderizada.

**Advertencia de integridad del PDF:** los folios impresos saltan de 31 (p. 36) a 33 (p. 37) y de 38 (p. 42) a 41 (p. 43). Faltan por tanto los folios 32, 39 y 40 del original: el final de 4.3.6 (carga de lavandería), 4.3.7, 4.3.8 (texto de secadoras), las notas 1-5 de la Tabla 4.9, el resto de 4.3.14 y la **Tabla 4.12** (factor de demanda para grupos de viviendas). Lo que dependa de ellas se marca como «no disponible en el PDF».

---

## 0. Objeto, alcance y planos exigidos

- **Objetivo** (Art. 1.1, p. 8): criterios técnicos para diseño y construcción de instalaciones eléctricas en edificaciones de uso público y privado, garantizar seguridad de edificaciones y personas, y facilitar instalación de equipos y utensilios «tales como estufas eléctricas, lavadoras y otros».
- **Campo de aplicación** (Art. 1.2, p. 8): edificios públicos y privados, viviendas aisladas y por departamento, edificios comerciales. Aplica «única y exclusivamente para las instalaciones eléctricas comprendidas desde la Acometida hasta la Edificación, con sus circuitos ramales y secundarios incluidos». Desde la acometida hacia el sistema suplidor (secundarios de distribución) reglamenta la CDE.
- **Aprobado** (Art. 1.3.11, p. 9) = aceptable para la SEOPC.
- **Contenido de los planos eléctricos** (Art. 1.4, p. 14, folio 7):
  - 1.4.1 Vistas en planta con la distribución de los circuitos y equipos a utilizar.
  - 1.4.2 Detalles de paneles y memorias sobre caída de voltaje y cálculos de demanda máxima.
  - 1.4.3 Diagrama unifilar.
  - 1.4.4 Diagrama vertical, cuando se trate de edificaciones de dos o más niveles.
  - 1.4.5 Plano de ubicación de centros de carga y banco de transformadores, cuando la edificación así lo requiera.
  - 1.4.6 Leyenda.
  - 1.4.7 Cualquier otra información que facilite la interpretación.
  - **PÁRRAFO: «El desbalance máximo, entre fases, permitido será de un diez por ciento (10%)»** (Art. 1.4, p. 14; confirmado en imagen).
- **Diagrama de alimentadores** (Art. 3.4, p. 26): los planos se someten a la SEOPC antes de la ejecución e incluyen diagramas con detalle de alimentadores: carga total conectada **antes** de aplicar factores de demanda, calibre de conductores y protección del alimentador principal «siempre y cuando esté separado más de ocho (8.00) metros y no tenga menos de seis (6) paneles conectados».
- Viviendas de interés social mínimas: pueden diseñarse con instalaciones eléctricas mínimas con autorización de la Oficina de Tramitación de Planos de la SEOPC (Art. 2.10.2 Excepción, p. 24).

## 1. Definiciones útiles (Art. 1.3, pp. 8-14)

- **Acometida** (1.3.3, p. 8): conductores y equipos para entregar la energía desde el sistema suplidor hasta el alambrado del edificio.
- **Alimentador** (1.3.7, p. 9): conductores entre el equipo de servicio (o generador) y el dispositivo contra sobrecorriente del circuito ramal.
- **Ampacidad** (1.3.10, p. 9): capacidad en amperios de un conductor.
- **Carga continua** (1.3.20, p. 11): corriente máxima que se espera continúe **tres horas o más**.
- **Circuito ramal** (1.3.21, p. 11): conductores entre el último dispositivo de sobrecorriente y las salidas. **Circuito ramal individual** (1.3.22): sirve a un solo equipo.
- **Conductor neutral** (1.3.25, p. 11): conectado intencionalmente a tierra; solo lleva la corriente de desbalance.
- **Factor de demanda** (1.3.31, p. 12): razón entre demanda máxima y carga total conectada.
- **Interruptor principal** (1.3.33, p. 12): interruptor automático o manual con fusible cerca de la entrada de la acometida; control principal y medio de desconexión general.
- **Salidas** (1.3.38, p. 13): punto donde se toma la corriente que alimenta el equipo.
- **Tablero de distribución** (1.3.40, p. 13); **Utensilio** (1.3.41); **Utensilio fijo** (1.3.42, p. 14); **Voltaje nominal** (1.3.43, p. 14).

## 2. Tensiones y sistema

- **Voltaje máximo a tierra** en circuitos ramales que alimentan portalámparas, alumbrado o tomacorrientes normales de 15 A o menores: **132 V a tierra** (Art. 2.2.1, p. 16). Excepciones hasta 300 V a tierra solo para establecimientos industriales, tiendas, centros de salud, oficinas, escuelas, etc. con balastos de lámparas de descarga fijas montadas a ≥ 2.44 m y sin interruptor integrado (Art. 2.2.1, p. 17).
- **Voltaje entre conductores en locales de uso residencial: no excederá de 132 V** entre conductores en circuitos ramales que alimentan lámparas de cubo con rosca, tomacorrientes o artefactos usados en viviendas (Art. 2.2.3, p. 18). Excepciones: 1) utensilios conectados permanentemente; 2) artefactos estacionarios o portátiles de más de 1,380 V (OCR: «mil trescientos ochenta (1,380) voltios» — así en el texto); 3) artefactos portátiles con motor de 1/4 HP o más.
- Sistemas nombrados en el texto: toma a tres hilos **115/230 V ó 120/208 V** para vivienda unifamiliar o apartamento (Art. 4.3.14-1, p. 42); sistema **240/120 V, 3 fases, 4 hilos** con punto medio de una fase aterrizado (Art. 7.2.1-2c, p. 68); 480Y/277 V (7.2.1-2b, p. 68).
- Sistemas CA de 50 a 600 V que alimentan alambrado de propiedades **se aterrizan** cuando el voltaje máximo a tierra de los conductores no aterrizados no exceda **150 V** (Art. 7.2.1-2a, p. 68).
- Conductor a aterrizar: monofásico 2 hilos y 3 hilos → el **neutral identificado** (Art. 7.2.3 a y b, p. 69).
- Identificación de colores (Art. 2.1.1.1–2.1.1.3, pp. 15-16): **neutral = blanco o gris continuo**; **tierra = verde** (o desnudo); vivos = cualquier color excepto verde, blanco o gris. Conductor de tierra aislado mayor que No. 6 sin aislación verde: identificarlo en cada extremo y punto accesible (quitar aislación, pintar de verde, cinta o marbete verde).
- Sistema delta 4 hilos con fase de mayor voltaje a tierra: identificar esa fase en **color naranja** (Art. 3.7, p. 27).

## 3. Acometida y medidor

- **Número de acometidas** (Art. 5.1, p. 43): un edificio se alimenta por **un solo juego** de conductores de acometida. Excepciones: equipos de incendio/emergencia; edificios de viviendas múltiples (dos o más acometidas o sub-acometidas); carga monofásica que la CDE no pueda suplir por una sola; características distintas (voltaje, fases, tarifas). Los conductores de acometida no pasan por el interior de otro edificio salvo mismo inquilino/administración.
- **Acometida aérea exterior — calibre mínimo**: **No. 8 AWG cobre ó No. 6 aluminio** (Art. 5.3.2, p. 44). Excepciones: cargas limitadas de un solo circuito ramal → No. 12 cobre duro; el neutral no menor que el mínimo de la Tabla 7.1; en viviendas de interés social de dimensiones mínimas la SEOPC puede permitir calibres menores.
- **Alturas mínimas de la acometida aérea** (≤ 600 V) (Art. 5.3.3-1, p. 45):
  - a) **3.00 m** sobre terreno terminado, aceras o plataformas alcanzables.
  - b) **3.60 m** sobre entradas a residencias o áreas comerciales con tránsito de vehículos.
  - c) **5.50 m** sobre calles públicas, carreteras y entradas de vehículos en propiedades no residenciales.
  - Separación horizontal **≥ 1.00 m** de ventanas, puertas, pórticos, escaleras de escape (5.3.3-2, p. 45); conductores sobre el nivel más alto de una ventana se consideran fuera de alcance.
  - **Punto de afianzamiento nunca a menos de 3.00 m** del terreno (Art. 5.3.4, p. 45).
- Fijación con herrajes aprobados; el poste cumple normas CDE («Normas de Sistemas Aéreos de Distribución»); paso por techo solo si inevitable (Art. 5.3.5-5.3.6, p. 46).
- **Acometida soterrada — calibre mínimo No. 6 cobre** o equivalente Al (Art. 5.4.2, p. 47). Excepciones: viviendas rurales/suburbanas de interés social con aprobación SEOPC → **No. 10 cobre**; carga limitada de un solo ramal → No. 12. Conductor de tierra ≥ Tabla 7.1. Neutro puede ser cobre desnudo en canalización o directamente enterrado según condiciones (Art. 5.4.1, p. 46).
- **Enterramiento mínimo** (Art. 5.6.6.1 y Tabla 5.1, pp. 50-51):

| Método de alambrado | Enterramiento mínimo |
|---|---|
| Cables enterrados directamente | 60 cm (24 pulg.) |
| Tuberías metálicas rígidas | 15 cm (6 pulg.) |
| Conducto no metálico rígido aprobado para enterrarse directamente, sin cubierta de concreto | 45 cm (18 pulg.) |
| Otros conductos aprobados | 45 cm (18 pulg.) |

  - Cinta de advertencia de PVC amarilla a **12 pulg.** sobre los conductores, **6 pulg.** de ancho, letras negras de 1 1/4 × 5/8 pulg.: «Peligro Línea Eléctrica Debajo» (Art. 5.6.6.1, p. 50).
  - Excepciones (p. 50): reducir 15 cm si hay losa de hormigón de 5 cm sobre el cable; áreas con tráfico vehicular → mínimo **60 cm (24 pulg.)**; **ramales residenciales ≤ 300 V protegidos a ≤ 30 A → 30 cm (12 pulg.)**; ductos en roca sólida cubiertos con ≥ 5 cm de hormigón.
  - Conductores que emergen de tierra van en conducto aprobado; en postes, tubería metálica rígida desde bajo el terreno hasta **2.50 m** sobre el nivel terminado (Art. 5.6.6.4, p. 52). Bajo edificios: dentro de conducto que se extienda fuera de los muros (5.6.6.3). Relleno sin rocas grandes ni material corrosivo (5.6.6.5). Sellos donde entre humedad (5.6.6.6). Boquilla al final del tubo soterrado (5.6.6.7, p. 53).
- **Conductores de acometida (entrada)** (Art. 5.5, pp. 47-48): aislados con goma o termoplástico; ampacidad por Tablas 4.5 y 4.6 según tipo. **Conductores vivos — ampacidad mínima**:
  - a) **60 A, 3 hilos**, para vivienda unifamiliar con **seis (6) o más circuitos ramales de dos hilos**.
  - b) **100 A, 3 hilos**, para vivienda unifamiliar con **carga inicial calculada de 10 kW o más**.
  - c) **45 A** para otras cargas.
  - Excepciones: ≤ 2 circuitos ramales de 2 hilos → No. 10 cobre; con permiso SEOPC No. 8 cobre para cargas limitadas; un solo ramal → No. 12 cobre, nunca menor que el conductor del ramal.
- Métodos permitidos para conductores de acometida ≤ 600 V (Art. 5.6.1, p. 48): alambres sobre aisladores, conducto rígido metálico, tubería metálica eléctrica (T.E.M.), cables de acometida, canalizaciones, barras, canaletas auxiliares, **conducto rígido no metálico si está soterrado o protegido de daños físicos**, cables MI.
- Se consideran «fuera del edificio» bajo ≥ 5 cm de hormigón o dentro de canalización embebida en hormigón/ladrillo ≥ 5 cm (Art. 5.6.2, pp. 48-49).
- **Sin empalmes** en conductores de entrada de acometida, salvo conexiones atornilladas en base de contador, caja de registro para 2-6 medios de desconexión, o extensión al contador exterior (Art. 5.6.4, p. 49). Solo conductores de tierra, de interruptores de tiempo y de control pueden compartir el conducto de la acometida (5.6.5, pp. 49-50).
- Cables y conductores que no sean de acometida: **no a menos de 2.40 m** del terreno terminado ni expuestos a daño (Art. 5.6.7-2, p. 53).
- **Cabezote a prueba de lluvia**; conductores de polaridad opuesta salen por orificios distintos; curvas de goteo (Art. 5.6.8, pp. 53-54). La canalización termina en la parte inferior de caja/gabinete que encierre las partes vivas (5.6.9, p. 54).
- **Partes vivas** cubiertas; si no, protegidas con ≥ 50 V por gabinete, cuarto para personal calificado, tabiques, o **elevadas ≥ 2.50 m** del piso (Art. 5.7.2, p. 55). Equipos que producen arcos: aislados de material combustible (5.7.3, p. 55).
- **Medios de desconexión de la acometida** (Art. 5.8, pp. 55-59):
  - Se proveen para todos los conductores de acometida; marcados permanentemente como tal (5.8, p. 56).
  - **No más de seis (6) interruptores automáticos** bajo una sola cubierta o agrupados (5.8.1, p. 56); bases de contadores múltiples con interruptor por subjuego (5.8.1.1); dos o más unipolares con pasador de mango común, «no más de seis operaciones de la mano» (5.8.1.2).
  - Agrupados y marcados con la carga que sirven (5.8.2, p. 56).
  - Ubicación: dentro o fuera del edificio, sitio de fácil acceso, **lo más cerca posible del punto de entrega** de la acometida; en inquilinatos cada inquilino tiene acceso a su desconexión; accesible a lectores de contadores de la CDE (5.8.2.2, p. 57).
  - **Espacio de trabajo no menor de 0.75 m** por el frente o por los lados del equipo de servicio (5.8.3, p. 57).
  - Desconecta simultáneamente todos los vivos (5.8.4); operable a mano aun con falla eléctrica (5.8.5); indica abierto/cerrado (5.8.6, p. 58); operable externamente sin exponer partes vivas (5.8.7).
  - **Capacidad mínima del medio de desconexión** (5.8.8, pp. 58-59): un solo circuito → **15 A**; ≤ 2 ramales de 2 hilos → **30 A**; **vivienda unifamiliar → 3 hilos** cuando carga inicial computada ≥ 10 kW o instalación inicial de ≥ 6 ramales de 2 hilos; **toda otra instalación → no menor de 60 A**.
  - Conexión con conectores de presión o grapas; **no soldaduras** (5.8.9, p. 59). Nada se conecta aguas arriba del medio de desconexión salvo fusibles de acometida, contadores ≤ 600 V con cubiertas aterrizadas, transformadores de instrumentos, pararrayos, derivaciones a sistemas de emergencia (5.8.10, p. 59).
  - Equipo de transferencia de emergencia abre todos los vivos de una fuente antes de conectar la otra (5.8.11, p. 60).
- **Protección contra sobrecorriente de la acometida** (Art. 5.9, pp. 60-62): dispositivo en serie con cada vivo, capacidad ≤ ampacidad del conductor; se admite el tamaño comercial inmediato superior (6.2.2); ≤ 6 interruptores o juegos de fusibles cuentan como el dispositivo; en viviendas múltiples cada inquilino accede a su protección; inquilinos sobre el 2.º piso → equipo de acometida agrupado en lugar común accesible. **Ningún dispositivo de sobrecorriente en el conductor aterrizado** salvo que abra todos los conductores (5.9.1.2, p. 61). El dispositivo forma parte del medio de desconexión o está adyacente (5.9.2, p. 61). Si la protección de acometida está sellada/no accesible, las protecciones de ramales van del lado de carga, accesibles y de menor capacidad (5.9.3, p. 62).
- **Medidor / base de contador** (Art. 5.9.4, p. 62): en viviendas, edificios comerciales o de inquilinato múltiple, en **lugar visible y accesible** para ocupantes y personal autorizado de la CDE, **resguardadas contra daños físicos**.

## 4. Cálculo de carga

### 4.1 Reglas generales (Art. 4.1, p. 28)
- La carga se distribuye uniformemente entre los circuitos ramales según sus capacidades.
- **Carga continua ≤ 80 %** de la capacidad del circuito ramal (Art. 4.1.1, p. 28; también Art. 2.8, p. 23: «La carga máxima no excederá el ochenta por ciento (80%) de la capacidad nominal del circuito ramal»). Excepción: si los conductores fueron devaluados por Tabla 4.1 no se aplica el 80 % (Art. 2.8.3 Excepción 2, p. 23).
- Motores > 1/8 HP combinados con otras cargas: carga total = **125 % del motor mayor + suma de las demás**; si la otra carga es iluminación, la carga de motores no será mayor del **30 %** de la total (Art. 2.8.1, p. 23).
- Alumbrado con balastos/transformadores: se computa por la **corriente nominal de la unidad**, no por la potencia de las lámparas (Art. 2.8.2, p. 23).

### 4.2 Carga de alumbrado general — Tabla 4.2 (Art. 4.1.2, p. 29; confirmada en imagen)
Áreas por dimensiones **externas** del edificio, sin incluir terrazas abiertas, garajes o espacios no usados. Excepción: pueden usarse cargas menores si se presentan cálculos con niveles de iluminación (Tabla 4.3) y características de luminarias.

| Tipo de local (uso) | Carga unitaria (W/m²) |
|---|---|
| Auditorios o salas de reuniones | 20 |
| Bancos | 50 |
| Barberías y salones de belleza | 30 |
| Clubes | 20 |
| Cámaras judiciales o juzgados | 20 |
| Edificios comerciales e industriales | 20 |
| Edificios de hospedaje | 15 |
| Edificios de oficinas | 50 |
| Edificios para almacenes | 3 |
| Escuelas | 30 |
| Estacionamientos bajo techo | 5 |
| Hospitales | 20 |
| Hoteles, moteles y casas de apartamentos que no proveen medios de cocinar | 20 |
| Tiendas | 30 |
| **Viviendas que no sean hoteles** | **30** |
| En cualquiera de los anteriores, excepto residencias de una sola familia y apartamentos individuales en multifamiliares: pasillos, vestíbulos y gabinetes para ropa | 5 |
| Ídem: espacios usados para almacenar | 3 |

### 4.3 Otras cargas (Art. 4.1.3, p. 31)
1. Salidas para utensilios específicos y otras cargas excepto motores: por la **capacidad en amperios** del utensilio.
2. Salidas de motores: ver 4.3.11.
3. Portalámparas de servicio extra pesado: **600 VA**.
4. **Otras salidas: 150 VA por salida.**

### 4.4 Número de circuitos ramales (Art. 4.2, p. 31)
- Mínimo determinado por la carga total computada y la capacidad de los circuitos; «En ningún caso la carga excederá la carga máxima especificada en la sección 2.9».
- **Circuitos para utensilios pequeños en viviendas** (Art. 4.2.1, pp. 31-32): **uno o más circuitos ramales (según tamaño de la vivienda)** para tomacorrientes de licuadoras, tostadoras y otros utensilios pequeños de **cocina, comedor y sala de estar**; pueden incluir tomacorrientes de utensilios pequeños fuera de la cocina, pero **no tomacorrientes de uso general**. Excepción: viviendas de interés social rurales/suburbanas pueden prescindir con permiso SEOPC. **«Para neveras y refrigeradores se proveerán circuitos independientes.»** (p. 32)
- **Circuito de lavandería** (Art. 4.2.2, p. 32): si la vivienda tiene lavandería, **al menos un circuito ramal adicional** para un tomacorriente de la lavadora; si se proyectan otros equipos, circuitos independientes para cada uno.
- Del Art. 4.3.6-1 (p. 36): estos circuitos de utensilios pequeños son **circuitos ramales de 20 A** con tomacorrientes de 15 ó 20 A, en cocina, despensa, cuarto de desayuno, comedor y salón de estar.

### 4.5 Alimentadores (Art. 4.3, pp. 32-42)
- Ampacidad suficiente para la carga; la carga computada del alimentador **nunca menor que la suma de las cargas de los ramales** tras aplicar factores de demanda (Art. 4.3.1, p. 32).
- Cargas continuas + no continuas: dispositivo y conductores ≥ **no continua + 125 % de la continua** (Art. 4.3.2, p. 35); excepción si el conjunto está probado al 100 %.
- **Factor de demanda de alumbrado — Tabla 4.7** (Art. 4.3.3, pp. 35-36; imagen confirmada). No se aplica para determinar el número de circuitos ramales. No aplica en hospitales/hoteles donde todo el alumbrado pueda usarse a la vez (quirófanos, salones de baile, comedores).

| Tipo de edificación | Porción de la carga de alumbrado (W) | Factor de demanda (%) |
|---|---|---|
| **Viviendas o residencias, sin incluir hoteles** | Primeros 2,500 | 100 |
| | 2,501 a 100,000 | 35 |
| | Sobre 100,000 | 25 |
| Hospitales* | Primeros 50,000 | 40 |
| | Sobre 50,000 | 20 |
| Hoteles y moteles, incl. casas de apartamentos sin facilidades para cocinar* | Primeros 20,000 | 40 (OCR dudoso: la imagen es borrosa, podría ser 50) |
| | 20,001 a 100,000 | 40 |
| | Sobre 100,000 | 30 |
| Almacenes | Primeros 12,500 | 100 |
| | Sobre 12,500 | 50 |
| Todos los demás tipos | Vataje total | 100 |

- Vitrinas: ≥ 600 W por metro lineal (Art. 4.3.4, p. 35). Tomacorrientes en lugares no domicilios: 150 VA/tomacorriente y factor de Tabla 4.7 (Art. 4.3.5, p. 35).
- **Utensilios pequeños en domicilios** (Art. 4.3.6-1, p. 36; imagen confirmada): la carga del alimentador se estima en **1,500 W por cada uno de los circuitos a dos hilos** instalados según 4.2.1. Si la carga se subdivide entre dos o más alimentadores, cada uno incluye no menos de mil qui[nientos…] — **el texto continúa en el folio 32, ausente del PDF** (junto con 4.3.7 —presumiblemente carga de lavandería— y 4.3.8 —secadoras—).
- **Secadoras eléctricas residenciales — Tabla 4.8** (p. 37, folio 33; imagen confirmada):

| N.º de secadoras | Factor de demanda (%) |
|---|---|
| 1 | 100 |
| 2 | 100 |
| 3 | 100 |
| 4 | 100 |
| 5 | 80 |
| 6 | 70 |
| 7 | 65 |
| 8 | 60 |
| 9 | 55 |
| 10 | 50 |
| 11-13 | 45 |
| 14-19 | 40 |
| 20-24 | 35 |
| 25-29 | 32.5 |
| 30-34 | 30.0 |
| 35-39 | 27.5 |
| 40 ó más | 25.0 |

- **Estufas eléctricas y utensilios de cocinar en domicilios** (Art. 4.3.9, p. 37): estufas, hornos de pared, unidades de cocinar sobre mostrador con capacidad nominal individual **mayor de 1.75 kW** pueden computarse con la **Tabla 4.9**. Con dos o más estufas monofásicas en alimentador 3F-4H, la carga se computa a base de **2 veces el número máximo conectado entre cualesquiera dos fases**.

**Tabla 4.9** (p. 38, folio 34; imagen confirmada). «La columna A se utilizará en todos los casos, excepto como permite la nota 3, más abajo» — **las notas no aparecen en el PDF (folio siguiente ausente)**.

| N.º de artefactos | Col. A: demanda máxima (kW) — artefactos no mayores de 12 kW | Col. B: factor (%) — no menores de 3.5 kW | Col. C: factor (%) — entre 3.5 y 8.75 kW |
|---|---|---|---|
| 1 | 8 | 80 | 80 |
| 2 | 11 | 75 | 65 |
| 3 | 14 | 70 | 55 |
| 4 | 17 | 66 | 50 |
| 5 | 20 | 62 | 45 |
| 6 | 21 | 59 | 43 |
| 7 | 22 | 56 | 40 |
| 8 | 23 | 53 | 36 |
| 9 | 24 | 51 | 35 |
| 10 | 25 | 49 | 34 |
| 11 | 26 | 47 | 32 |
| 12 | 27 | 45 | 32 |
| 13 | 28 | 43 | 32 |
| 14 | 29 | 41 | 32 |
| 15 | 30 | 40 | 32 |
| 16 | 31 | 39 | 28 |
| 17 | 32 | 38 | 28 |
| 18 | 33 | 37 | 28 |
| 19 | 34 | 36 | 28 |
| 20 | 35 | 35 | 28 |
| 21 | 36 | 34 | 26 |
| 22 | 37 | 33 | 26 |
| 23 | 38 | 32 | 26 |
| 24 | 39 | 31 | 26 |
| 25 | 40 | 30 | 26 |
| 26 a 30 | 15 (más 1 kW por cocina) | 30 | 24 |
| 31 a 40 | 15 (más 1 kW por cocina) | 30 | 22 |
| 41 a 50 | 25 kW (más 0.75 kW por cocina) | 30 | 20 |
| 51 a 60 | 25 kW (más 0.75 kW por cocina) | 30 | 18 |
| 61 ó más | 25 kW (más 0.75 kW por cocina) | 30 | 16 |

- Equipo de cocina comercial — Tabla 4.10 (Art. 4.3.10, p. 39): 3 unidades 100 %; 4 → 90 %; 5 → 80 %; 6 o más → 70 % (lavadoras de platos, calentadores de agua, etc.; no residencial).
- **Motores** (Art. 4.3.11, pp. 39-41): conductores para varios motores = **suma de corrientes a plena carga + 25 % del motor mayor** (4.3.11.1). Servicio no continuo: Tabla 4.11 (p. 42): intermitente (ascensores, bombas, máquinas herramientas): 5 min 85 %, 15-30 min 85 %, 30-60 min 90 %, continuo 140 % de la corriente de placa. Cargas combinadas motor + alumbrado: alumbrado según Cap. 4 + motor según 4.3.11.1 (4.3.11.2, p. 40).
- **Cargas no coincidentes** (Art. 4.3.12, p. 41): si dos cargas disímiles no se usan simultáneamente, se omite la menor.
- **Neutral del alimentador** (Art. 4.3.13, p. 42): carga máxima desbalanceada entre neutral y cualquier vivo; factor adicional de **70 % para el desbalance en exceso de 200 A** en CD 3 hilos, CA monofásico o 3F-4H; sin reducción para la porción de alumbrado de descarga.
- **Cálculo opcional para vivienda individual o apartamento** (Art. 4.3.14-1, p. 42): toma a 3 hilos 115/230 V ó 120/208 V, servida por un solo alimentador/acometida de **100 A o más**: podrán usarse los porcentajes de la **Tabla 4.12** — **la tabla y el resto del artículo están en los folios 39-40, ausentes del PDF**.

## 5. Circuitos ramales

- **Clasificación** por la capacidad del dispositivo de sobrecorriente (Art. 2.1, p. 15). Multiconductores solo cargas línea-neutro, salvo un solo utensilio o apertura simultánea de todos los vivos (2.1.1).
- **Conductores**: ampacidad ≥ capacidad del circuito y ≥ carga máxima; **aislación ≥ 600 V** (Art. 2.5, pp. 19-20).
- **Cocinas eléctricas y utensilios de cocinar en domicilios** (Art. 2.5.1, p. 20): ampacidad ≥ capacidad del ramal y ≥ carga; **calibre mínimo: el que soporte 1.25 veces la carga a suplir**; derivaciones desde un ramal de 30 A a estufas/hornos/unidades sobre mostrador: ≥ 20 A; **estufa y horno separados en una misma residencia → circuitos separados**.
- **Otras cargas** (Art. 2.5.2, pp. 20-21): ramales que alimentan anuncios, ascensores, motores, paneles de distribución, etc.: **no menores del No. 12**, sin derivaciones (excepto derivaciones ≥ 15 A en circuitos de 40 A y ≥ 20 A en circuitos de 40 ó 50 A, para portalámparas o salidas individuales con derivaciones ≤ 46 cm).
- **Conductor de tierra del ramal** (Art. 2.3.2, p. 19): cobre o aluminio, **no menor del No. 14**, aislado/cubierto/desnudo.
- **Protección** (Art. 2.6, p. 21): dispositivo con capacidad ≤ ampacidad del conductor según Tablas 4.5/4.6; si no coincide con valor comercial, se usa el **inmediato superior**. Derivaciones, alambres de portalámparas y cordones se consideran protegidos por el dispositivo del circuito.
- **Dispositivos de salida** ≥ carga (Art. 2.7, p. 21); portalámparas en ramal > 20 A → trabajo pesado (2.7.1).
- **Tomacorrientes en ramales** (Art. 2.7.2, p. 22): tomacorriente sencillo en ramal individual con capacidad ≥ la del ramal; en ramal de 2 o más tomacorrientes, no suplir carga mayor que la Tabla 2.1 y capacidad según Tabla 2.2.

**Tabla 2.1 — Cargas máximas en tomacorrientes de utensilios portátiles y fijos** (p. 22; imagen confirmada)

| Capacidad nominal del circuito (A) | Capacidad nominal del tomacorriente (A) | Carga máxima (A) |
|---|---|---|
| 15 | 15 | 12 |
| 20 | 20 | 16 |
| 30 | 30 | 24 |

**Tabla 2.2 — Capacidad mínima requerida de tomacorrientes** (p. 22)

| Capacidad nominal del circuito (A) | Capacidad mínima requerida del tomacorriente |
|---|---|
| 15 | Hasta 15 |
| 20 | Hasta 20 |
| 30 | 30 |
| 40 | 40 |
| 50 | 50 |

- **Cargas máximas** (Art. 2.8, p. 23): ≤ 80 % de la capacidad nominal. **Cargas permisibles** (Art. 2.9, pp. 23-24): nunca exceder la capacidad nominal; un ramal individual puede suplir cualquier carga para la que tenga capacidad; un ramal con dos o más salidas suple solo cargas según Tabla 4.4 (el texto dice «tabla 4.3», que en el documento es la de niveles de iluminación; la tabla de requisitos por tamaño de circuito es la 4.4).

**Tabla 4.4 — Sumario de requisitos para circuitos ramales** (p. 32, folio 27; imagen confirmada)

| | 15 A | 20 A | 30 A | 40 A | 50 A |
|---|---|---|---|---|---|
| Conductores (tamaño mínimo) a) alambre del circuito* | Cal. 14 | Cal. 12 | Cal. 10 | Cal. 8 | Cal. 6 |
| b) derivaciones | Cal. 14 | Cal. 14 | Cal. 14 | Cal. 12 | Cal. 12 |
| Protección contra sobrecorriente | 15 A | 20 A | 30 A | 40 A | 50 A |
| Dispositivo de salida a) portalámparas permitidos | Cualquier tipo | Cualquier tipo | Trabajo pesado | Trabajo pesado | Trabajo pesado |
| b) capacidad de los tomacorrientes | 15 A máx. | 15 ó 20 A | 30 A | 40 y 50 A | 50 A |
| Cargas máximas | 15 A | 20 A | 30 A | 40 A | 50 A |

\* «Estas ampacidades son para conductores de cobre, cuando no se requiera devaluación de las mismas.»

- **Empalmes** (Art. 2.12, p. 24): **prohibidos dentro de tuberías o canalizaciones**; solo en cajas de empalme (registros), cajas de salida o conduletas.
- Alimentadores que suplen ramales con tomacorrientes de 15 ó 20 A pueden protegerse con **interruptor de circuito contra fallas a tierra** en lugar de las provisiones de 2.6, aunque «se recomienda la protección individual para cada circuito ramal» (Art. 3.8, p. 27).

## 6. Tomacorrientes

- **Tipos** (Art. 2.3.1, p. 18): tomacorrientes para **neveras, refrigeradores, aires acondicionados, estufas eléctricas, lavadoras, secadoras y cualquier otro equipo fijo → tipo «para aterrizar»**; todo tomacorriente con contacto de tierra debe tener ese contacto aterrizado. Tomacorrientes de distinto voltaje/frecuencia en el mismo lugar → no intercambiables (2.3.3, p. 19).
- **Protección contra fallas a tierra — uso residencial** (Art. 2.4.1, p. 19): «todas las salidas de tomacorrientes de 120 V, 15 ó 20 A, monofásicos, instalados **en el exterior y en cuartos de baño**, serán del tipo "para aterrizar" para la protección de las personas». (El texto exige tomacorriente con tierra; no menciona GFCI/interruptor diferencial para vivienda.)
- Sitios de construcción: tomacorrientes 120 V 15/20 A temporales puestos a tierra por método aprobado (2.4.2, p. 19).
- **Salidas requeridas en viviendas** (Art. 2.10.1, p. 24): «En cada cocina, comedor, dormitorio, sala de estar o cualquier otro cuarto o ambiente con funciones similares, serán provistas de **por lo menos dos salidas de tomacorrientes para uso general**».
- **Otros tipos de locales (opcional para viviendas)** (Art. 2.10.2, p. 24): ningún punto de pared a nivel de piso a **más de 2.50 m** de una salida de tomacorriente; salidas de piso no cuentan salvo cerca de la pared. **Tomacorrientes para uso especial (p. ej. equipo de lavar) a menos de 2.00 m de la posible ubicación del utensilio.**
- Cocina/utensilios pequeños: ver 4.2.1 y 4.3.6 (circuitos de 20 A, tomacorrientes 15 ó 20 A). Nevera: circuito independiente (4.2.1, p. 32). Lavadora: circuito propio (4.2.2, p. 32).

## 7. Iluminación

- **Salidas de alumbrado requeridas** (Art. 2.11, p. 24): **al menos una salida de alumbrado controlada por interruptor en cada salón habitable, en pasillos, escaleras y garajes**.
- Carga de alumbrado: Tabla 4.2 (viviendas 30 W/m²). Niveles recomendados solo para justificar cargas menores (Art. 4.1.2 Excepción, p. 29).

**Tabla 4.3 — Niveles de iluminación recomendados (lux)** (p. 30, folio 25; imagen confirmada)

| Local | Lux |
|---|---|
| Auditorios | 150 |
| Bancos (áreas de trabajo) | 700 |
| Correos (clasificación y ficheros) | 1000 |
| Escuelas (salas de dibujo y bancos de trabajo) | 1000 |
| Galerías de arte | 300 |
| **Hospitales:** cuartos de anestesia y preparación | 300 |
| Sala de autopsias | 1000 |
| Mesa de autopsias | 25000 |
| Esterilización (general) | 300 |
| Esterilización (afilado de agujas) | 1500 |
| Dpto. odontológico | 700 |
| Sala de emergencia | 1000 |
| Sala de reconocimiento | 500 |
| Sala de fracturas | 500 |
| Mesa de operaciones de fracturas | 2000 |
| Laboratorios (mesa de trabajo) | 500 |
| Laboratorios (trabajos delicados) | 1000 |
| Bibliotecas | 700 |
| Archivos de protocolo médico | 1000 |
| Sala de partos | 1000 |
| Mesa de partos | 25000 |
| Farmacia (mesa de trabajo) | 1000 |
| Habitaciones y salas | 100 |
| **Cirugía:** sala de instrumentos y esterilización | 300 |
| Salas de limpieza de instrumentos | 1000 |
| Salas de operaciones | 1000 |
| Mesa de operaciones | 25000 |
| **Hoteles:** dormitorios | 100 |
| Vestíbulos | 300 |
| Lencería y ropa blanca | 300 |
| Costura | 1000 |
| Zonas de lectura y trabajo | 300 |
| **Oficinas:** archivos no diarios y salones de conferencia | 300 |
| Lectura de manuscritos, archivos diarios | 700 |
| Trabajo burocrático normal, lectura de buenas reproducciones, transcripción, archivos de uso continuo, clasificación de correspondencia | 1000 |
| Contabilidad, máquinas de escribir | 1500 |
| Cartografía, estudios, dibujos detallados | 2000 |
| **Residencias:** vestíbulos, escaleras y descansos | **100** |
| **Cuartos de estar, comedores, dormitorios, bibliotecas y salas de juego** | **100** |
| **Cocina, lavandería, baños** | **300** |
| **Tiendas:** escaparates alumbrados — día | 2000 |
| Escaparates — noche | 1000 |
| Detalles alumbrados — día | 10,000 |
| Detalles alumbrados — noche | 5000 |
| Zonas de circulación | 300 |

## 8. Conductores

### 8.1 Calibres mínimos
- Ramales: según Tabla 4.4 (15 A → No. 14; 20 A → No. 12; 30 A → No. 10; 40 A → No. 8; 50 A → No. 6) (p. 32).
- Ramales de «otras cargas» (motores, paneles, etc.): ≥ No. 12 (Art. 2.5.2, p. 20).
- Conductor de tierra de ramal: ≥ No. 14 (Art. 2.3.2, p. 19).
- **Alimentadores**: ≥ **No. 10** cuando suplen: a) dos o más ramales de 2+ conductores con alimentador de 2 conductores; b) más de dos ramales de 2 conductores con alimentador de 3 conductores; c) dos o más ramales de 3 conductores con alimentador de 3 conductores (Art. 3.1.1, p. 25). La ampacidad del alimentador **no será menor que la de los conductores de acometida** cuando lleve toda la carga de acometidas No. 6 o menores (Art. 3.1.2, p. 25). Si pueden aumentar las cargas, aumentar ampacidad (3.1.3).
- Acometida aérea ≥ No. 8 Cu / No. 6 Al; soterrada ≥ No. 6 Cu (Arts. 5.3.2, 5.4.2, pp. 44, 47).

### 8.2 Caída de tensión (Art. 3.1.4, pp. 25-26)
1. Alimentadores: **≤ 3 %** del voltaje nominal.
2. Circuito ramal: **≤ 3 %**.
3. **Alimentador + ramal hasta la salida más remota: ≤ 5 %**.
No se da fórmula de cálculo. Cuando los conductores se aumentan por caída de tensión, los conductores de tierra de equipos «serán ajustados proporcionalmente» (Art. 7.3.4, p. 74).

### 8.3 Reducción por agrupamiento — Tabla 4.1 (Art. 4.1.1, p. 28; imagen confirmada)
Aplica cuando hay más de tres conductores en una canalización o cable; entonces no se aplica el 80 % del Art. 2.8 (Art. 2.8.3 Exc. 2, p. 23).

| Número de conductores | % de los valores de las Tablas 4.5 y 4.6 |
|---|---|
| De 4 a 6 | 80 |
| De 7 a 24 | 70 |
| De 25 a 42 | 60 |
| 43 o más | 50 |

### 8.4 Tabla 4.6 — Ampacidades de conductores de cobre aislados, no más de tres conductores por conducto o cable, o enterrados; 30 °C ambiente (p. 34, folio 29; imagen ampliada)

Encabezados por temperatura del conductor y tipos: 60 °C (RUW (14-2), T, TW, UF) · 75 °C (RH, RHW, RUH (14-2), THW, THWN, XHHW, USE) · 85 °C (V, MI) · 90 °C (TA, TBS, SA, AVB, SIS, FEP, FEPB, RHH, THHN, XHHW) · 110 °C (AVA, AVL) · 125 °C (AI (14-8), AIA) · 200 °C (A (14-8), AA, FEP, FEPB) · 250 °C (TFE, níquel o cobre cubierto con níquel).

| AWG/MCM | 60 °C | 75 °C | 85 °C | 90 °C | 110 °C | 125 °C | 200 °C | 250 °C |
|---|---|---|---|---|---|---|---|---|
| 18 | — | — | — | 21 | — | — | — | — |
| 16 | — | — | 22 | 22 | — | — | — | — |
| 14 | 15 | 15 | 25 | 25 | 30 | 30 | 30 | 40 |
| 12 | 20 | 20 | 30 | 30 | 35 | 40 | 40 | 55 |
| 10 | 30 | 30 | 40 | 40 | 45 | 50 | 55 | 75 |
| 8 | 40 | 45 | 50 | 50 | 60 | 65 | 70 | 95 |
| 6 | 55 | 65 | 70 | 70 | 80 | 85 | 95 | 120 |
| 4 | 70 | 85 | 90 | 90 | 105 | 115 | 120 | 145 |
| 3 | 80 | 100 | 105 | 105 | 120 | 130 | 145 | 170 |
| 2 | 95 | 115 | 120 | 120 | 135 | 145 | 165 | 195 |
| 1 | 110 | 130 | 140 | 140 | 160 | 170 | 190 | 220 |
| 1/0 | 125 | 150 | 155 | 155 | 190 | 200 | 225 | 250 |
| 2/0 | 145 | 175 | 185 | 185 | 215 | 230 | 250 | 280 |
| 3/0 | 165 | 200 | 210 | 210 | 245 | 265 | 285 | 315 |
| 4/0 | 195 | 230 | 235 | 235 | 275 | 310 | 340 | 370 |
| 250 | 215 | 255 | 270 | 270 | 315 | 335 | — | — |
| 300 | 240 | 285 | 300 | 300 | 345 | 380 | — | — |
| 350 | 260 | 310 | 325 | 325 | 390 | 420 | — | — |
| 400 | 280 | 335 | 360 | 360 | 420 | 450 | — | — |
| 500 | 320 | 380 | 405 | 405 | 470 | 500 | — | — |
| 600 | 355 | 420 | 455 | 455 | 525 | 545 | — | — |
| 700 | 385 | 460 | 490 | 490 | 560 | 600 | — | — |
| 750 | 400 | 475 | 500 | 500 | 580 | 620 | — | — |
| 800 | 410 | 490 | 515 | 515 | 600 | 640 (OCR dudoso) | — | — |
| 900 | 435 | 520 | 555 | 555 | — | — | — | — |
| 1000 | 455 | 545 | 585 | 585 | 680 | 730 | — | — |
| 1250 | 495 | 590 | 645 | 645 | — | — | — | — |
| 1500 | 520 | 625 | 700 | 700 | 785 | — | — | — |
| 1750 | 545 | 650 | 735 | 735 | — | — | — | — |
| 2000 | 560 | 665 | 775 | 775 | 840 | — | — | — |

(Los valores 250 MCM en adelante se leyeron de la página completa a menor resolución; los de 14 a 4/0, que son los de vivienda, se confirmaron en imagen ampliada.)

### 8.5 Tabla 4.5 — Ampacidades de conductores de cobre aislados, conductor sencillo al aire, 30 °C (p. 33, folio 28; imagen ampliada)

| AWG/MCM | 60 °C (RUW, T, TW) | 75 °C (RH, RHW, RUH, THW, THWN, XHHW) | 85 °C (V, MI) | 90 °C (TA, TBS, SA, AVB, SIS, FEP, FEPB, RHH, THHN, XHHW) | 110 °C (AVA, AVL) | 125 °C (AI, AIA) | 200 °C (A, AA, FEP, FEPB) | 250 °C (TFE) | Desnudos y aislados |
|---|---|---|---|---|---|---|---|---|---|
| 18 | — | — | — | 25 | — | — | — | — | — |
| 16 | — | — | 27 | 27 | — | — | — | — | — |
| 14 | 20 | 20 | 30 | 30 | 40 | 40 | 45 | 60 | 30 |
| 12 | 25 | 25 | 40 | 40 | 50 | 50 | 55 | 80 | 40 |
| 10 | 40 | 40 | 55 | 55 | 65 | 70 | 75 | 110 | 55 |
| 8 | 55 | 65 | 70 | 70 | 85 | 90 | 100 | 145 | 70 |
| 6 | 80 | 95 | 100 | 100 | 120 | 125 | 135 | 210 | 100 |
| 4 | 105 | 125 | 135 | 135 | 160 | 170 | 180 | 285 | 130 |
| 3 | 120 | 145 | 155 | 155 | 180 | 195 | 210 | 335 | 150 |
| 2 | 140 | 170 | 180 | 180 | 210 | 225 | 240 | 390 | 175 |
| 1 | 165 | 195 | 210 | 210 | 245 | 265 | 280 | 450 | 205 |
| 1/0 | 195 | 230 | 245 | 245 | 285 | 305 | 325 | 545 | 235 |
| 2/0 | 225 | 265 | 285 | 285 | 330 | 355 | 370 | 605 | 275 |
| 3/0 | 260 | 310 | 330 | 330 | 385 | 410 | 430 | 725 | 320 |
| 4/0 | 300 | 360 | 385 | 385 | 445 | 475 | 510 | 850 | 370 |
| 250 | 340 | 405 | 425 | 425 | 495 | 530 | — | — | 410 |
| 300 | 375 | 445 | 480 | 480 | 555 | 590 | — | — | 460 |
| 350 | 420 | 505 | 530 | 530 | 610 | 655 | — | — | 510 |
| 400 | 455 | 545 | 575 | 575 | 665 | 710 | — | — | 555 |
| 500 | 515 | 620 | 660 | 660 | 765 | 815 | — | — | 630 |
| 600 | 575 | 690 | 740 | 740 | 855 | 910 | — | — | 710 |
| 700 | 630 | 755 | 815 | 815 | 940 | 1005 | — | — | 780 |
| 750 | 655 | 785 | 845 | 845 | 980 | 1045 | — | — | 810 |
| 800 | 680 | 815 | 880 | 880 | 1020 | 1085 | — | — | 845 |
| 900 | 730 | 870 | 940 | 940 | — | — | — | — | 905 |
| 1000 | 780 | 935 | 1000 | 1000 | 1165 | 1240 | — | — | 965 |
| 1250 | 890 | 1065 | 1130 | 1130 | — | — | — | — | — |
| 1500 | 980 | 1175 | 1260 | 1260 | 1450 | — | — | — | 1215 |
| 1750 | 1070 | 1280 | 1370 | 1370 | — | — | — | — | — |
| 2000 | 1155 | 1385 | 1470 | 1470 | 1715 | — | — | — | 1405 |

### 8.6 Otros requisitos de conductores
- Conductores «no aterrizados» de colores distintos a verde, blanco o gris (2.1.1.3, p. 16).
- Alimentadores con neutral común: para dos o tres circuitos de 3 hilos o dos circuitos de 4 ó 5 hilos; en canalización metálica todos van en la misma (Art. 3.3, p. 26).
- Cambio de calibre del conductor aterrizado acompaña al cambio del vivo (Art. 6.3.4, p. 65).
- Cordones flexibles (Art. 6.2.1, p. 63): alambres No. 16 ó 18 se consideran protegidos por dispositivo de 20 A; cordones No. 14 o mayores: circuito de 20 A → cordón No. 12 o mayor; 30 A → cordón de 10 A o más; 40 A → cordón de 20 A o más; 50 A → cordón de 20 A o más.

## 9. Protecciones contra sobrecorriente (Cap. 6, pp. 63-66; ≤ 600 V)

- **Valores normalizados de fusibles / interruptores** (Art. 6.2.2, p. 63; imagen confirmada): 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 110, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500, 600, 700, 800, 1000, 1600, 2000, 2500, 4000, 5000 y 6000 A.
- Fusibles o interruptores **no en paralelo** salvo ensamblajes probados (6.2.3, pp. 63-64).
- Protección suplementaria (en luminarias, equipos) **no sustituye** la del Cap. 2 (6.2.4, p. 64).
- Fusible o interruptor en serie con **todo conductor no aterrizado**; los interruptores automáticos **abren todos los vivos del circuito** (6.3.1, p. 64).
- Ubicación: en el punto donde el conductor recibe energía (6.3.2, p. 64). Excepciones: conductor menor protegido por el dispositivo del mayor (Tablas 4.5/4.6); **derivaciones del alimentador ≤ 3 m (10 pies)** con ampacidad ≥ 1/3 del alimentador, que terminen en un solo interruptor/juego de fusibles y estén protegidas contra daño (6.3.2 Exc. 2-3, pp. 64-65).
- **Ningún dispositivo en serie con el conductor aterrizado** salvo que abra todos los conductores a la vez (6.3.3, p. 65).
- Cada inquilino tiene acceso a los dispositivos que protegen su local (6.3.5, p. 65); no expuestos a daño físico ni cerca de material inflamable (p. 66).
- **Cubiertas**: dispositivos en gabinetes o cajas de desconexión; el mango puede ser accesible sin abrir puerta (6.4, p. 66). En lugares húmedos o mojados: cubierta aprobada con **≥ 7 mm de espacio de aire** entre cubierta y pared (6.4.1, p. 66). **Montaje en posición vertical** salvo que la SEOPC lo juzgue impracticable (6.4.2, p. 66).
- Coordinación explícita: la protección de ramal es de **menor capacidad** que la de acometida cuando ésta no es accesible (5.9.3, p. 62); se admite el valor comercial inmediato superior a la ampacidad (2.6 Exc. 2; 5.9.1.1 Exc. 1). No hay más reglas de coordinación.

## 10. Puesta a tierra (Cap. 7, pp. 67-75)

- Alcance (7.1, p. 67): sistemas y circuitos a aterrizar, conductor a aterrizar, ubicación de conexiones, tipo y calibre de conductores y electrodos, métodos, pararrayos.
- Sistemas CA < 50 V: se aterrizan si el transformador se alimenta a > 150 V a tierra, si el primario no está aterrizado, o si van aéreos fuera del edificio (7.2.1-1, p. 67). Sistemas 50-600 V: ver §2 de este extracto (7.2.1-2, p. 68).
- **Dos o más edificios con un solo equipo de acometida**: cada edificio tiene su **electrodo de aterrizaje** conectado al conductor de tierra principal del lado de suministro del medio de desconexión (7.2.2, pp. 68-69). Excepción: un solo ramal sin equipo que requiera tierra, o sin ganado, llevando conductor de tierra de equipo con los conductores del circuito.
- **Sistemas derivados separadamente** (7.2.4, p. 70): puente de unión ≥ Tabla 7.1; conductor de aterrizaje ≥ Tabla 7.1 conectado al electrodo, del lado de línea antes de cualquier desconexión; **electrodo tan cerca como sea posible**. **Electrodos de aterrizaje** (orden): 1) miembro más cercano de la estructura metálica aterrizada; 2) tubería metálica de agua más próxima efectivamente aterrizada; 3) «Cuando la tubería de agua no es totalmente metálica, se debe proveer en todo caso un electrodo de tierra con **8 milésimas de depósito de cobre**» (OCR; así en el texto); 4) otros electrodos aprobados (p. 71). No se dan dimensiones de varilla ni resistencia máxima.
- **Equipo fijo a aterrizar** (7.3.1, p. 71): metal expuesto no portador de corriente cuando está a **≤ 2.50 m vertical (8 pies) o ≤ 1.50 m horizontal (5 pies)** de tierra u objeto metálico aterrizado y sujeto a contacto; en lugar húmedo/mojado; en contacto con metal; opera a > 150 V a tierra. Específicos (7.3.2, pp. 71-73): armazones de tableros, generadores, **motores fijos** (en canalización metálica, lugar mojado, lugares peligrosos, > 150 V a tierra; «se recomienda la puesta a tierra del armazón de los motores»), cajas de controles de motores, elevadores y grúas, letreros eléctricos, proyección cinematográfica.
- **Conductor de tierra del sistema al electrodo — Tabla 7.1** (Art. 7.3.3, p. 73, folio 71; imagen ampliada; el escaneo es tenue, valores leídos con cuidado):

| Calibre del conductor de acometida más grande — cobre | — aluminio | Conductor a tierra al electrodo — cobre | — aluminio |
|---|---|---|---|
| 2 o menor | 0 o menor (OCR dudoso: «0 o menor») | 8 | 6 |
| 1 ó 0 (1/0) | 2/0 ó 3/0 | 6 | 4 |
| 2/0 ó 3/0 | 4/0 ó 250 MCM | 4 | 2 |
| Sobre 3/0 hasta 350 MCM | Sobre 250 MCM hasta 500 MCM | 2 | 0 |
| Sobre 350 MCM hasta 600 MCM | Sobre 500 MCM hasta 900 MCM | 0 | 3/0 |
| Sobre 600 MCM hasta 1100 MCM | Sobre 900 MCM hasta 1750 MCM | 2/0 | 4/0 |
| Sobre 1100 MCM | Sobre 1750 MCM | 3/0 | 250 MCM |

  Notas: a) ampacidades en Tablas 4.5 y 4.6; b) sin conductores de acometida, se usa el calibre equivalente del conductor más grande requerido para la carga.

- **Conductor de tierra de equipos — Tabla 7.2** (Art. 7.3.4, p. 74, folio 72; imagen confirmada). Si los conductores se aumentan por caída de tensión, el de tierra se ajusta proporcionalmente.

| Capacidad del dispositivo de sobrecorriente aguas arriba, no excediendo (A) | Calibre alambre de cobre para aterrizaje (No.) |
|---|---|
| 15 | 14 |
| 20 | 12 |
| 30 | 10 |
| 40 | 10 |
| 60 | 10 |
| 100 | 8 |
| 200 | 6 |
| 400 | 3 |
| 600 | 1 |
| 800 | 0 |
| 1000 | 2/0 |
| 1200 | 3/0 |
| 1600 | 4/0 |
| 2000 | 250 MCM |
| 2500 | 350 MCM |
| 3000 | 400 MCM |
| 4000 | 500 MCM |
| 5000 | 700 MCM |
| 6000 | 800 MCM |

- **Pararrayos** (7.3.5, p. 75): conductor de cobre ≥ No. 14, lo más corto y recto posible, evitar curvas cerradas; **electrodo exclusivo** para el pararrayos, no conectado a ningún otro electrodo del sistema.
- Blindajes/tuberías metálicas de acometida soterrada: aterrizados en las terminaciones; el paso a tierra «permanente y continuo», con capacidad para la corriente de falla e impedancia baja para operar las protecciones (5.6.6.2, pp. 51-52).
- Contactos de tierra de tomacorrientes se conectan al conductor de tierra del circuito (2.3.2, p. 18); junto al alimentador se proveen los medios de aterrizar a los que se conectan las tierras de los ramales (3.5, p. 26).

## 11. Canalizaciones (lo poco que dice)

- Sin empalmes dentro de tuberías; solo en cajas/registros/conduletas (2.12, p. 24).
- Métodos aceptados para acometida (5.6.1, p. 48): conducto rígido metálico, T.E.M., **conducto rígido no metálico solo si soterrado o protegido**, cables de acometida, etc.
- Enterramiento mínimo: Tabla 5.1 (§3 de este extracto).
- Devaluación por más de 3 conductores en la canalización: Tabla 4.1.
- Cubiertas de protecciones: gabinetes, 7 mm de aire en lugares húmedos, montaje vertical (6.4, p. 66).
- No hay tabla de ocupación ni diámetros de tubería.

## 12. Paneles / tableros

- Definición de tablero (1.3.40, p. 13). Planos con «detalles de paneles» (1.4.2, p. 14). Protección de alimentador principal en el diagrama si está a más de 8 m y con ≥ 6 paneles (3.4, p. 26).
- Espacio de trabajo ≥ 0.75 m frente/lados del **equipo de acometida** (5.8.3, p. 57). Partes vivas no encerradas elevadas a ≥ 2.50 m (5.7.2, p. 55).
- Cubiertas de dispositivos de sobrecorriente en posición vertical (6.4.2, p. 66); mango accesible sin abrir puerta (6.4).
- Ubicación de la desconexión principal: lo más cerca posible de la entrada de acometida, fácil acceso (5.8.2.2, p. 57).

## 13. Resumen operativo para una vivienda (solo con lo que dice el R-003)

1. Sistema: 132 V máx. a tierra y entre conductores en ramales de alumbrado/tomas (2.2.1, 2.2.3); toma 3 hilos 115/230 ó 120/208 (4.3.14). Desbalance entre fases ≤ 10 % (1.4).
2. Alumbrado general: 30 W/m² sobre área externa sin terrazas abiertas ni garaje (Tabla 4.2); factor de demanda 100 % primeros 2,500 W, 35 % de 2,501 a 100,000 W (Tabla 4.7).
3. Utensilios pequeños: ≥ 1 circuito de 20 A (cocina, comedor, sala) a 1,500 W cada uno (4.2.1, 4.3.6); nevera en circuito independiente (4.2.1); lavadora en circuito propio (4.2.2); estufa y horno separados en circuitos separados, conductor ≥ 1.25 × carga (2.5.1); secadoras Tabla 4.8; cocinas Tabla 4.9.
4. Salidas: ≥ 2 tomacorrientes por cocina, comedor, dormitorio, sala (2.10.1); ≥ 1 luz con interruptor por salón habitable, pasillo, escalera y garaje (2.11); tomas de baño y exterior 120 V 15/20 A tipo con tierra (2.4.1); tomas de equipos fijos tipo con tierra (2.3.1). Opcional: ningún punto de pared a > 2.50 m de una toma; toma de lavadora a < 2.00 m (2.10.2).
5. Ramales: 15 A/No. 14, 20 A/No. 12, 30 A/No. 10, 40 A/No. 8, 50 A/No. 6 (Tabla 4.4); carga ≤ 80 % (2.8); 150 VA por salida general (4.1.3); protección ≤ ampacidad (2.6).
6. Caída de tensión: 3 % alimentador, 3 % ramal, 5 % total (3.1.4).
7. Acometida: ≥ 60 A 3 hilos si ≥ 6 ramales de 2 hilos; ≥ 100 A 3 hilos si carga ≥ 10 kW (5.5.2.1); desconexión ≥ 60 A «toda otra instalación» (5.8.8); aérea ≥ No. 8 Cu, 3.00/3.60 m de altura, punto de fijación ≥ 3.00 m (5.3); soterrada ≥ No. 6 Cu, Tabla 5.1 (5.4, 5.6.6); medidor visible y accesible (5.9.4); espacio de trabajo 0.75 m (5.8.3).
8. Tierra: electrodo (estructura, tubería metálica de agua o electrodo con depósito de cobre) (7.2.4); conductor al electrodo Tabla 7.1 (acometida ≤ No. 2 Cu → No. 8 Cu); tierra de equipos Tabla 7.2 (15 A → 14; 20 A → 12; 30-60 A → 10; 100 A → 8; 200 A → 6).
9. Planos para legalizar: plantas con circuitos, detalle de paneles, memoria de caída de voltaje y demanda máxima, unifilar, diagrama vertical si ≥ 2 niveles, leyenda (1.4); diagrama de alimentadores con carga conectada y calibres (3.4).

## 14. No lo trata el R-003 (o no está disponible en el PDF)

- **No define 120/240 V** como sistema de vivienda; solo menciona 115/230, 120/208 y 132 V máx. a tierra.
- **No da fórmula de caída de tensión** ni valores de resistencia/impedancia de conductores; solo los porcentajes límite.
- **No exige GFCI/interruptor diferencial** en baños, cocina ni exterior: solo tomacorriente «tipo para aterrizar» (2.4.1). El interruptor contra fallas a tierra aparece solo como opción en alimentadores (3.8).
- **No fija separación máxima obligatoria de tomacorrientes en viviendas** (el 2.50 m del Art. 2.10.2 es «opcional para viviendas»); **no fija altura de tomacorrientes, interruptores ni paneles**; nada sobre tomacorrientes de mostrador de cocina ni de isla.
- **No da número máximo de salidas por circuito**; solo 150 VA/salida y el 80 % de carga.
- **No hay tabla de canalizaciones**: ni diámetros de tubería, ni porcentaje de ocupación, ni radios de curvatura, ni tamaños de cajas.
- **No trata dimensiones del electrodo de tierra** (longitud, diámetro de varilla) ni resistencia máxima a tierra; la frase «8 milésimas de depósito de cobre» es todo lo que dice.
- **No incluye simbología gráfica** ni formato de láminas; solo la lista de contenidos del Art. 1.4 y la exigencia de «leyenda».
- **No trata iluminación exterior, alumbrado de emergencia ni niveles obligatorios**: la Tabla 4.3 es «recomendada» y sirve para justificar cargas menores.
- **No trata cargas de aire acondicionado ni calentadores de agua residenciales** de forma específica (solo «por la capacidad en amperios del utensilio», 4.1.3).
- **No trata factor de potencia, corriente de cortocircuito, capacidad interruptiva ni selectividad** de protecciones más allá de lo dicho en §9.
- **No trata conductores de aluminio en tablas de ampacidad** (Tablas 4.5 y 4.6 son solo de cobre); Al aparece solo en calibres mínimos de acometida y Tabla 7.1.
- **No trata instalaciones interiores** (alambrado oculto, cajas, altura de luminarias en vivienda, interruptores) ni sistemas de baja tensión (timbre, TV, teléfono).
- **Ausentes en el PDF (folios 32, 39, 40)**: carga de lavandería en el alimentador (4.3.7), texto de secadoras (4.3.8), notas 1-5 de la Tabla 4.9, resto del cálculo opcional 4.3.14 y **Tabla 4.12** (factor de demanda para grupos de viviendas o multifamiliares).
- El reglamento se declara «Parte I» y remite al Reglamento de Sometimiento y Aprobación de Proyectos (Decreto 1661) y a las normas de la CDE para lo exterior a la acometida (Introducción p. 4; 1.2 p. 8). Bibliografía: Código Eléctrico de Puerto Rico 1975 y Recomendaciones Provisionales SEOPC 1981 (p. 79).
