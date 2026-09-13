# Auditoría de estructura.md contra los reglamentos MOPC

Documento: /mnt/c/Users/deyvi/Documents/pascore-dev/agente/conocimiento/paises/do/estructura.md
Fuentes: r033.txt, r027.txt, r001.txt, r024.txt, ocr/r-009.txt (texto extraído de los PDF de /opt/revit/NORMAS) y páginas renderizadas cuando el texto era tabla o fórmula (aud_r033_art85.png, aud_r001_t8b.png, aud_r001_sep.png).

Veredictos: CORRECTO · CORRECTO* (valor y cita bien, pero falta un matiz que cambia la lectura) · CITA MAL · VALOR MAL · NO ENCONTRADO · AMBIGUO.

## Tabla de afirmaciones

| # | Afirmación del documento | Cita dada | Veredicto | Evidencia (pasaje literal) |
|---|---|---|---|---|
| 1 | Columnas: ≥ 30 cm y lado mayor/menor ≤ 2.5 en pórticos sismorresistentes | R-033 Art. 225–227 | CORRECTO | Art. 227: "a) La dimensión menor ... no debe ser menor que 30 cm. b) La relación entre la dimensión mayor ... y la dimensión menor, no debe ser mayor que 2.5." |
| 2 | "≥ 20 cm solo en estructuras de bloques" | R-033 Art. 225 | CORRECTO* | Art. 225: "Ninguna columna cuadrada o rectangular de la estructura principal puede tener una dimensión menor de 20 cm" (es el mínimo general, no exclusivo de bloques); Art. 226: dentro de muro de bloques ≥ 15 cm puede tener el ancho del muro con área ≥ 400 cm². |
| 3 | Zapatas aisladas: planta ≥ 1.00 m, espesor ≥ 30 cm, profundidad ≥ 30 cm | R-033 Art. 337–349 | CORRECTO | Art. 337 a) "no debe ser menor de 30 cm por debajo del nivel superior del estrato de terreno con la capacidad de soporte"; b) "La mínima dimensión de la zapata en planta debe ser 1.00 m"; c) "no debe ser menor de 30 cm. El recubrimiento mínimo de la camada inferior debe ser 7.5 cm". |
| 4 | Desplante mínimo 0.70 m, 0.85 m sobre relleno | R-024 sec. 4.3 | CORRECTO | 4.3: "profundidad mínima de 0.70 m por debajo del nivel final del terreno. Las zapatas apoyadas sobre relleno deberán tener una profundidad mínima de 0.85 m." |
| 5 | Excavación de cimientos ≥ 0.60 m | R-009 | CORRECTO | R-009 (excavaciones, p. 16 OCR): "Dicha profudidad no deberá ser menor de 0.60 metros a partir del nivel del terreno, después de retirada la capa vegetal." |
| 6 | Zapata combinada 1.20 x 2.50 si columnas a < 1.5 m | (sin cita) | SUPUESTO | Criterio del estudio; no se contrasta con norma. |
| 7 | Vigas de arrostramiento obligatorias amarrando todas las zapatas | R-033 Art. 371 | CORRECTO | Art. 371: "Todos los elementos de cimentación, tales como: zapatas ... se deben amarrar por medio de vigas de arrostramiento". |
| 8 | Dimensión menor ≥ l/20, máximo exigible 50 cm | R-033 Art. 374–377 | CORRECTO | Art. 376: "su dimensión menor debe ser mayor o igual a l/20, sin necesidad de exceder 50 cm". (El artículo exacto es el 376.) |
| 9 | Muro de bloque ≥ 20 cm; 15 cm solo si la cuantía llega al 2 % | R-027 | CORRECTO* | 2.2.1: "no deberá ser menor de 0.20 m (8")"; 2.2.2: "si se demuestra que la cuantía de muros (Qm) ... no es menor de 2%. El espesor ... no deberá ser menor de 0.15 m". Es cuantía DE MUROS (densidad de muros en planta), no cuantía de acero. |
| 10 | R-027 solo contempla mampostería reforzada; la confinada sin refuerzo no está reglamentada | R-027 | CORRECTO | 1.8.2 "MAMPOSTERÍA NO REFORZADA ... deben aplicarse los requisitos del capitulo 3.3 del ACI 530"; C5: "mampostería no reforzada ... no está contemplado como opción de diseño en este código". "confinad" = 0 apariciones. |
| 11 | R-009: varillas Ø3/8" a ≤ 80 cm en bloques | R-009 | CORRECTO | 9.3: "se armarán con varillas verticales de 9.5 mm. (3/8") de diámetro y a no más de 80 cm. de distancia a lo largo del muro". |
| 12 | R-009: mortero 1:3 usado en 30 minutos | R-009 | CORRECTO | Tabla 9.1 (cemento 1.00 / arena 3.00); 9.3.3: "preparado para utilizarse dentro de los treinta minutos posteriores a su fabricación". |
| 13 | Losas macizas 0.15 cumple: dos direcciones h ≥ 12 cm si ln > 3 m | R-033 Art. 85 | AMBIGUO (incompleto) | Art. 85: "no debe ser menor que 0.12 m en losas con ln > 3.00 m ... ni los valores obtenidos por medio de la fórmula (42)": h_min = ln/(30+3β). Con ln = 5.00 m y β = 1 da 0.152 m > 0.15; con ln = 4.70 m da 0.142 m. El 0.15 no "cumple" sin comprobar (42). |
| 14 | Peraltes mínimos Tabla 4 (l/14…l/28, voladizo l/7) | R-033 Tabla 4 | CORRECTO* | Tabla 4 (Art. 84): entrepiso l/14, l/16, l/19, voladizo l/7; techo l/20, l/24, l/28, voladizo l/10. Es la tabla de losas en UNA dirección. |
| 15 | f'c ≥ 210 uso general | R-033 Tabla 3, Art. 43 | CORRECTO | Tabla 3: "180 Solo en zapatas de muros de bloques / ≥210 Uso general". |
| 16 | fy ≤ 4200 con f'c ≥ 210 | R-033 Art. 44–45 | CORRECTO | Art. 45: "Con hormigones ... f'c ≥ 210 kg/cm², no se debe usar ... un esfuerzo de fluencia mayor de 4,200 kg/cm² (Grado 60), si se usan barras corrugadas". |
| 17 | A < 100 m de la costa f'c ≥ 280 | R-033 Art. 43 b | CORRECTO | Art. 43 b): "En edificaciones construidas a menos de 100 m de la costa no se permite el uso de hormigones de una resistencia menor de 280 kg/cm²." |
| 18 | R-024 obliga a estudio geotécnico en toda edificación nueva | R-024 | CORRECTO | Campo de aplicación: "aplicación general para todas las edificaciones a ser construidas en el Territorio Nacional ... No se aceptarán cálculos estructurales de los proyectos que no cumplan con estas disposiciones." |
| 19 | R-024 no tiene tabla de capacidad presunta | R-024 | CORRECTO | "presunt" = 0 apariciones; tablas existentes: 2.1 clase de sitio, 4.1 factores Nc, 4.2 NMS/RQD, 4.3 forma y rigidez, 5.1/5.2 pilotes, 7.1 SPT. Ninguna da q adm por tipo de suelo. |
| 20 | Urbanizaciones ≤ 2 niveles: 1 sondeo cada 5 unidades | R-024 sec. 2.4.1 | CORRECTO | 2.4.1: "grupos de edificaciones de no más de dos niveles de altura, como urbanizaciones de casas, se requerirá como mínimo un sondeo cada 5 unidades, siempre que no se trate de una zona cavernosa". |
| 21 | Mínimo 3 sondeos no alineados, espaciamiento ≤ 20 m | R-024 sec. 2.3.1 | CITA MAL → 2.4.1 | 2.4.1: "El espaciamiento entre sondeos bajo la estructura no será mayor que 20 m ... Se requerirán al menos tres sondeos no alineados bajo la estructura." La 2.3.1 es "Definición del manto rocoso". |
| 22 | Asentamiento admisible 25 mm zapatas, 50 mm plateas, diferencial 6 mm cada 3 m | R-024 Art. 3 | CORRECTO | 3.2: "asentamientos absolutos se limiten a 25 milímetros. Los asentamientos diferenciales ... 6 milímetros para apoyos espaciados a 3 m"; 3.3: "plateas se limitarán a 50 milímetros". |
| 23 | Rellenos: capas ≤ 0.20 m al 90–95 % Proctor | R-009 | CORRECTO | 5.4.1.1: "capas de espesor que no excedan de 0.20 metros"; 5.4.1.2: "densidad mínima del 90 al 95 por ciento de la obtenida en el laboratorio por el Método Proctor Standard o el modificado". |
| 24 | Recubrimientos 7.5 / 5.0 (≥Ø3/4") / 4.0 (≤Ø5/8") / losas y muros 2.0 / vigas-columnas 3.5 / estribo 2.5 | R-033 Art. 39 | CORRECTO | Art. 39 a) 7.5 cm; b)1 "Barras ø3/4" y ø1" 5.0 cm"; b)2 "ø5/8" y menores 4.0 cm"; c)1 "losas, muros y viguetas: 2.0 cm"; c)2 "Refuerzo principal: 3.5 cm"; c)3 "Estribos y espirales: 2.5 cm". |
| 25 | El pañete no cuenta | R-033 Art. 41 | CORRECTO | Art. 41: "El pañete de terminación no puede ser considerado como parte del recubrimiento." |
| 26 | Anclaje recto 50 db, con gancho 25 db, solape 50 db | R-033 Art. 33, 36 | CORRECTO | Art. 33 a) "50·db"; b) "25·db"; Art. 36: "solape ... es de 50·db". |
| 27 | Ganchos 180° = 4 db (≥ 6 cm); 90° = 12 db; estribos 135° = 6 db (≥ 7.5 cm) | R-033 Art. 32 | CORRECTO | Art. 32 a) "180º más una extensión recta ≥ 4·db; pero no menor de 6.0 cm"; b) "90º ... ≥ 12·db"; c) "estribos ... 135º ... ≥ 6·db; pero no menor de 7.5 cm". |
| 28 | Barra máxima Ø1" | R-033 Art. 27 | CORRECTO | Art. 27: "no se deberán usar barras corrugadas de más de ø1" (No 8)". |
| 29 | Columnas: cuantía 1 % a 6 % | R-033 Art. 266 | CORRECTO | Art. 266 a): "no debe ser menor que 0.01 ni mayor que 0.06 veces el área bruta Ag". |
| 30 | Barra mínima Ø1/2" en bloques y Ø3/4" en pórticos | R-033 Art. 266 | CORRECTO | Art. 266 d): "ø1/2" (No. 4), en edificios de bloques y ø3/4" (No. 6), en edificios de pórticos". |
| 31 | Estribo ≥ Ø3/8" (Ø1/4" solo en bloques sin exigencia sísmica) | R-033 Art. 273 | CORRECTO | Art. 273 a): "estribo con un diámetro mínimo de ø3/8". En edificios de bloques, en columnas que no sean parte del sistema de resistencia sísmica, se permite ... ø1/4"". |
| 32 | λo ≥ máx(h, ln/6, 50 cm) | R-033 Art. 274 | CORRECTO | Art. 274: "a) La máxima dimensión transversal de la columna b) 1/6 de la longitud libre c) 50 cm." |
| 33 | Separación en zona de confinamiento ≤ mín(b/4, 10 Øestribo, 10 cm) | R-033 Art. 275 | CORRECTO | Art. 275 a): "no debe ser mayor que un cuarto de la dimensión menor de la columna, 10 veces el diámetro del estribo o 10 cm." |
| 34 | Zona central s ≤ 15 cm | R-033 Art. 277 | CORRECTO* | Art. 277 b) (sísmico): "6 veces el diámetro de la barra longitudinal más pequeña, la mitad de la dimensión menor ... o 15 cm". Faltan los dos primeros límites (con Ø3/4" → 11.4 cm manda). |
| 35 | Vigas bw ≥ 25 cm y h < ln/4 en pórticos sísmicos | R-033 Art. 97 | CORRECTO | Art. 97 a) "El ancho bw no debe ser menor que 25 cm"; c) "La altura h debe ser menor que un cuarto de la luz libre". |
| 36 | ≥ 2 barras arriba y 2 abajo | R-033 Art. 97, 126–142 | CITA MAL → Art. 121 | Art. 121: "Se deberán disponer por lo menos dos barras longitudinales arriba y abajo en cualquier sección." No está en 97 ni en 126–142. |
| 37 | Cuantía < 0.025 en sísmico | R-033 Art. 126 | CORRECTO | Art. 126 b): "las cuantías de refuerzo positivo y negativo deben ser menores que 0.025." |
| 38 | Confinamiento en 2h desde la cara del apoyo, s ≤ d/4 y ≤ 12 cm, primer estribo ≤ 5 cm | R-033 Art. 126–142 | CORRECTO | Art. 138 b)1 "distancia igual a 2·h ... a partir de la cara del apoyo"; Art. 139 "no más de 5 cm"; Art. 140 "no puede exceder de d/4 o 12 cm". |
| 39 | Tabla 5 peraltes mínimos l/11 a l/21 | R-033 Tabla 5 | CORRECTO | Tabla 5: entrepiso l/11, l/12, l/14, voladizo l/5; techo l/16, l/18.5, l/21, voladizo l/8. |
| 40 | Losas: separación de barras ≤ 3h y ≤ 30 cm | R-033 Art. 85, 203, 207 | CITA MAL → Art. 190 | Art. 190: "El refuerzo principal debe tener una separación no mayor que 3 veces el espesor de la losa o 30 cm." (Para retracción, Art. 206: 4h o 35 cm.) |
| 41 | Retracción y temperatura 0.0020 (grado 40) / 0.0018 (grado 60) | R-033 Art. 207 | CORRECTO | Art. 207: "a. fy = 2800 (Grado 40): 0.0020 b. fy = 4200 (Grado 60) o malla: 0.0018". |
| 42 | Prohibido empalmar el refuerzo negativo sobre el apoyo | R-033 Art. 203 | CORRECTO* | Art. 203: "No se permite hacer empalmes de barras del refuerzo para momento negativo." (Prohibición absoluta, no solo "sobre el apoyo".) |
| 43 | Zapatas de muro: profundidad ≥ 25 cm, ancho ≥ 3 t, espesor ≥ 25 cm | R-033 Art. 356 | CORRECTO | Art. 356 a) "no debe ser menor de 25 cm por debajo del nivel superior del estrato"; b) "tres veces el espesor del muro"; c) "no debe ser menor de 25 cm". |
| 44 | Con sismo o viento la capacidad del suelo sube 1/3 | R-033 Art. 335 | CORRECTO | Art. 335: "se permite aumentar en 1/3 el esfuerzo admisible del terreno qa." |
| 45 | Muros de hormigón t ≥ 15 cm y ≥ lv/20 | R-033 Art. 291 | CORRECTO | Art. 291: "a) 15 cm b) 1/20 de la distancia libre vertical entre soportes laterales lv". |
| 46 | Cuantías ≥ 0.0025; s ≤ 3t y ≤ 30 cm; 2 Ø3/4" en extremos y huecos | R-033 Art. 313–324 | CORRECTO | Art. 313/319 "no debe ser menor que 0.0025"; Art. 316/320 "tres veces el espesor del muro, pero no más de 30 cm"; Art. 324 "al menos dos barras ø3/4" ... extremos de los muros, y alrededor de los huecos". |
| 47 | Mampostería: f'j mortero ≥ 80, f'cm relleno ≥ 120 kg/cm² | R-027 | CORRECTO | 2.5.4: "mortero de las juntas ... no deberá ser menor de 80 Kg/cm2"; 2.5.2: "hormigón en las cámaras, no deberá ser menor de 120 Kg/cm2". |
| 48 | Juntas ≤ 2 cm | R-027 | CORRECTO | 2.5.5: "las juntas no deberá ser mayor 2 cm." |
| 49 | Esbeltez H/t ≤ 30 | R-027 | CORRECTO | 1.6.4: "La relación de esbeltez de muros (H/tb) no será mayor de 30." |
| 50 | Cuantía vertical y horizontal ≥ 0.0006 cada una y ≥ 0.0012 la suma | R-027 | CORRECTO | 5.1 "≥ 0.0006"; 5.2 "≥ 0.0006"; 5.3 "ρv + ρh ≥ 0.0012". |
| 51 | Separación de barras ≤ 60 cm (80 cm absoluto) | R-027 | CORRECTO | 5.4.1/5.4.2 "no deberá ser mayor a 60 cm"; 4.4.1 "nunca tendrá un espaciamiento mayor de 80 cm". |
| 52 | Solape 30 db ≥ 30 cm | R-027 | CORRECTO | 4.5.1: "igual a 30db, pero nunca deberá ser menor de 30 cm." |
| 53 | Columnas de amarre ≥ 400 cm² con 0.01 Ac o 3 Ø1/2", estribos Ø1/4" @ 20 cm | R-027 Art. 6 | CORRECTO | 6.2.3 "400 cm2"; 6.2.5.1 "0.01·Ac ... 3 barras ≥ 1/2""; 6.2.5.2 "estribo ≥ 1/4" ... no será mayor que 20 cm". |
| 54 | Columnas de amarre a ≤ 2H y ≤ 5 m entre sí | R-027 Art. 6 | CORRECTO* | 6.2.4: "Se recomienda colocar columnas de amarre ... c. En puntos intermedios ... no mayor de dos (2) veces su altura, ni de 5 m." Es recomendación, no obligación. |
| 55 | Vigas de amarre ≥ 300 cm² con 4 Ø3/8", a ≤ 1.50 m | R-027 Art. 6 | CORRECTO | 6.3.3 "300 cm2"; 6.3.4 "no será mayor de 1.50 m"; 6.3.5.1 "4 barras ≥ 3/8"". |
| 56 | Huecos con 2 Ø1/2" perimetrales prolongadas 30 cm | R-027 Art. 6 y tablas 2.2/2.3 | CITA MAL → Art. 12 | 12.1: "en todo el perímetro de las aberturas de puertas y ventanas, por lo menos, dos barras de 1/2" ... sobrepase la dimensión de la abertura, por lo menos, 30 cm a ambos lados." Las Tablas 2.2/2.3 del R-027 son valores de f'm, no tratan huecos. |
| 57 | Puerto Plata = Zona I; Santo Domingo = Zona II | R-001 Tabla 2 | CORRECTO | Tabla 2: "Puerto Plata / Todas las Localidades. / -" (columna Zona I); "Distrito Nacional y Santo Domingo / - / Todas las Localidades." (Zona II). |
| 58 | Ss 1.55 g, S1 0.75 g (Zona I); Ss 0.95 g, S1 0.55 g (Zona II) | R-001 Tabla 2 | CITA MAL → Tabla 1 (Art. 9) | Tabla 1 "ZONIFICACIÓN SÍSMICA. VALORES DE SS y S1: I 1.55 g 0.75 g / II 0.95 g 0.55 g". La Tabla 2 es la lista de poblaciones. |
| 59 | Vivienda = Grupo IV, U = 1.00 | R-001 | CORRECTO | Art. 22 d) "GRUPO IV ... apartamentos familiares"; Tabla 7: "IV 1.00". |
| 60 | Zona I solo mampostería armada especial; la ordinaria no se permite en ninguna zona | R-001 Tabla 8 | CORRECTO | Tabla 8 (pág. PDF 21–22): M-V especial: Zona 1 = 12 m, Zona 2 = 18 m; M-VI intermedia: NP / 12; M-VIIa y M-VIIb ordinaria: NP / NP. |
| 61 | Método simplificado hasta 4 pisos | R-001 Art. 31 | CORRECTO* | Art. 31 a): "Grupos IV y V ... tipos M ... con un número de pisos menor o igual que cuatro (4)"; además c) "cuantía de muro Qi ... mayor que el 5%", d) H/Dmín ≤ 1.5. Solo edificios de muros. |
| 62 | Deriva ≤ 0.008 h (0.016 h con no estructurales desconectados) | R-001 Art. 72, 74 | CORRECTO | Art. 72 "no será mayor que 0.008 h"; Art. 74 "se podrá ampliar este límite a 0.016 h." |
| 63 | Separación entre edificios ≥ 10 cm | R-001 Art. 75 | CORRECTO | Art. 75 (pág. PDF 35): "√(D1TOT² + D2TOT²) ≥ 10 cm". |
| 64 | Cargas vivas residenciales 200 kg/m² (400 en escaleras y zonas comunes) | R-001 cargas | CORRECTO* | 1.1 Residencias: "a) Balcones, escaleras ... 400 / b) Otras áreas 200". "Zonas comunes" no aparece; en hoteles pasillos y vestíbulos son 500. |
| 65 | Techos 100/70/50 según uso | R-001 cargas | CORRECTO | 9.1 planos o ≤ 10 %: 100; 9.2 10–20 %: 70; 9.3 > 20 %: 50. (Según pendiente, no "según uso".) |
| 66 | f'cr = f'c + 100 | R-033 Art. 422 | CORRECTO | Art. 422: "resistencia promedio f'cr de 100 kg/cm² mayor que la resistencia nominal f'c". |
| 67 | 2 cilindros 15x30 por ensayo, ≥ 1 al día y cada 40 m³ o 200 m², columnas por piso | R-033 Art. 452–453 | CORRECTO | Art. 452 "2 cilindros de 15 cm x 30 cm"; Art. 453 "no menos de una vez por día, ni menos de una vez por cada 40 m³ ... o una vez por cada 200 m² de área de losas o muros ... columnas por piso". |
| 68 | Aceptación: promedio de 3 ≥ f'c y ninguno < f'c − 35 | R-033 Art. 460 | CORRECTO | Art. 460 a) "conjuntos de tres resultados consecutivos ... igualen o excedan f'c"; b) "ningún resultado individual ... inferior a f'c en 35 kg/cm² o más". |
| 69 | Curado 10 días vigas y losas, 7 días muros y columnas | R-033 Tabla 13 | CORRECTO | Tabla 13 (Art. 465): "Vigas y losas autoportantes 10 / Muros y columnas 7 / Pisos y pavimentos 7". |
| 70 | Desencofrado 10/3/2 días o al 70 % de f'c | R-033 Tablas 14–15 | VALOR MAL (parcial) | Tabla 14: 10 / 3 / 2 días (correcto). Tabla 15: "Vigas y losas autoportantes 0.7·f'c / Muros de 20 cm y menos 0.5·f'c / Muros gruesos y columnas 0.2·f'c". El 70 % es solo para vigas y losas. La Tabla 10 citada es de revenimientos (slump), no aplica. |
| 71 | Escaleras, muros de contención y cisternas no tienen dimensiones ni cuantías propias en el R-033 | R-033 | CORRECTO* | "escalera": solo cargas (l. 2017) y Art. 92 a) "Escaleras, rampas" como elementos no sísmicos; "cisterna": solo Art. 92 b); "contenci": 1 mención en glosario. Ojo: el R-027 Art. 11 SÍ regula muros de contención de bloques (20 cm, H libre ≤ 1.5 m, cámaras llenas con 3/8"). |
| 72 | Deflexiones remiten a ACI 318 | R-033 | CORRECTO | Art. 87: "análisis según los requerimientos del Artículo 9.5 'Control de Deformaciones' del ACI 318". |
| 73 | Cortante en losas remite a ACI 318 | R-033 | CORRECTO* | Art. 193 da Vc = 0.53√f'c·b·d; Art. 194: "Si Vu > Ø·Vn la sección requiere armadura de corte, lo cual está fuera del alcance de este Reglamento ... se deberá usar el Reglamento ACI 318". Solo remite cuando hace falta armadura de corte. |
| 74 | Longitudes de desarrollo variables remiten a ACI 318 | R-033 | NO ENCONTRADO | Art. 33 fija 50·db / 25·db; Art. 285 da ldh en nudos (Ec. 132, ≥ 8db, 15 cm). Ningún artículo remite las longitudes de desarrollo al ACI (búsquedas "longitud de desarrollo", "ACI 318"). |
| 75 | Mampostería confinada sin refuerzo interior no tiene R en el R-001 | R-001 | CORRECTO | Única mención: definición 18) "MUROS DE BLOQUES CONFINADOS ... verticalmente armados, enmarcados por vigas y columnas"; Tabla 8 solo tiene filas M-V/M-VI/M-VII "mampostería armada". |
| 76 | Tabiques, dinteles y juntas no están en el R-027 | R-027 | CORRECTO* | "tabique": 0. "junta de control/dilatación/expansión": solo definición en glosario (l. 498). "dintel": 6 menciones; 10.2–10.4 regulan el APOYO de vigas/dinteles sobre mampostería (aplastamiento, cámaras llenas), no el diseño del dintel. |
| 77 | Lista: recubrimiento zapatas 7.5 cm, fondo ≥ 0.70 m | R-033 Art. 337 c / R-024 4.3 | CORRECTO | Ver #3 y #4. |
| 78 | Lista: vigas estribos @ ≤ 12 cm en 2h junto a apoyos | R-033 Art. 138–140 | CORRECTO | Ver #38. |

