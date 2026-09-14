---
nombre: estructura
siempre: no
cuando: cimentación, zapatas, columnas, vigas, losas, muros de bloques, prediseño estructural, secciones constructivas, revisar la estructura antes de legalizar
---
Estructura de vivienda en la República Dominicana: lo que el estudio asume en
prediseño y lo que exigen los reglamentos del MOPC. Todo valor normativo de aquí
sale de los extractos artículo por artículo (r033-hormigon-armado.md,
r027-mamposteria-r001-sismico.md, r024-geotecnia.md, r009-especificaciones-
construccion.md); para el artículo exacto o una tabla completa, léelos. Lo que no
esté en ellos ni en el PDF, no se afirma.

REGLA DE ORO
Todo es PREDISEÑO hasta que lo revisa y firma el ingeniero estructural, y sus
dimensiones mandan cuando existan. Dilo siempre que des una medida estructural.
Un juego que va a legalizar no puede salir con un valor por debajo de los mínimos
de esta lista: revísala antes de entregar.

REGLAMENTOS QUE APLICAN (todos en /opt/revit/NORMAS)
R-001 sísmico · R-033 hormigón armado · R-027 mampostería estructural · R-024
estudios geotécnicos · R-028 estructuras de acero · R-009 especificaciones
generales de construcción.

SUPUESTOS DE PREDISEÑO DEL ESTUDIO Y SU CONTRASTE CON LA NORMA
Columnas 0.30 x 0.30 → cumple: R-033 pide ≥ 30 cm y lado mayor/menor ≤ 2.5 en
  pórticos sismorresistentes (≥ 20 cm solo en estructuras de bloques) (Art. 225–227).
Zapatas aisladas 1.20 x 1.20 x 0.30, fondo a 1.20 m → cumple: planta ≥ 1.00 m,
  espesor ≥ 30 cm, profundidad ≥ 30 cm (R-033 Art. 337–349); desplante mínimo
  0.70 m, 0.85 m sobre relleno (R-024 sec. 4.3); excavación de cimientos ≥ 0.60 m
  (R-009).
Zapata combinada 1.20 x 2.50 cuando dos columnas quedan a menos de 1.5 m.
Vigas de amarre 0.25 x 0.40 bajo todos los muros de planta baja y en las líneas
  de columnas → son obligatorias: R-033 Art. 371 exige vigas de arrostramiento
  amarrando todas las zapatas, dimensión menor ≥ l/20 (máximo exigible 50 cm)
  (Art. 374–377); con luces de 5 m, 25 cm cumple.
Muros de bloque de 0.20 → cumple el mínimo del R-027 (2.2.1: 0.20 m; 15 cm solo
  si la cuantía de muros en planta Qm —densidad de muros, no acero— llega al 2 %,
  2.2.2). El R-027 solo contempla mampostería REFORZADA (barras
  en las cámaras); la «confinada» sin refuerzo interior no está reglamentada.
  R-009: varillas Ø3/8" a ≤ 80 cm en bloques, mortero 1:3 usado en 30 minutos.
Losas macizas de 0.15 → hay que COMPROBARLO paño a paño: R-033 Art. 85 pide
  h ≥ 12 cm si ln > 3 m Y h ≥ ln/(30 + 3β) (fórmula 42, β = lado largo/corto).
  Con ln = 5.00 m y β = 1 sale 0.152 m: 0.15 NO cumple; con ln = 4.70 m sale
  0.142 y sí. Peraltes mínimos en una dirección por Tabla 4 (l/14…l/28,
  voladizo l/7).
f'c 210, fy 4200 → f'c ≥ 210 uso general (R-033 Tabla 3, Art. 43); fy ≤ 4200
  con f'c ≥ 210 (Art. 44–45). OJO: a menos de 100 m de la costa el R-033 exige
  f'c ≥ 280 (Art. 43 b): Cerromar y cualquier solar de primera línea de playa.
q adm 1.5 kg/cm² → es un SUPUESTO. El R-024 obliga a estudio geotécnico en toda
  edificación nueva y no tiene tabla de capacidad presunta; en urbanizaciones de
  ≤ 2 niveles admite 1 sondeo cada 5 unidades (sec. 2.4.1). Mínimo 3 sondeos no
  alineados bajo la estructura, espaciamiento ≤ 20 m (sec. 2.4.1); asentamiento admisible 25 mm en
  zapatas, 50 mm en plateas, diferencial 6 mm cada 3 m (Art. 3).
Rellenos: capas ≤ 0.20 m compactadas al 90–95 % Proctor (R-009).

VALORES QUE HAY QUE CUMPLIR SIEMPRE (R-033 salvo indicación)
Recubrimientos (Art. 39; el pañete no cuenta, Art. 41): 7.5 cm hormigón contra
  el suelo; 5.0 cm intemperie o relleno con barras ≥ Ø3/4" y 4.0 cm con ≤ Ø5/8";
  interior: losas y muros 2.0 cm, vigas y columnas 3.5 cm al refuerzo principal
  y 2.5 cm al estribo.
Anclajes y solapes (Art. 33, 36): recto 50 db, con gancho 25 db, solape 50 db.
Ganchos (Art. 32): 180° = 4 db (≥ 6 cm); 90° = 12 db; estribos 135° = 6 db (≥ 7.5 cm).
Barra máxima Ø1" (Art. 27).
Columnas (Art. 266, 273–277): cuantía 1 % a 6 %; barra mínima Ø1/2" en bloques y
  Ø3/4" en pórticos; estribo ≥ Ø3/8" (Ø1/4" solo en bloques sin exigencia sísmica);
  zona de confinamiento en los extremos λo ≥ máx(h, ln/6, 50 cm) con separación
  ≤ mín(b/4, 10 Øestribo, 10 cm); zona central (Art. 277): en columnas sísmicas
  s ≤ mín(6 db de la barra longitudinal, b/2, 15 cm) —con Ø3/4" manda 11 cm—, y
  en las que no forman parte del sistema sísmico s ≤ 15 Øestribo y ≤ 15 cm.
Vigas (Art. 97, 121, 126–142): bw ≥ 25 cm y h < ln/4 en pórticos sísmicos; ≥ 2
  barras arriba y 2 abajo en toda sección (Art. 121); cuantía < 0.025 en sísmico; confinamiento en 2h desde la cara
  del apoyo con s ≤ d/4 y ≤ 12 cm, primer estribo a ≤ 5 cm; Tabla 5 de peraltes
  mínimos (l/11 a l/21 según apoyo).
Losas: separación del refuerzo principal ≤ 3h y ≤ 30 cm (Art. 190); refuerzo de
  retracción y temperatura 0.0020 (grado 40) o 0.0018 (grado 60) (Art. 207) con
  separación ≤ 4h y ≤ 35 cm (Art. 206); prohibido empalmar el refuerzo negativo
  sobre el apoyo (Art. 203).
Zapatas de muro (Art. 356): profundidad ≥ 25 cm, ancho ≥ 3 t, espesor ≥ 25 cm.
  Con sismo o viento la capacidad del suelo puede subir 1/3 (Art. 335).
Muros de hormigón (Art. 291, 313–324): t ≥ 15 cm y ≥ lv/20; cuantías vertical y
  horizontal ≥ 0.0025; s ≤ 3t y ≤ 30 cm; 2 Ø3/4" en extremos y alrededor de huecos.
Mampostería reforzada (R-027): f'j mortero ≥ 80, f'cm relleno ≥ 120 kg/cm²;
  juntas ≤ 2 cm; esbeltez H/t ≤ 30; cuantía vertical y horizontal ≥ 0.0006 cada
  una y ≥ 0.0012 la suma; separación de barras ≤ 60 cm (80 cm absoluto); solape
  30 db ≥ 30 cm; columnas de amarre ≥ 400 cm² con 0.01 Ac o 3 Ø1/2" y estribos
  Ø1/4" @ 20 cm, a ≤ 2H y ≤ 5 m entre sí; vigas de amarre ≥ 300 cm² con 4 Ø3/8",
  a ≤ 1.50 m (elementos de amarre, Art. 6; la separación ≤ 2H y ≤ 5 m es
  recomendación); huecos de puertas y ventanas con 2 Ø1/2" en todo el perímetro,
  vertical y horizontal, prolongadas 30 cm a cada lado (Art. 12.1); f'm por las
  Tablas 2.2/2.3 del extracto.
Sismo (R-001): Puerto Plata = Zona I y Santo Domingo = Zona II (Tabla 2, lista
  de provincias); Zona I Ss 1.55 g / S1 0.75 g, Zona II Ss 0.95 g / S1 0.55 g
  (Tabla 1, Art. 9). Vivienda = Grupo IV, U = 1.00. En Zona I solo se permite
  mampostería armada «especial»; la ordinaria no se permite en ninguna zona
  (Tabla 8). Método simplificado hasta 4 pisos solo en edificios de muros con
  cuantía de muros Qi > 5 %; deriva ≤ 0.008 h (Art. 72) (0.016 h con no estructurales desconectados); separación entre
  edificios ≥ 10 cm. Cargas vivas residenciales 200 kg/m² (400 en escaleras y
  zonas comunes), techos 100/70/50 según uso.
Control de calidad (Art. 422, 452–460, Tablas 10, 13–15): f'cr = f'c + 100;
  2 cilindros 15x30 por ensayo, ≥ 1 al día y cada 40 m³ o 200 m² de losa/muro,
  columnas por piso; aceptación: promedio de 3 ≥ f'c y ninguno < f'c − 35;
  curado 10 días vigas y losas, 7 días muros y columnas; desencofrado por días
  (Tabla 14) o por resistencia (Tabla 15): vigas y losas al 70 % de f'c, muros
  de ≤ 20 cm al 50 %, muros gruesos y columnas al 20 %.

LO QUE LOS REGLAMENTOS NO RESUELVEN (decirlo, no inventarlo)
Escaleras y cisternas no tienen dimensiones ni cuantías propias en el R-033
(las longitudes de anclaje sí las fija: 50 db / 25 db en el Art. 33 y dentro de
nudos en el Art. 285); deflexiones y cortante en losas remiten a ACI 318; los
muros de contención de bloques sí están en el R-027 Art. 11 (cámaras llenas);
mampostería confinada sin refuerzo interior no tiene R en el R-001; tabiques,
dinteles y juntas no están en el R-027. Para esos casos el
estudio aplica su prediseño y lo marca para el ingeniero.

COLOCACIÓN
Columnas donde se cruzan muros portantes, con luces de 5 m como máximo; en
marquesinas abiertas se aceptan 6 m con viga peraltada, y se anota.
Nivel de cimentación a la cota del fondo de zapata, -1.30.

SECCIONES CONSTRUCTIVAS
Una sección de vivienda a 1:50, a 1:100 si no cabe; un detalle constructivo a 1:20.
Cuatro cortes estándar: dos longitudinales (uno por cada mitad de la casa) y dos
transversales (servicio y dormitorios).
Terreno como región rellena con trama de tierra y huecos donde el corte secciona la
estructura, para que se vea lo cortado.
Tramas: muros de bloque; losas, escaleras, columnas, vigas y zapatas de hormigón.
Cadena de ejes arriba con la total, y cadena de niveles a un lado.
Cada lámina lleva el rótulo PREDISEÑO, VALIDAR ING. ESTRUCTURAL.

CÓMO LO DIBUJA EL ESTUDIO (juego de referencia; detalle completo en convenciones-estructurales.md)
Hoja de especificaciones primero: normas citadas (R-001, R-033, R-027, R-024,
ACI 318, ASCE 7/41, FEMA 356), mapa de fallas, Tabla 1 de parámetros sísmicos
(Zona I: Ss 1.42, S1 0.74, Fa 1.2, Fv 1.5, sistema M-va mampostería reforzada
especial, Rd 1.95/3.0, Cd 1.5/2.5), Tabla 2 de materiales por elemento (f'c
210, fy 4200; losas 12–18 cm rec. 2.5; vigas h 42 rec. 3.5; columnas
20/30/40/50 rec. 3.5; mampostería f'm 70 muros 15/20; platea 25 con rec. 2.5
superior y 5.0 inferior), Tabla 3 de cargas (entrepiso viva 200 / muerta 180,
techo 100 / 120), notas del hormigón, suelo asumido (q adm 1.20 kg/cm², balasto
1.50, corte y relleno mínimos 1.00 m), ganchos por diámetro, anclaje a
compresión, empalmes clase A/B (Ø3/8" 50/80, Ø1/2" 80/110, Ø3/4" 90/140 cm),
radios de doblado y leyenda de abreviaturas (A.C, A.D, C.I, C.S, DF, EST, L.I,
L.S, NPT, S.I.C, M.E). Planta estructural de cimientos 1:100 con ejes
A–K / 1–11, «Datos Generales» (acero 4200, hormigón 210, platea H = 30 S.I.C.,
Ø3/8" @ 15 A.D arriba y abajo, tuberías fuera de la platea, f'm 120, bastones
@ 60, muro de 8"), tabla de zapatas (tipo, cantidad, H, Dx, Dy, As superior e
inferior), rótulo C1/Z1 en cada apoyo y bastones acotados «1.0 m Ø3/8" @ 30
C.I». Detalles de columnas 1:10 (CA 20x15 4Ø1/2", C1 20x15 6Ø1/2", C2 40x20
8Ø1/2", C3 60x20 10Ø1/2", estribos 3/8" @ 15 con el doblado dibujado), muros MH1
0.77 y MH2 1.00 x 0.20, intersecciones de bloques en T/L/cruz, conexión
hormigón–mampostería, sección de cisterna. Vigas y dinteles en alzado con las
barras acotadas y C.I/C.S; losas macizas H = 12 (15 en sala y descanso) con
Ø3/8" @ 20, temperatura @ 25, apoyos @ 30, bastones @ 60; escalera Ø1/2" @ 20;
mampostería reforzada de 8" con 1Ø3/8" @ 60 vertical y 1 barra cada 2 hiladas.
Título de dibujo con el globo «EST» y doble subrayado; tablas de encofrado y
tiempos de desencofrado en la última hoja. OJO: ese juego asume q adm sin
estudio y da Ss 1.42 frente a 1.55 del R-001: al copiar el formato, los valores
salen del reglamento y del estudio de suelos, no de la plantilla.

NOMBRES DE VISTAS Y HOJAS (acordados con el usuario, 2026-09-13)
Vistas: «EST Cimientos», «EST Losa <nivel>», «EST Especificaciones».
Hojas: EST-01 planta estructural de cimientos, EST-02 planta estructural de losa
por nivel, EST-03 especificaciones y detalles.
Títulos: «PLANTA ESTRUCTURAL DE CIMIENTOS» (ESC. 1:100), «PLANTA ESTRUCTURAL DE
LOSA 2DO NIVEL», «ESPECIFICACIONES Y DETALLES». Cada lámina lleva el rótulo
PREDISEÑO, VALIDAR ING. ESTRUCTURAL mientras no la firme el ingeniero.

LISTA DE REVISIÓN ANTES DE LEGALIZAR (estructura)
- [ ] Estudio geotécnico en el expediente (R-024 lo exige siempre).
- [ ] f'c ≥ 210; ≥ 280 si el solar está a menos de 100 m de la costa.
- [ ] Columnas ≥ 30 x 30 con estribos Ø3/8" y confinamiento en los extremos.
- [ ] Vigas ≥ 25 cm de ancho, 2+2 barras, estribos @ ≤ 12 cm en 2h junto a apoyos.
- [ ] Vigas de arrostramiento uniendo TODAS las zapatas.
- [ ] Zapatas ≥ 1.00 m y ≥ 30 cm de espesor, recubrimiento 7.5 cm, fondo ≥ 0.70 m.
- [ ] Muros de bloque ≥ 20 cm con refuerzo vertical y horizontal ≥ 0.0006 y
      columnas/vigas de amarre en los límites del R-027.
- [ ] Losas ≥ 12 cm y ≥ ln/(30 + 3β) en dos direcciones (Art. 85), o el peralte de la Tabla 4 en una dirección.
- [ ] Zona sísmica y tipo de suelo declarados en la memoria; deriva comprobada.
- [ ] Rótulo PREDISEÑO y firma del ingeniero estructural.