## Recuento

| Veredicto | N |
|---|---|
| CORRECTO | 55 |
| CORRECTO* (matiz que falta) | 13 |
| CITA MAL | 5 (#21, #36, #40, #56, #58) |
| VALOR MAL | 1 (#70) |
| NO ENCONTRADO | 1 (#74) |
| AMBIGUO / incompleto | 1 (#13) |
| SUPUESTO sin norma | 1 (#6) |
| Total | 77 |

## Correcciones concretas (texto a sustituir en estructura.md)

1. Línea 47–48: `Mínimo 3 sondeos no alineados, espaciamiento ≤ 20 m (sec. 2.3.1)` → `Mínimo 3 sondeos no alineados, espaciamiento ≤ 20 m (sec. 2.4.1)`.
2. Línea 64–65: `Vigas (Art. 97, 126–142): bw ≥ 25 cm y h < ln/4 en pórticos sísmicos; ≥ 2 barras arriba y 2 abajo;` → `Vigas (Art. 97, 121, 126–142): bw ≥ 25 cm y h < ln/4 en pórticos sísmicos; ≥ 2 barras arriba y 2 abajo (Art. 121);`.
3. Línea 68: `Losas (Art. 85, 203, 207): separación de barras ≤ 3h y ≤ 30 cm;` → `Losas (Art. 190, 203, 206–207): separación del refuerzo principal ≤ 3h y ≤ 30 cm (Art. 190), del de retracción ≤ 4h y ≤ 35 cm (Art. 206);`.
4. Línea 80–81: `(Art. 6 y tablas 2.2/2.3 en el extracto)` → `(R-027 secs. 2.2, 2.5, 4.3–4.5, 5.1–5.4, 6.2–6.3; huecos en Art. 12)`.
5. Línea 82–83: `Santo Domingo = Zona II (Ss 0.95 g, S1 0.55 g) (Tabla 2)` → `Santo Domingo = Zona II (Ss 0.95 g, S1 0.55 g) (zonas por Tabla 2; Ss/S1 por Tabla 1, Art. 9)`.
6. Línea 92–93: `desencofrado 10/3/2 días o al 70 % de f'c.` → `desencofrado 10/3/2 días (Tabla 14) o cuando el hormigón alcance 0.7 f'c en vigas y losas, 0.5 f'c en muros ≤ 20 cm y 0.2 f'c en muros gruesos y columnas (Tabla 15).` Y en la cabecera `Tablas 10, 13–15` → `Tablas 13–15` (la Tabla 10 es de revenimientos).
7. Línea 40–41: `Losas macizas de 0.15 → cumple: dos direcciones h ≥ 12 cm si ln > 3 m (R-033 Art. 85);` → `Losas macizas de 0.15 → cumple si además h ≥ ln/(30+3β) (Art. 85, fórmula 42): con ln = 4.70 m cuadrada da 0.142 m; con ln = 5.00 m da 0.152 m y NO cumple. Mínimo absoluto 12 cm si ln > 3 m;`.
8. Línea 97: `longitudes de desarrollo variables, deflexiones y cortante en losas remiten a ACI 318;` → `deflexiones menores que las de Tabla 4/5 (Art. 87) y armadura de corte en losas (Art. 194) remiten a ACI 318; las longitudes de anclaje son fijas: 50 db recto, 25 db con gancho (Art. 33), y en nudos Art. 285;`.
9. Línea 36–37: `(20 cm; 15 cm solo si la cuantía llega al 2 %)` → `(20 cm; 15 cm solo si la cuantía de muros Qm —área de muros / área de planta— llega al 2 %, sec. 2.2.2)`.
10. Línea 25–26: `(≥ 20 cm solo en estructuras de bloques) (Art. 225–227)` → `(20 cm es el mínimo general de cualquier columna, Art. 225; dentro de un muro de bloques ≥ 15 cm puede tener el ancho del muro con área ≥ 400 cm², Art. 226)`.
11. Línea 63: `zona central s ≤ 15 cm.` → `zona central s ≤ mín(6 db longitudinal, b/2, 15 cm) en sísmico (Art. 277 b); con Ø3/4" manda 11 cm.`
12. Línea 79: `a ≤ 2H y ≤ 5 m entre sí;` → `recomendadas (no obligatorias) a ≤ 2H y ≤ 5 m entre sí (sec. 6.2.4);`.
13. Línea 87–88: `(400 en escaleras y zonas comunes), techos 100/70/50 según uso.` → `(400 en balcones y escaleras), techos 100/70/50 según pendiente (≤ 10 %, 10–20 %, > 20 %).`
14. Línea 96: añadir tras `cisternas`: `(el R-027 Art. 11 sí regula muros de contención de bloques: 20 cm, altura libre ≤ 1.5 m, cámaras llenas con Ø3/8")`.
15. Línea 99: `tabiques, dinteles y juntas no están en el R-027.` → `tabiques y juntas de control no están en el R-027; de los dinteles solo regula su apoyo sobre la mampostería (sec. 10.2–10.4), no su diseño.`
16. Línea 85: `Método simplificado hasta 4 pisos;` → `Método simplificado hasta 4 pisos solo en edificios de muros (tipos M) de Grupos IV–V con cuantía de muro > 5 % (Art. 31);`.
