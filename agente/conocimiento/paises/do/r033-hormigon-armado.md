---
nombre: r033-hormigon-armado
siempre: no
cuando: diseñar o revisar hormigón armado en República Dominicana: f'c, recubrimientos, columnas, vigas, losas, zapatas, vigas de arrostramiento, muros, estribos, anclajes, control de calidad; citar el artículo del R-033
---
Extracto artículo por artículo del R-033 «Reglamento para diseño y construcción de estructuras en hormigón armado» del MOPC (República Dominicana), leído del PDF oficial en /opt/revit/NORMAS/r-033_HORMIGON ARMADO.pdf. Cada valor lleva su artículo o tabla; lo que no aparece aquí no lo trata el reglamento (ver la sección final). Úsalo para dar valores exactos con cita, nunca de memoria. Es el reglamento vigente que exige la oficina que legaliza; el ingeniero estructural firma.

# Extracto del R-033 (MOPC, Decreto 50-12, 2012) — «Reglamento para Diseño y Construcción de Estructuras en Hormigón Armado»

Orientado al diseño y revisión de una **vivienda de 1 a 3 niveles** en hormigón armado (edificio de bloques o de pórticos). Todo valor lleva su cita: «Art. N», inciso, «Tabla N» o número de ecuación «Ec. (n)». Nada se completó con ACI 318 ni con criterio propio; lo que el reglamento no trata está en la sección final.

**Convención del texto extraído:** el símbolo «$» del PDF es el punto de multiplicación (·); «[» = ≤; «m» delante de un número = ≥; «g» = ≠. Las fórmulas del PDF salieron como listas de tokens; se reconstruyeron y cuando hay duda se indica «(reconstruida)». No hay marcas de página en el archivo; las zonas ilegibles se ubican por el artículo más cercano.

**Notación básica (Art. 11):** f'c, fy en kg/cm²; b, d, h, s, l en cm (luces de losas en m en el Título VI); ρ = As/(b·d); ρt = Ast/(b·h); ω = ρ·fy/f'c; Ø = factor de reducción; fypr = 1.25·fy; ld = longitud de desarrollo; ldh = idem con gancho; λo = longitud de zona de nudo en columnas.

---

## 0. Campo de aplicación y límites del reglamento

| Concepto | Valor | Cita |
|---|---|---|
| Se aplica a **edificios de bloques** (estructura portante de muros de bloques de hormigón, incluye viviendas de 1 y 2 pisos) y **edificios de pórticos** | — | Art. 2 a), b); Art. 10 (25), (26) |
| Edificios de bloques: pendiente máx. de vigas/losas inclinadas | 15° | Art. 3 a) 1 |
| Edificios de bloques: pendiente máx. del terreno | desnivel ≤ altura del 1er piso y ≤ 30° | Art. 3 a) 2 |
| Edificios de pórticos: nº máx. de pisos | 5 (incluyendo el del nivel del terreno), altura total ≤ 20 m (salvo Art. 253-254) | Art. 3 b) 1 |
| Edificios de pórticos: altura máx. de entrepiso (piso a piso terminado) | 4 m | Art. 3 b) 2 |
| Edificios de pórticos: pendiente máx. vigas/losas | 15° | Art. 3 b) 3 |
| Edificios de pórticos: pendiente del terreno | desnivel ≤ altura 1er piso y ≤ 30°, si lo permite el estudio de suelos | Art. 3 b) 4 |
| Casos no cubiertos → ACI 117, 301, 304, 315, 318 en su totalidad | — | Art. 4 |
| Edificios de poca altura fuera del alcance → se permite ACI IPS-1 | — | Art. 5 |
| Unidades: MKS, con equivalencia SI entre paréntesis | — | Art. 16 |
| Documentos: memoria de cálculo (sistema, cargas, materiales, resultados, esquemas de armado, detalles de ductilidad) | — | Art. 13 |
| Informe de suelos (tipo de investigación, esfuerzo admisible, características para empujes, incidencia en vecinos) | — | Art. 14 |
| Planos: materiales de cada elemento, cargas vivas y muertas, esfuerzo admisible del terreno, detalles de ductilidad; f'c de cada parte | — | Art. 15; Art. 426 |

---

## 1. Materiales

### 1.1 Hormigón

| Concepto | Valor | Cita |
|---|---|---|
| Cemento | ASTM C 150 | Art. 17 |
| Cal en mezclas de hormigón armado | **prohibida** | Art. 18 |
| Agregados | ASTM C 33 (o probados por uso/ensayos) | Art. 19, 20 |
| Tamaño máximo nominal del agregado | ≤ 1/5 de la menor dimensión entre caras de la formaleta; ≤ 1/3 del espesor de losas; ≤ 3/4 de la separación libre mínima entre barras o paquetes | Art. 21 a), b), c) (obviable según Art. 22) |
| Agua | limpia, sin cloruros, aceites, ácidos, álcalis, sales, orgánicos perjudiciales | Art. 23 |
| Agua no potable | dosificación con esa agua y resistencias a 7 y 28 días ≥ 90 % de probetas con agua potable (ASTM C 172 y C 39) | Art. 24 a), b) |
| **Tipos de hormigón (Tabla 3)** | f'c = 180 kg/cm²: **solo en zapatas de muros de bloques**; f'c ≥ 210 kg/cm²: uso general | Tabla 3 |
| f'c 180 en elementos generales | se permite solo en proyectos de interés social de viviendas económicas de **no más de un piso** | Art. 43 a) |
| Edificaciones a **menos de 100 m de la costa** | f'c mínimo **280 kg/cm²** | Art. 43 b) |
| Hormigón poco permeable | a/c ≤ 0.5 por peso; f'c mín 280 | Tabla 11; Art. 421 |
| Hormigón expuesto a agua de mar o ambientes corrosivos | a/c ≤ 0.4; f'c mín 350 | Tabla 11; Art. 421 |
| Módulo de elasticidad del hormigón | Ec = 15,000·√f'c [kg/cm²] | Art. 73 a), Ec. (35) |
| Deformación máxima del hormigón comprimido | 0.003 | Art. 75 |
| Esfuerzo de rotura por tracción | fr = 2·√f'c | Art. 82, Ec. (41) |
| Bloque rectangular de compresión | 0.85·f'c en altura a = β1·c | Art. 79 a) |
| β1 | f'c ≤ 280: β1 = 0.85 (Ec. 39); f'c > 280: β1 = 0.85 − (f'c − 280)/1400 ≥ 0.65 (Ec. 40) | Art. 79 c) |
| Peso unitario hormigón simple / armado | 2,300 / 2,400 kg/m³ | Art. 48 a), b) |
| Mortero de cemento / caliche compactado / relleno / muro de bloques (área bruta) | 2,100 / 1,900 / 1,800 / 1,800 kg/m³ | Art. 48 c)-f) |

### 1.2 Acero de refuerzo

| Concepto | Valor | Cita |
|---|---|---|
| Barras corrugadas | NORDOM 458 / ASTM A 615 o ASTM A 706; comprobación de designación por peso/m según Tabla 1 | Art. 12, 25, 26 |
| Diámetro máximo de barra corrugada | **ø1" (No. 8)** | Art. 27 |
| Barras lisas | solo en estribos o espirales; nunca como refuerzo longitudinal a flexión (salvo malla electrosoldada) | Art. 29 |
| Diámetro máximo de barra lisa | 1/2" (No. 4) | Art. 30 |
| Malla electrosoldada | ASTM A 185 / A 497; fy ≤ 5,000 kg/cm² (Gr 70); alambre mínimo 0.4 cm (W-2.0) | Art. 28 a), b), c) |
| fy máximo de diseño con f'c = 180 | 2,800 kg/cm² (Grado 40) | Art. 44 |
| fy máximo de diseño con f'c ≥ 210 | 4,200 kg/cm² (Gr 60) barras corrugadas; 5,000 kg/cm² (Gr 70) malla | Art. 45 |
| fy máximo de estribos (cortante) | 4,200 kg/cm² barras corrugadas; 5,500 kg/cm² (Gr 80) malla corrugada | Art. 135 |
| fy máximo para refuerzo de torsión | 4,200 kg/cm² | Art. 148 |
| Módulo de elasticidad del acero | Es = 2,100,000 kg/cm² | Art. 73 b), Ec. (36) |
| Deformación de fluencia | εy = fy/Es; para fy ≥ 4200 se permite 0.002 | Art. 77; Art. 71 Párrafo |
| Esfuerzo en el acero | εs < εy: fs = Es·εs (Ec. 37); εs ≥ εy: fs = fy (Ec. 38) | Art. 77 |
| Deformación mínima del acero más traccionado en flexión (N < 0.10·f'c·Ag) | εs ≥ 0.005 | Art. 76 |
| Armadura de compresión para aumentar resistencia a flexión (N < 0.10·f'c·Ag) | **no se permite** | Art. 80 |
| Mezcla de aceros de distinto fy en un mismo elemento | evitar; se admite: principal ø3/4" y ø1" de un tipo y estribos ø3/8" y ø1/2" de otro | Art. 391 |
| Oxidación | cepillar; pérdida de peso ≤ 1 % | Art. 387 |
| Soldadura de armaduras | AWS D1.4-92, soldadores calificados; prohibido soldar estribos a barras principales ya colocadas; prohibido soldar galvanizado o epóxico; a tope solo si Δø < 3 mm | Art. 389, 390, 413 |
| «Jinqueteado» (grifado) de barras longitudinales de vigas y columnas | **prohibido** | Art. 266 f); Art. 399 |

**Tabla 1 — Dimensiones nominales de las barras** (Art. 25)

| Designación | ø ref. | Diámetro cm | Área cm² | Perímetro cm | Peso kg/m |
|---|---|---|---|---|---|
| No 2 | 1/4" | 0.64 | 0.32 | 2.0 | 0.253 |
| No 3 | 3/8" | 0.95 | 0.71 | 3.0 | 0.560 |
| No 4 | 1/2" | 1.27 | 1.27 | 4.0 | 0.994 |
| No 5 | 5/8" | 1.59 | 1.98 | 5.0 | 1.552 |
| No 6 | 3/4" | 1.91 | 2.85 | 6.0 | 2.235 |
| No 8 | 1" | 2.54 | 5.07 | 8.0 | 3.973 |

El Nº de la barra indica el número de octavos de pulgada del diámetro.

### 1.3 Doblado, ganchos, anclaje y solape (Título II, Cap. II)

| Concepto | Valor | Cita |
|---|---|---|
| Dobleces y ganchos | en frío | Art. 31 a) |
| Diámetro interior de doblado, refuerzo principal | ≥ 6·db | Art. 31 b) |
| Diámetro interior de doblado, estribos ≤ No. 4 | ≥ 4·db | Art. 31 c) |
| Doblado de malla usada como estribo | ≥ 2·db alambre corrugado < 0.7 cm (W-6.0); 4·db otros | Art. 31 d) |
| **Gancho estándar 180°** | doblez 180° + extensión recta ≥ 4·db y ≥ 6.0 cm; diámetro de doblado 6·db | Art. 32 a) |
| **Gancho estándar 90°** | doblez 90° + extensión recta ≥ 12·db; diámetro de doblado 6·db | Art. 32 b) |
| **Gancho de estribo (≤ No. 4)** | 135° + extensión recta ≥ 6·db y ≥ 7.5 cm; doblado 4·db | Art. 32 c) |
| **Grapa (≤ No. 4)** | un extremo 135° (≥ 6·db, ≥ 7.5 cm, doblado 4·db); otro extremo 90° + ≥ 6·db, doblado 4·db | Art. 32 d); Art. 10 (44) |
| **Longitud de anclaje barra corrugada recta** | ld = **50·db** desde la sección crítica | Art. 33 a) |
| **Longitud de anclaje con gancho estándar** | ld = **25·db** hasta el extremo del gancho | Art. 33 b) |
| Anclaje de malla electrosoldada | contener 2 alambres transversales y ≥ 20 cm | Art. 34 |
| **Longitud de solape barra corrugada** | **50·db** | Art. 36 |
| Solape de malla electrosoldada | 2 alambres transversales y ≥ 25 cm | Art. 37 |
| Separación entre barras solapadas | ≤ 4·db | Art. 410 |
| Distancia entre centros de empalmes de distintas barras de una pieza | ≥ ld | Art. 409 |
| Empalmes en columnas | solo en la mitad central del elemento | Art. 266 e); Art. 407 |
| Empalme de paquetes | barra suplementaria del mayor ø; separación 1.2·ld (grupo de 2) o 1.3·ld (grupo de 3); **prohibido** solapar grupos de 4 | Art. 411 |
| Empalmes mecánicos | ≥ capacidad de la barra menor; deslizamiento ≤ 0.1 mm bajo servicio | Art. 414 |
| Solapes de malla | 100 % si una sola capa; 60 % si varias capas, con ≥ 50 cm entre solapes; ubicar donde tensión ≤ 80 % de la máxima | Art. 412 b) |

### 1.4 Paquetes de barras

| Concepto | Valor | Cita |
|---|---|---|
| Máximo de barras por paquete | vigas 4; columnas 2 | Art. 42 a) |
| Ubicación | en esquina de estribo o extremo de estribo suplementario | Art. 42 b) |
| Diámetro equivalente para separación y recubrimiento | el del área total del paquete | Art. 42 c); Art. 404 |

---

## 2. Recubrimientos (Título II, Cap. III)

Medidos desde la cara más exterior de la armadura (incluidos estribos) hasta la superficie del hormigón (Art. 38; Art. 10 (63)).

| Condición | Recubrimiento mínimo | Cita |
|---|---|---|
| Hormigón colocado directamente sobre el suelo y en contacto permanente con la tierra (zapatas, camada inferior) | **7.5 cm** | Art. 39 a); Art. 337 c); Art. 356 c) |
| Expuesto a la intemperie o en contacto con suelo de relleno — barras ø3/4" (No. 6) y ø1" (No. 8) | **5.0 cm** | Art. 39 b) 1 |
| Expuesto a la intemperie o en contacto con relleno — barras ø5/8" (No. 5) y menores | **4.0 cm** | Art. 39 b) 2 |
| No expuesto ni en contacto con tierra — losas, muros y viguetas (todo refuerzo) | **2.0 cm** | Art. 39 c) 1 |
| No expuesto — vigas y columnas, refuerzo principal | **3.5 cm** | Art. 39 c) 2 |
| No expuesto — estribos y espirales | **2.5 cm** | Art. 39 c) 3 |
| Ambientes agresivos | mayores que los anteriores según exposición | Art. 40 |
| El pañete **no** cuenta como recubrimiento | — | Art. 41 |
| Tolerancia del recubrimiento | d ≤ 20 cm: −1 cm; d > 20 cm: −1.3 cm; nunca más de −1/3 del recubrimiento mínimo; distancia libre al fondo del encofrado −0.6 cm | Tabla 9; Art. 416, 417 |

**Altura útil de losas según recubrimiento (Art. 188):**
- Barras ø3/8": refuerzo principal d = h − 2.5 cm; dirección larga d = h − 3.5 cm.
- Barras ø1/2": refuerzo principal d = h − 2.6 cm; dirección larga d = h − 3.9 cm.
- General: d = h − db1/2 − rec (principal); d = h − db2/2 − db1 − rec (dirección larga).

**Separadores (Art. 392, Tabla 8):** losas/zapatas: emparrillado inferior cada 50·db ≤ 100 cm; superior 50·db ≤ 50 cm. Muros: cada emparrillado 50·db o 50 cm; entre emparrillados 100 cm. Vigas: 100 cm (mínimo 3 planos de separadores por vano, acoplados a estribos). Soportes: 100·db ≤ 200 cm (mínimo 3 planos por tramo). Material: hormigón, mortero o plástico rígido (Art. 394); prohibida madera, residuos, ladrillo u hormigón de desecho; prohibidos metálicos si quedan vistos (Art. 396).

---

## 3. Cargas y combinaciones (Título III)

| Concepto | Valor | Cita |
|---|---|---|
| Cargas mínimas, sismo y viento | Título 1 Unidad 5 «Cargas Mínimas» del Reglamento General (transitorio: Reglamento M-001 sísmico) | Art. 46, 54, 56; Art. 7 |
| Fino de canalización en techos | 2,100 kg/m³ (espesor promedio) | Art. 49 a) |
| Tejas de barro con mortero | 125 kg/m² | Art. 49 b) |
| Impermeabilizante asfáltico / asfáltico con grava / bitúmenes líquidos y láminas | 20 / 50 / 10 kg/m² | Art. 49 c) |
| Muro no estructural sobre losa (sin análisis exacto) | carga uniforme = peso del muro / (longitud del muro × ½ dimensión mínima de la losa); si el área supera la mitad del área de la losa usar ½ del área total | Art. 50 |
| Edificios de pórticos, carga muerta uniforme mínima en losas por muros divisorios | 150 kg/m² (bloques de barro u hormigón); 100 kg/m² (materiales ligeros) | Art. 51 |
| Para vigas, columnas y zapatas | se permite peso total de muros / área total de la losa | Art. 52 |
| Carga muerta mínima de terminaciones | 100 kg/m² en pisos; 175 kg/m² en escaleras | Art. 53 |
| Carga viva | posición más desfavorable, incluyendo ausencia en tramos | Art. 55, 67 |

**Combinaciones factorizadas (Art. 57):** (1) U = 1.4D; (2) U = 1.2D + 1.6L; (3) U = 1.2D + 1.6L + 0.5(R o Lr); (4) U = 1.2D + 1.0L + 1.6(R o Lr); (5) U = 1.2D + 1.0L ± 1.6W + 0.5(R o Lr); (6) U = 1.2D ± 0.8W + 1.6(R o Lr); (7) U = 0.9D ± 1.6W; (8) U = 1.2D + 1.0L ± 1.0E; (9) U = 0.9D ± 1.0E; (10) U = 1.2D + 1.6L + 1.6H; (11) U = 1.4D + 1.4F; (12) U = 1.2D + 1.6L + 1.2F; (13) U = 0.75(1.4D + 1.4T + 1.7L); (14) U = 1.4(D + T).

**Combinaciones de servicio para esfuerzos en el terreno / fundaciones (Art. 58):** (15) 1.0D; (16) 1.0D + 1.0L; (17) 1.0D + 1.0L + 1.0(R o Lr); (18) 1.0D + 1.0L ± 1.0W + 0.5R; (19) 1.0D ± 0.8W + 1.0R; (20) 0.9D ± 1.0W; (21) 1.0D + 1.0L ± 0.714E; (22) 0.9D ± 0.714E; (23) 1.0D + 1.0H; (24) 1.0D + 1.0L + 1.0H; (25) 1.0D + 1.0F; (26) 1.0D + 1.0L + 1.0F; (27) 1.0D + 1.0T; (28) 1.0D + 1.0L + 1.0T.

**Factores Ø (Art. 70, 71):** flexión simple 0.90; flexión + tracción 0.90; flexión + compresión: zona A (εs ≥ 0.005) 0.90; zona B (0.005 ≥ εs ≥ εy): Ø = 0.65 + 0.25·(εs − εy)/(0.005 − εy) estribos (Ec. 30) / 0.70 + 0.20·(εs − εy)/(0.005 − εy) zunchadas (Ec. 31); zona C (εs ≤ εy) 0.65 estribos / 0.70 zunchadas. Cortante: **0.60 en elementos del sistema sismorresistente**, 0.75 en losas y elementos no sismorresistentes. Torsión 0.75. Aplastamiento 0.65 (ØPn = Ø·0.85·f'c·AP, Ec. 43, Art. 93). Nudos: 0.85 (Art. 283 c)). Muros método empírico: 0.70 (Art. 296).

**Análisis (Art. 63-66):** luces de cálculo centro a centro de apoyos; elementos no monolíticos: luz libre + h, ≤ distancia entre centros (Art. 64); en edificios de bloques se pueden considerar apoyos articulados (Art. 66); momentos negativos en el centro del apoyo si no es monolítico (Art. 99) y en la cara si es monolítico (Art. 100).

**Sistema sismorresistente (Art. 88-92):** en pórticos, elementos con < 5 % de la rigidez horizontal pueden considerarse no sismorresistentes (Art. 90); **en edificios de bloques las columnas no son parte del sistema de resistencia sísmica** (Art. 91); escaleras, rampas, cisternas, piscinas, elementos de techo, secundarios de entrepiso, y columnas del Art. 90/91 deben mantener su capacidad vertical bajo las derivas de diseño y cumplir solo la ductilidad mínima (Art. 92).

---

## 4. Columnas (Título VII)

### 4.1 Dimensiones mínimas

| Concepto | Valor | Cita |
|---|---|---|
| Columnas verticales y continuas hasta la fundación; sección rectangular o circular | — | Art. 224 |
| **Edificios de bloques:** dimensión mínima cuadrada/rectangular | **20 cm** | Art. 225 |
| **Edificios de bloques:** diámetro mínimo circular | **25 cm** | Art. 225 |
| Columna embebida en muro de bloques ≥ 15 cm | puede tener el ancho del muro, pero área ≥ **400 cm²** | Art. 226 |
| **Edificios de pórticos, columnas sismorresistentes:** dimensión menor | **≥ 30 cm** | Art. 227 a) |
| Relación dimensión mayor / menor | ≤ 2.5 | Art. 227 b) |
| Columna monolítica con muro de hormigón: sección efectiva | 4.0 cm por fuera del estribo/espiral | Art. 228 |
| Dimensión paralela a las barras de viga que pasan por el nudo (pórticos sismorresistentes) | ≥ 20·db de la barra mayor de la viga | Art. 279 |
| **Para omitir análisis de pandeo global** (edificios de ≤ 3 pisos incluyendo el del terreno y entrepisos ≤ 4 m, Art. 253-254): columnas centrales | dimensión paralela a las vigas ≥ hn/10 | Art. 255 a) |
| idem, columnas de borde | dimensión perpendicular al borde ≥ hn/9 | Art. 255 b) |
| idem, columnas de esquina | dimensión paralela a las vigas ≥ hn/8 | Art. 255 c) |

(hn = distancia libre vertical entre vigas, Fig. 27.)

### 4.2 Refuerzo longitudinal

| Concepto | Valor | Cita |
|---|---|---|
| **Cuantía** ρt = Ast/Ag | **0.01 ≤ ρt ≤ 0.06** | Art. 266 a) |
| Número mínimo de barras | 4 (rectangulares con estribos); 6 (circulares zunchadas) | Art. 266 b) |
| Separación máxima entre barras longitudinales | 30 cm | Art. 266 c) |
| **Diámetro mínimo de barra longitudinal** | **ø1/2" (No. 4) en edificios de bloques; ø3/4" (No. 6) en edificios de pórticos** | Art. 266 d) |
| Solapes | solo en la mitad central, fuera de la zona de nudo; ≤ 50 % de las barras por sección, alternadas en el perímetro | Art. 266 e) |
| Refuerzo en la periferia, lo más cerca de las caras que permita el recubrimiento | — | Art. 265 |
| Carga axial céntrica máxima, columnas con estribos y muros | ØPn(max) = 0.80·Ø·[0.85·f'c·(Ag − Ast) + Ast·fy], Ø = 0.65 | Art. 231 a), Ec. (106) |
| idem zunchadas | ØPn(max) = 0.85·Ø·[…], Ø = 0.70 | Art. 231 b), Ec. (107) |
| Tracción céntrica | ØPtn = Ø·Ast·fy, Ø = 0.90 | Art. 235, Ec. (109) |
| Flexión oblicua (simplificada) | Mux/(ØMnx) + Muy/(ØMny) ≤ 1 | Art. 233, Ec. (108) |
| Diagramas de interacción | Anexo 5 (aproximado), Anexo 6 y 7 (adimensionales; en el PDF son gráficos, no legibles en el texto) | Art. 232, 234 |
| **Columna fuerte–viga débil** (pórticos sismorresistentes) | ΣMc ≥ (6/5)·ΣMg en cada nudo, en ambas direcciones, con armaduras reales y Pu que dé el menor ØMn | Art. 267-270, Ec. (121) |

### 4.3 Esbeltez

| Concepto | Valor | Cita |
|---|---|---|
| Radio de giro | r = 0.30·h (rectangular); 0.25·d (circular) | Art. 238 |
| Longitud no arriostrada lu | distancia libre entre losas/vigas | Art. 239 |
| Esbeltez máxima | k·lu/r ≤ 100 (salvo análisis del Art. 236) | Art. 241 |
| Índice de estabilidad | Q = ΣPu·Δo/(VuH·le); Q ≤ 0.05 indesplazable, Q > 0.05 desplazable | Art. 244, 245, Ec. (110) |
| Edificios de bloques | se consideran indesplazables | Art. 246 |
| Edificios de pórticos | desplazables salvo demostrar Q < 0.05 | Art. 247 |
| Ignorar esbeltez local (indesplazable) | k·lu/r ≤ 34 − 12·(M1/M2) ≤ 40 (Ec. 111); compresión céntrica: k·lu/r ≤ 34 (Ec. 112); k = 1 | Art. 248-250 |
| Amplificación local | Mc = δns·M2; δns = Cm/(1 − Pu/(0.75·Pc)); Cm = 0.6 + 0.4·(M1/M2) ≥ 0.4; Pc = π²·(0.25·Ec·Ig)/(k·lu)²; M2,min = Pu·(1.5 + 0.03·h) [cm] | Art. 251, Ec. (113)-(117) |
| Ignorar pandeo global (desplazable) | k·lu/r ≤ 22 | Art. 252, Ec. (118) |
| Edificios ≤ 3 pisos y entrepisos ≤ 4 m con columnas ≥ Art. 255 | no requieren análisis de pandeo global | Art. 253, 254 |

### 4.4 Refuerzo transversal (estribos)

| Concepto | Valor | Cita |
|---|---|---|
| **Diámetro mínimo de estribo** | **ø3/8" (No. 3)**; en edificios de bloques, columnas no sismorresistentes: se permite **ø1/4" (No. 2)** | Art. 273 a) |
| Forma | estribos cerrados con ganchos de 135° (Art. 32c); se permiten grapas (Art. 32d) del mismo ø y separación, extremos alternados | Art. 273 b) |
| Soporte lateral de barras | esquinas y barras alternas sujetas por esquina de estribo o grapa; separación horizontal entre patas ≤ 30 cm y ≤ dimensión menor; ninguna barra a más de 15 cm de una soportada | Art. 273 c) |
| **Zona de nudo λo** (ambos extremos de la columna) | λo ≥ máx(dimensión mayor de la columna; 1/6 de la longitud libre; **50 cm**) | Art. 274 a), b), c) |
| **Separación de estribos en zona de nudo** | ≤ mín(1/4 de la dimensión menor; 10·ø estribo; **10 cm**) | Art. 275 a) |
| Primer estribo | ≤ 5 cm de la cara del nudo | Art. 275 b) |
| Dentro del nudo viga-columna | continuar estribos con s ≤ 15·ø estribo y ≤ 15 cm | Art. 275 c) |
| Columna que termina en zapata/platea | confinamiento se extiende ≥ 30 cm dentro de la zapata o hasta la camada inferior de la fundación | Art. 275 d) |
| **Área de confinamiento en zona de nudo (sismorresistentes)** | ash = 30·hc·(f'c/fys)·(Ag/Ach − 1) (Ec. 124) y ash = 9·hc·f'c/fys (Ec. 125) [cm²/m, perpendicular a hc] | Art. 276 |
| **Zona central, columnas NO sismorresistentes** | s ≤ 15·ø estribo y ≤ **15 cm** | Art. 277 a) |
| **Zona central, columnas sismorresistentes** | s ≤ mín(6·ø barra longitudinal menor; ½ dimensión menor; **15 cm**) | Art. 277 b) |
| Columnas zunchadas: espiral | ø ≥ 3/8"; paso 2.5 a 8 cm; anclaje 1.5 vueltas; ρs ≥ 0.45·(Ag/Ac − 1)·f'c/fys (Ec. 122); sísmico en zona de nudo ρs ≥ 0.12·f'c/fys (Ec. 123) | Art. 272 |
| Conductos embebidos en columna | ≤ 4 % del área de la sección | Art. 446 |

### 4.5 Cortante en columnas

| Concepto | Valor | Cita |
|---|---|---|
| Vu de diseño, bloques y no sismorresistentes | el de cargas factorizadas a distancia d de la cara del apoyo | Art. 256 |
| Sismorresistentes | Ve = (Mpr-c1 + Mpr-c2)/hn (Ec. 119), con fypr = 1.25·fy y Ø = 1.0; no menor que el cortante del análisis; no necesita exceder el de Mpr de las vigas | Art. 257-261 |
| Vc = 0 en zona λo | si cortante sísmico > ½ Ve y Pu de tracción o compresión < f'c·Ag/20 | Art. 262 |
| Diseño | igual que vigas (Art. 131-137) con Vu = Ve | Art. 263 |
| Cortante biaxial | (Vux/ØVnx)² + (Vuy/ØVny)² ≤ 1 | Art. 264, Ec. (120) |

### 4.6 Nudos de pórticos sismorresistentes (Cap. VII)

| Concepto | Valor | Cita |
|---|---|---|
| Confinamiento dentro del nudo | igual al Art. 276, salvo nudo confinado por vigas en 4 caras (ancho ≥ 3/4 del ancho de columna): la mitad, con s ≤ 15 cm | Art. 280, 281, 284 |
| Viga más ancha que la columna | estribos de confinamiento en la viga según Art. 138-142 | Art. 282 |
| Cortante en el nudo | Vu = fypr·(As + A's)viga − ΔVe columna (Ec. 126); un lado: Vu ≥ fypr·As − ΔVe y ≥ fypr·A's − ΔVe | Art. 283 a), b) |
| Resistencia del nudo (Ø = 0.85) | 4 caras confinadas: ØVn = Ø·5.3·√f'c·AJ (Ec. 129); 3 caras u opuestas: Ø·4.0·√f'c·AJ (Ec. 130); otros: Ø·3.2·√f'c·AJ (Ec. 131) | Art. 283 c) |
| Desarrollo con gancho 90° dentro del nudo | ldh ≥ máx(8·db; 15 cm; fy·db/(17.2·√f'c) (Ec. 132)); gancho dentro del núcleo confinado | Art. 285 a), b) |
| Barras rectas en nudo | 2.5·ldh si ≤ 30 cm de hormigón fresco debajo; 3.5·ldh si > 30 cm; tramo fuera del núcleo confinado ×1.6 | Art. 285 c), d) |

---

## 5. Vigas (Título V)

### 5.1 Dimensiones mínimas

| Concepto | Valor | Cita |
|---|---|---|
| **Edificios de bloques:** altura h | ≥ Tabla 5 (deformaciones) y ≥ **3 × espesor de la losa** si apoya losa calculada con el método simplificado en dos direcciones | Art. 94 a) 1, 2; Art. 175 |
| **Edificios de bloques:** ancho b | ≥ espesor de los muros de carga del piso | Art. 94 b) |
| Apoyo de viga/dintel en muro en su plano | longitud de apoyo la ≥ **40 cm**; luz de cálculo hasta el centro del apoyo | Art. 95 |
| Apoyo en muro que no está en su plano | dado de apoyo ≥ **60 cm** de largo, ancho = espesor del muro, altura = h de la viga; cuantía mínima arriba y abajo | Art. 96; Art. 113 |
| **Edificios de pórticos, vigas sismorresistentes:** ancho bw | **≥ 25 cm** | Art. 97 a) |
| idem: altura h | ≥ Tabla 5 y **< 1/4 de la luz libre** | Art. 97 b), c) |
| idem: bw | > 0.3·h | Art. 97 d) |
| idem: bw | ≤ ancho de columna + 1.5·h (3/4·h a cada lado) | Art. 97 e) |
| Distancia entre apoyos laterales del borde comprimido (vigas invertidas) | ≤ 50 × dimensión menor del lado comprimido | Art. 98 |
| Dinteles/vigas cortas con peralte > 1/4 de la luz libre (bloques) | cuantía horizontal mínima de muros (Título VIII Cap. VII Secc. 2) y **2ø1/2" corridas arriba y abajo** | Art. 114 |

**Tabla 5 — Altura total mínima h de vigas y losas nervadas** (Art. 86; l = luz de cálculo)

| Tipo de apoyo | Vigas de entrepiso | Vigas de techo |
|---|---|---|
| Simplemente apoyado | l/11 | l/16 |
| Un extremo continuo | l/12 | l/18.5 |
| Ambos extremos continuos | l/14 | l/21 |
| Voladizo | l/5 | l/8 |

Si fy ≠ 4200 kg/cm², multiplicar hmin por (0.4 + fy/7000). Peraltes menores solo con cálculo de deflexiones según ACI 318 §9.5 y Tabla 9.5(b) (Art. 87).

### 5.2 Flexión

| Concepto | Valor | Cita |
|---|---|---|
| Momento resistente | ØMn = Ø·As·fy·(d − a/2), a = As·fy/(0.85·f'c·b), Ø = 0.90 | Art. 101, Ec. (44) |
| Método simplificado (a = 0.30·d) | ØMn = Ø·0.85·As·fy·d (Ec. 45); As = Mu/(0.85·Ø·fy·d) (Ec. 52) | Art. 102, 104 |
| Momento reducido | mr = Mu/(f'c·b·d²) (Ec. 46); ka = 1 − √(1 − mr/(0.425·Ø)) (Ec. 47); a = ka·d; ω = 0.85·ka (Ec. 49); ρ = ω·f'c/fy (Ec. 50); As = ρ·b·d (Ec. 51) | Art. 103 |
| **Cuantía máxima** | ρ ≤ ρmax de Tabla 6 (equivale a εs = 0.005); si se excede, aumentar la sección | Art. 105 |
| Vigas sismorresistentes | también ρ < 0.025 | Art. 106; Art. 126 b) |
| **Cuantía mínima** | Tabla 7; Asmin = ρmin·bw·d (Ec. 58) | Art. 107, 110, 111 |
| Voladizos T o continuas con losa traccionada | Asmin = menor de 2·ρmin·bw·d (59a) y ρmin·bf·d (59b) | Art. 112 |
| Ancho efectivo viga T interior | ≤ l/4; ≤ 16·hf + bw; ≤ (X1 + X2)/2 + bw | Art. 108 1 |
| Ancho efectivo viga T exterior | ≤ l/12 + bw; ≤ 6·hf + bw; ≤ X2/2 + bw | Art. 108 2 |
| Viga T con a > hf | Mu1 = Ø·0.85·f'c·hf·(bf − b)·(d − hf/2) (Ec. 53); As1 = Mu1/(Ø·fy·(d − hf/2)) (Ec. 54); Mu2 = Mu − Mu1; As = As1 + As2; ρ = As/(bf·d) | Art. 109 |

**Tabla 6 — Momento reducido máximo mr max y cuantía máxima ρmax** (Art. 105)

| f'c [kg/cm²] | ka max | mr max | ω max | ρmax (fy 2800, Gr 40) | ρmax (fy 4200, Gr 60) |
|---|---|---|---|---|---|
| 180 | 0.319 | 0.205 | 0.271 | 0.0174 | 0.0116 |
| 210 | 0.319 | 0.205 | 0.271 | 0.0203 | 0.0135 |
| 240 | 0.319 | 0.205 | 0.271 | 0.0232 | 0.0155 |
| 280 | 0.319 | 0.205 | 0.271 | 0.0271 | 0.0181 |
| 350 | 0.300 | 0.195 | 0.255 | 0.0319 | 0.0213 |
| 420 | 0.281 | 0.185 | 0.239 | 0.0359 | 0.0239 |

**Tabla 7 — Cuantía mínima ρmin en vigas** (Art. 110; idéntica a Tabla B1 del Anexo 3, deducida de ρmin ≈ 0.6·√f'c/fy con h/d ≈ 1.15)

| f'c [kg/cm²] | fy 2800 (Gr 40) | fy 4200 (Gr 60) |
|---|---|---|
| 180 | 0.0029 | 0.0019 |
| 210 | 0.0031 | 0.0021 |
| 240 | 0.0033 | 0.0022 |
| 280 | 0.0036 | 0.0024 |
| 350 | 0.0040 | 0.0027 |
| 420 | 0.0044 | 0.0029 |

### 5.3 Detalles del refuerzo longitudinal

| Concepto | Valor | Cita |
|---|---|---|
| **Distancia libre entre barras paralelas** | ≥ db, ≥ 2.5 cm y ≥ 1.33 × tamaño del agregado | Art. 115 |
| Idem entre empalmes y otras barras | igual | Art. 116 |
| Camadas | barras superiores directamente sobre las inferiores; separación libre entre camadas ≥ 2.5 cm | Art. 117 |
| (Cap. construcción) distancia libre entre barras aisladas | ≥ 2 cm, ≥ ø mayor, ≥ 1.25 × agregado máximo | Art. 402 |
| **Número máximo de barras por camada con estribos ø3/8"** | Vigas de 15 cm: texto extraído «3 ø3/8" … ø1" o menores» (ilegible: se lee 3 barras de ø1" o menores); vigas de 20 cm: 4 ø1/2" o menores; «ø1" o menores» (cantidad perdida en la extracción) | Art. 118 a), b) — tabla rota |
| **Número máximo de barras por camada con estribos ø1/2"** | vigas de 15 cm: 2 ø3/4" o menores; vigas de 20 cm: 4 ø1/2" o menores, o 3 ø1" o menores | Art. 119 a), b) |
| Otros casos | calcular con recubrimiento (Art. 39), ø estribo, separación mínima (Art. 115) y ø barras | Art. 120 |
| **Mínimo de barras** | al menos **2 arriba y 2 abajo** en cualquier sección | Art. 121 |
| Anclaje de refuerzo positivo | en el nudo o vano adyacente con ganchos estándar (Art. 32) | Art. 122 |
| Corte de refuerzo positivo en apoyos interiores de vigas continuas | hasta ½ del refuerzo, a ≤ 1/8 de la luz libre desde la cara del apoyo | Art. 123 |
| Extremos de todas las vigas | positivos y negativos hasta la cara exterior (menos recubrimiento) con gancho 90° o 180° | Art. 124 |
| **Vigas con h > 40 cm** | barras longitudinales ø3/8" en ambas caras, sin dejar más de 30 cm verticales sin barra | Art. 125 |
| **Sismorresistentes:** ρ+ y ρ− | ≥ Tabla 7 y < 0.025 | Art. 126 a), b) |
| Sismorresistentes: As+ en la cara del nudo | ≥ ½ del As− en la misma sección | Art. 126 c) |
| Sismorresistentes: As+ o As− en cualquier sección | ≥ ¼ del As− máximo en los nudos | Art. 126 d) |
| Vigas con d > 90 cm | refuerzo de piel en d/2 desde la armadura traccionada; ssk ≤ 1000·Ab/(d − 76) (Ec. 60, reconstruida), ≤ d/6, ≤ 30 cm | Art. 126 e) |
| Juntas de construcción en vigas/losas | en el tercio central de la luz; nunca al nivel del refuerzo longitudinal | Art. 440, 442 |
| Tuberías que atraviesan vigas | ø exterior ≤ h/3 (horizontal) o ≤ b/3 (vertical); entre l/4 y l/3 de la cara del apoyo; en el tercio central de h o de b; separación ≥ 3 ø; no cortar ni doblar armaduras | Art. 448 |

### 5.4 Cortante en vigas

| Concepto | Valor | Cita |
|---|---|---|
| Vu de diseño (bloques y no sismorresistentes) | cargas factorizadas a distancia d de la cara del apoyo | Art. 127 |
| Sismorresistentes | Ve = Vu (gravedad factorizada) + ΔVe, ΔVe = (Mpr1 + Mpr2)/ln (Ec. 61-64), Mpr con fypr = 1.25·fy y Ø = 1.0 | Art. 128, 129 |
| Vc = 0 en zonas de confinamiento | si cortante sísmico > ½ Ve y axial de tracción o compresión < Ag·f'c/20 | Art. 130 |
| Ecuación básica | Vu ≤ ØVn = Ø·(Vc + Vs); Ø = 0.60 (sismorresistente) o 0.75 | Art. 131, Ec. (65), (66) |
| **Cortante máximo** | Vn ≤ 2.65·√f'c·bw·d (Ec. 67); si se excede aumentar sección o f'c | Art. 132 |
| Vc | 0.53·√f'c·bw·d | Art. 133, Ec. (68) |
| Vs | Av·fys·d/s | Art. 134, Ec. (69) |
| Armadura requerida | Vsd = Vu/Ø − Vc (Ec. 70); av = 100·Vsd/(fys·d) [cm²/m] (Ec. 71) | Art. 136 |
| **Cuantía mínima de estribos** | Vu < ØVc/2: no se requiere; ØVc/2 < Vu < ØVc: av min = 350·bw/fy [cm²/m] (Ec. 72) | Art. 137 a), b) |
| **Separación máxima de estribos** | Vs < 2·Vc: smax = d/2 ≤ 60 cm (Ec. 73); Vs ≥ 2·Vc: smax = d/4 ≤ 30 cm (Ec. 74) | Art. 137 |
| **Sismorresistentes:** forma | estribos cerrados con ganchos de 135° en ambos extremos | Art. 138 a) |
| **Zona de confinamiento** | estribos ≥ ø3/8" en una longitud **2·h** desde la cara del apoyo, ambos extremos, y 2·h a cada lado de posibles rótulas | Art. 138 b) |
| Primer estribo | ≤ 5 cm de la cara del apoyo | Art. 139 |
| **Separación en zona de confinamiento** | ≤ d/4 y ≤ **12 cm** | Art. 140 |
| Soporte lateral | barras de esquina y las que estén a > 15 cm libres de ellas, sujetas por esquina de estribo; ninguna barra a > 15 cm de una soportada | Art. 141 |
| Fuera de la zona de confinamiento | s ≤ d/2; estribos ≥ ø3/8" con ganchos sísmicos de 135° | Art. 142 |

### 5.5 Torsión (Cap. VII)

| Concepto | Valor | Cita |
|---|---|---|
| Se desprecia si | Tu < Ø·0.265·√f'c·(Acp²/pcp), Ø = 0.75 | Art. 143, Ec. (75) |
| Losa colaborante en Acp | a cada lado: altura de la viga bajo la losa, ≤ 4·h losa | Art. 144 |
| Torsión secundaria (redistribución) | Tu = Ø·1.06·√f'c·(Acp²/pcp) | Art. 145 b), Ec. (76) |
| Sección crítica | a d de la cara del apoyo | Art. 145 c) |
| Límite de la sección | √[(Vu/(bw·d))² + (Tu·ph/(1.7·Aoh²))²] ≤ Ø·(Vc/(bw·d) + 2.12·√f'c) | Art. 146, Ec. (77) |
| Resistencia | Tu ≤ Ø·Tn, Tn = Ts (el hormigón no aporta), Ø = 0.75 | Art. 147 |
| Estribos | At/s = Tu/(1.7·Ø·Aoh·fyv) (Ec. 80); at = 100·At/s (Ec. 81); combinada av+t = av + 2·at (Ec. 83) | Art. 149, 152 |
| Longitudinal | Al = at·ph·fyv/(100·fyl) (Ec. 82) | Art. 150 |
| Mínimos | av+t = 20·√f'c·bw/fyv ≥ 350·bw/fyv (Ec. 84); Al,min = 1.33·√f'c·Acp/fyl − at·ph·fyv/(100·fyl), at ≥ 175·bw/fyv (Ec. 85) | Art. 156, 157 |
| Separación estribos de torsión | ≤ ph/8 y ≤ 30 cm; gancho 135° | Art. 154, 158 |
| Barras longitudinales de torsión | separación ≤ 30 cm, una en cada esquina, ø ≥ s/24 y ≥ ø3/8" | Art. 159 |
| Prolongación | ≥ (bw + d) más allá del punto teórico | Art. 160 |

---

## 6. Losas (Título IV Cap. VI y Título VI)

### 6.1 Espesores mínimos

**Tabla 4 — Espesor mínimo h de losas macizas armadas en una dirección** (Art. 84; l = luz centro a centro)

| Tipo de apoyo | Losas de entrepiso | Losas de techo |
|---|---|---|
| Simplemente apoyado | l/14 | l/20 |
| Un borde continuo | l/16 | l/24 |
| Ambos bordes continuos | l/19 | l/28 |
| Voladizo | l/7 | l/10 |

Si fy ≠ 4200 kg/cm², multiplicar hmin por (0.4 + fy/7000).

**Losas en dos direcciones apoyadas en vigas o muros de bloques en todos sus bordes (Art. 85):**
- hmin = **0.12 m** si ln > 3.00 m; **0.10 m** si ln ≤ 3.00 m;
- y hmin ≥ ln/(30 + 3·β) (Ec. 42, reconstruida a partir de los tokens «β 3 30 h n min · + = l»), con ln = luz libre en la dirección larga [m] y β = luz libre mayor / luz libre menor.

**Losas nervadas:** altura mínima según Tabla 5 (vigas) (Art. 86, título de la Tabla 5). Peraltes menores requieren cálculo de deflexiones (Art. 87; Art. 168).

**Losas nervadas — geometría (Art. 165):**

| Concepto | Valor | Cita |
|---|---|---|
| Ancho mínimo del nervio | 10 cm; altura libre del nervio ≤ 3.5 × espesor mínimo del nervio | Art. 165 a) |
| Separación libre entre nervios | ≤ 90 cm | Art. 165 b) |
| Espesor de la losa superior | ≥ 1/12 de la distancia libre entre nervios y ≥ **5 cm** | Art. 165 c) |
| Con moldes permanentes de hormigón | porción vaciada en sitio ≥ 1/12 de la luz libre entre nervios y ≥ 4 cm | Art. 165 d) |
| Nervios transversales de repartición (una dirección) | separación ≤ 10 × espesor total y ≤ 4.00 m; se diseñan para pasar la carga total de un nervio a los adyacentes | Art. 165 e); Art. 171 a) |
| Tuberías embebidas | espesor de losa ≥ ø exterior + 2.5 cm | Art. 165 f) |
| Nervios como vigas aisladas | si separación > 90 cm o menos de 4 nervios en la dirección | Art. 166 |
| Refuerzo mínimo en losas nervadas (superior e inferior) | ≥ retracción y temperatura en ambas direcciones | Art. 210 Párrafo 1 |
| Entrepisos Hollow Core o «Doble T» pretensados | **no** son losas nervadas según este reglamento | Art. 10 (51) |

### 6.2 Clasificación y análisis

| Concepto | Valor | Cita |
|---|---|---|
| Losa en una dirección | dos bordes libres opuestos; o rectangular con 4 apoyos y luz larga/luz corta > 2.0; o nervada en una dirección | Art. 164 |
| Luz de cálculo | centro a centro si apoya en muros de bloques (no monolítica); luz libre si monolítica con vigas o muros de hormigón | Art. 167 |
| Análisis aproximado una dirección (≥ 2 luces; luces adyacentes difieren ≤ 20 %; carga uniforme; L ≤ 3·D; prismáticos) | M+ ext = qu·l²/11 (86); M+ int = qu·l²/16 (87); M− apoyo interior 2 luces = qu·l²/9 (88); M− apoyos interiores > 2 luces = qu·l²/10 (89); M− apoyos interiores con luces < 3.50 m = qu·l²/12 (90); V cara exterior del 1er apoyo interior = 1.15·qu·l/2 (91); otros V = qu·l/2 (92); luces mayores de los vanos adyacentes para M− | Art. 172, 173 |
| Método simplificado dos direcciones: limitación | carga viva ≤ 2/3 de la carga total (sin factorizar); apoyos lineales rígidos (muros o vigas con peralte > 3·h losa) | Art. 174, 175 |
| Momentos de vano | Mfx = q·Lx²/Fx; Mfy = q·Ly²/Fy (Ec. 92-93), coeficientes Tablas C.1-C.12 (Anexo 4) | Art. 177, 178 |
| Momentos de empotramiento | MSOx = q·Lx²/Sx; MSOy = q·Ly²/Sy (Ec. 94-95) | Art. 179 |
| Momento de diseño en apoyo | Lmax ≤ 5·Lmin: MS = (MSO1 + MSO2)/2 ≥ 0.75·máx MSO (96); Lmax > 5·Lmin: MS = máx MSO (97) | Art. 180 |
| Vuelo empotrado en borde | empotra la losa adyacente si su momento de peso propio > ½ del de la losa; de todas formas el momento de diseño del borde es el de empotramiento del vuelo | Art. 181 |
| Nudos de tres lados | momento ≥ empotramiento perfecto si el muro perpendicular cae en el tercio medio | Art. 182 |
| Tramos cortos junto a largos (Lmax > 3·Lmin) | prolongar el negativo de la losa grande por toda la pequeña | Art. 184 |
| Diseño de armadura | franja b = 1.00 m, Art. 103 o simplificado Art. 104 | Art. 186, 187 |
| Cortante en losas | Vu en la cara del apoyo; ØVc = Ø·0.53·√f'c·b·d ≥ Vu, Ø = 0.75 (Ec. 98-99); si no cumple, cambiar espesor o ir a ACI 318 | Art. 192-194 |
| Reacciones sobre apoyos (Método 1) | apoyo corto Ws = q·lc/3 (100); apoyo largo WL = (q·lc/3)·(3 − (lc/ll)²)/2 (101, reconstruida) | Art. 221 |
| Reacciones (Método 2, recomendado para columnas y zapatas) | Ws = q·lc/6 (102); Ps = q·lc²/12 (103); WL y PL Ec. (104)-(105) **ilegibles en la extracción** | Art. 222, 223 |

### 6.3 Armaduras de losas

| Concepto | Valor | Cita |
|---|---|---|
| **Cuantía máxima** | ρ ≤ ρmax Tabla 6 | Art. 189 |
| **Separación máxima refuerzo principal** | ≤ 3·h y ≤ **30 cm** | Art. 190 |
| **Cuantía mínima refuerzo principal** (ρt = Ast/(b·h)) | ≥ retracción y temperatura (Art. 207) | Art. 191 |
| **Retracción y temperatura (ρt)** | **0.0020** con fy 2800 (Gr 40); **0.0018** con fy 4200 (Gr 60) o malla | Art. 207 a), b) |
| Separación máxima retracción y temperatura | ≤ 4·h y ≤ **35 cm** | Art. 206 |
| Ubicación retracción/temperatura | perpendicular al principal; encima del positivo en vanos, debajo del negativo en apoyos | Art. 205 |
| Refuerzo positivo | paralelo a la luz corta (una dirección) / ambas (dos direcciones); lo más bajo que permita el recubrimiento; en dos direcciones la camada inferior en la dirección del mayor M+ (la corta) | Art. 195 |
| **Empalmes del refuerzo positivo** | solo dentro de l/4 desde la cara del apoyo; ≤ 50 % de barras por sección; solape 50·db | Art. 196 |
| **Camellas (bastones doblados)** | ½ de las barras se dobla a l/5 (paños exteriores) o l/4 (interiores) desde la cara del apoyo, y se prolongan hasta l/3 de la losa adyacente; sobre apoyos, en ancho l/4 a cada lado, refuerzo paralelo al apoyo bajo las camellas ≥ retracción y temperatura | Art. 197, 209 |
| Anclaje en bordes | ganchos de 180° (Art. 32), inclinados si el espesor no permite verticales | Art. 198, 210, 213 |
| Anclaje en apoyos interiores | barras no camelladas ancladas en la losa adyacente (50·db / 25·db) | Art. 199 |
| Refuerzo negativo | perpendicular a los apoyos, lo más alto posible; prolongar ≥ l/3 de cada losa adyacente; las camellas cuentan como negativo | Art. 201 |
| Barras adicionales sobre apoyos | si las camellas no bastan; prolongar ≥ l/3; separación ≤ 50 cm | Art. 202 |
| **Empalmes del refuerzo negativo** | **no se permiten** | Art. 203 |
| Empalmes de retracción y temperatura | en cualquier punto, ≤ 50 % por sección | Art. 208 |
| **Voladizos:** principal | ≥ Mu de empotramiento, perpendicular al apoyo, arriba; prolongar en la losa adyacente hasta M = 0 y ≥ 1.5 × longitud del vuelo | Art. 211, 212 |
| Voladizos: refuerzo paralelo al borde libre (arriba, bajo el principal) | ≥ retracción y temperatura | Art. 214 |
| Voladizos: cara inferior | perpendicular al apoyo ≥ 50 % del principal superior y ≥ retracción/temperatura (inversión sísmica); encima, paralelo al borde ≥ retracción/temperatura | Art. 215 |
| Vuelos en esquina en dos direcciones | doble de la armadura requerida en franjas del ancho del vuelo (Fig. 22) | Art. 216 |
| Malla electrosoldada curvada como refuerzo + y − | solo en una dirección con luces libres ≤ 3.00 m, continua sobre apoyos interiores | Art. 217 |
| Número máximo de camadas por cara | 2 | Art. 218 |
| Juntas de construcción en losas | tercio central de la luz | Art. 440 |
| Tuberías embebidas en losas | ø exterior ≤ h/3; separación ≥ 3 ø; entre refuerzo superior e inferior; refuerzo perpendicular ≥ 0.002 × área de hormigón | Art. 447 |

---

## 7. Cimentaciones (Título IX)

### 7.1 Generales y esfuerzos en el terreno

| Concepto | Valor | Cita |
|---|---|---|
| Alcance | solo fundaciones superficiales directas; pilotes → ACI | Art. 326 |
| Verificación del terreno | combinaciones de servicio (Art. 58) incluyendo peso propio de la zapata y relleno | Art. 328, 329 |
| Diseño del hormigón | combinaciones factorizadas (Art. 57), sin peso propio de la zapata ni cargas sobre ella (salvo Art. 342) | Art. 330, 331 |
| Zapatas sobre superficies horizontales | siempre | Art. 333 |
| qa | según Reglamento de Geotecnia | Art. 334 |
| Cargas de corta duración (viento, sismo) | qa puede aumentarse **1/3** | Art. 335 |
| Distribución de presiones | lineal (zapata rígida, suelo elástico) | Art. 336 |
| Estabilidad con cargas permanentes | resultante dentro del núcleo, toda el área comprimida | Art. 338 |
| Con cargas no permanentes | ≥ 50 % del área comprimida; rectangulares: (Xe/bx)² + (Ye/by)² = 1/9 (Ec. 147) delimita la zona admisible | Art. 339 |

### 7.2 Zapatas aisladas de columnas

| Concepto | Valor | Cita |
|---|---|---|
| **Profundidad mínima de fundación** | ≥ **30 cm** bajo el nivel superior del estrato competente (salvo estudio de suelos) | Art. 337 a) |
| **Dimensión mínima en planta** | **1.00 m** | Art. 337 b) |
| **Espesor mínimo** | **30 cm**; recubrimiento camada inferior **7.5 cm** | Art. 337 c) |
| Columnas con flexión | espesor suficiente para anclar las barras traccionadas de la columna con gancho 90° (25·db, Art. 33b) | Art. 337 d) |
| Zapatas adyacentes en suelos granulares | línea entre bordes inferiores ≤ 30° con la horizontal | Art. 337 e) |
| Columnas circulares | tratar como cuadradas de igual área | Art. 337 f) |
| Sección crítica de momento | cara de la columna o pedestal; columnas metálicas: punto medio entre cara y borde de la placa | Art. 340 |
| Armadura superior | si el eje neutro cae dentro del área de contacto, armar arriba en ambas direcciones para el peso propio y cargas sobre ella como voladizo | Art. 342 |
| Cálculo | por dirección con su d, Art. 103 o 104 | Art. 343 |
| **Cuantía mínima** (ρt = Ast/(b·h), cada dirección) | ≥ retracción y temperatura: **0.0020 (Gr 40) / 0.0018 (Gr 60)** | Art. 344; Art. 207 |
| Cuantía máxima | ρmax Tabla 6; si no, aumentar espesor | Art. 345 |
| Terminación de barras | **ganchos estándar de 90°** en todas (inferior y superior) | Art. 346 |
| Distribución | uniforme en cuadradas; rectangulares: dirección larga uniforme; dirección corta: Asfc = 2·Astot/(βz + 1) en franja central de ancho = lado corto (Ec. 148), resto fuera | Art. 347, 348 |
| **Separación máxima** | **30 cm** | Art. 349 |
| Cortante como viga | sección crítica a d de la cara; Vu ≤ ØVc, Ø = 0.75, Vc = 0.53·√f'c·b·d (Ec. 149); si no, aumentar espesor | Art. 350-352 |
| Punzonado | sección crítica a d/2; Ø = 0.75; Vc = menor de (0.53 + 1.06/βc)·√f'c·bo·dp (150); (αs·dp/bo + 0.53)·√f'c·bo·dp (151); 1.06·√f'c·bo·dp (152); αs = 10.6 interior, 8.0 borde, 5.3 esquina | Art. 353-355 |
| Confinamiento de la columna dentro de la zapata | ≥ 30 cm o hasta la camada inferior | Art. 275 d) |
| Slump en fundaciones | 2.5 a 7.5 cm | Tabla 10 |

### 7.3 Zapatas de muros

| Concepto | Valor | Cita |
|---|---|---|
| **Profundidad mínima** | ≥ **25 cm** bajo el estrato competente | Art. 356 a) |
| **Ancho mínimo** | ≥ **3 × espesor del muro** | Art. 356 b) |
| **Espesor mínimo** | **25 cm**; recubrimiento inferior 7.5 cm | Art. 356 c) |
| Muros con flexión en su plano | espesor para anclar con gancho 90° (Art. 33b) | Art. 356 d) |
| Sección crítica de momento | cara del muro (hormigón) o mitad entre centro y cara (bloques) | Art. 357 |
| Momento | resultante de presiones desde la sección crítica al borde, por metro | Art. 358 |
| Armadura superior | si el eje neutro está dentro de la zapata: igual cantidad y espaciamiento que la inferior, ambas direcciones | Art. 359 |
| Cuantía mínima | ≥ retracción y temperatura (Art. 207) y nunca menor que la de la **Fig. 45 (figura no legible en el texto)** | Art. 360 |
| Cuantía máxima | Tabla 6 | Art. 361 |
| Ganchos | estándar (Art. 32) en todas las barras | Art. 362 |
| Cortante | sección crítica en la cara del muro; Ø = 0.75; Vc = 0.53·√f'c·d·100 [por metro] (Ec. 153) | Art. 363-365 |
| f'c permitido en zapatas de muros de bloques | 180 kg/cm² (Tabla 3), con fy ≤ 2800 (Art. 44) | Tabla 3; Art. 44 |

### 7.4 Zapatas combinadas y plateas

| Concepto | Valor | Cita |
|---|---|---|
| Diseño para cargas factorizadas y reacciones inducidas | — | Art. 366 |
| Se puede usar el método de losas del Título VI (armado invertido) | — | Art. 367 |
| Vigas de platea que llegan a elementos sismorresistentes | mismos requisitos que vigas sismorresistentes | Art. 369 |

### 7.5 Vigas de arrostramiento (vigas de amarre de fundación)

| Concepto | Valor | Cita |
|---|---|---|
| Definición | bajo el nivel del terreno, sobre las zapatas, amarran todas las columnas y muros | Art. 10 (80) |
| **Obligatorias**: todos los elementos de cimentación se amarran con vigas de arrostramiento (función sísmica «c») | — | Art. 371 |
| Funciones | a) uniformar asentamientos; b) unir zapatas combinadas/excéntricas; c) diafragma sísmico en la base | Art. 370 |
| Asentamientos diferenciales (alternativa) | Mu = Pu·l/160 (154); Vu = Pu/80 (155); Pu = carga factorizada del elemento más cargado, l = distancia entre centros [cm] | Art. 373 |
| **Fuerza axial sísmica (tensor)** | Pur = 0.25·Aa·Pu, en tracción y compresión | Art. 374, Ec. (156) |
| Diseño | como viga (Título V Cap. II y VI) y columna (Título VII Cap. II) | Art. 375 |
| **Dimensión menor** | ≥ **l/20**, sin necesidad de exceder **50 cm** | Art. 376 |
| Refuerzo longitudinal | continuo, anclado con ganchos estándar en la columna o muro exterior del vano final | Art. 377 a) |
| Refuerzo transversal | según Art. 138 (estribos cerrados ø ≥ 3/8" con ganchos 135°; confinamiento 2·h en extremos, s ≤ d/4 y ≤ 12 cm; primer estribo ≤ 5 cm; resto ≤ d/2) | Art. 377 b) |

---

## 8. Muros de hormigón armado (Título VIII)

| Concepto | Valor | Cita |
|---|---|---|
| Alineados verticalmente y continuos hasta la fundación; al cambiar espesor, el c.g. superior dentro del tercio central del inferior | — | Art. 287 |
| Longitud efectiva bajo carga concentrada | ≤ ancho de apoyo + 4·t; ≤ distancia entre cargas | Art. 288 |
| Amarre a losas, columnas, otros muros y zapatas | obligatorio | Art. 290 |
| **Espesor mínimo de muros de carga** | ≥ **15 cm** y ≥ **lv/20** (lv = distancia libre vertical entre soportes) | Art. 291 a), b) |
| Método empírico: espesor | ≥ 1/25 del menor entre lv y lw | Art. 297 |
| Método empírico (resultante en el tercio central de lw y de t) | ØPnw = 0.55·Ø·f'c·Ag·[1 − (k·lv/(32·t))²], Ø = 0.70; k = 0.8 (arriostrado y restringido al giro), 1.0 (libre de girar), 2.0 (no arriostrado) | Art. 295, 296, Ec. (133) |
| Otros casos | como columnas (interacción Anexo 5) | Art. 293, 294 |
| **Camadas de refuerzo** | 2 camadas si t > 25 cm, o ρv > 0.01, o Vu > ØVc | Art. 312 |
| **Cuantía mínima vertical ρv** | **0.0025** | Art. 313 |
| Cuantía máxima vertical | 0.06 | Art. 314 |
| ρv > 0.01 | encerrar con estribos como columnas (Art. 273-277) | Art. 315 |
| **Separación máxima vertical y horizontal** | ≤ 3·t y ≤ **30 cm** | Art. 316, 320 |
| **Cuantía mínima horizontal ρh** | **0.0025** | Art. 319 |
| Cuantía vertical ≥ horizontal (cortante) | — | Art. 310 |
| Anclaje del refuerzo vertical arriba y en la zapata | ganchos estándar (Art. 33b, 25·db) | Art. 317 |
| Empalmes verticales | 100 % en cualquier sección salvo en la unión con entrepisos | Art. 318 |
| Empalmes horizontales | 100 % salvo en la intersección de dos muros; no dentro de elementos de borde | Art. 321, 322 |
| Extremos de muros | ganchos estándar abrazando la barra de esquina, o estribos en U del mismo ø y separación del horizontal | Art. 323 |
| **Barras adicionales en extremos y alrededor de huecos de puertas y ventanas** | ≥ **2 ø3/4" (No. 6)**, ancladas 50·db (Art. 33a) | Art. 324 |
| Cortante | Vu ≤ Ø(Vc + Vs), **Ø = 0.60**; Vn ≤ 2.65·√f'c·t·dw (139), dw = 0.8·lw; Vc = 0.53·√f'c·t·dw (140) en compresión; en tracción Vc = 0.53·(1 + Nu/(35·Ag))·√f'c·t·dw ≥ 0 (141, Nu negativo); Vs = Av·fy·dw/s (142); avh = 100·Vsd/(fy·dw) (144); ρvh = Vsd/(fy·dw·t) (145) | Art. 303-309 |
| **Elementos de borde** (pórticos) | requeridos si fcu = Pu/Ag + 6·Mu/(lw²·t) > 0.2·f'c (Ec. 134); pueden terminar donde fcu < 0.15·f'c | Art. 298, 299 |
| Elementos de borde: dimensiones | tbe ≥ lv/16 y ≥ t; lbe ≥ 30 cm | Art. 300 a), b) |
| Elementos de borde: fuerzas | Pcu = Pu/2 + Mu/(lw − lbe) (135); Ptu = Pu/2 − Mu/(lw − lbe) ≤ 0 (136); armadura Ec. (106)/(107)/(109); transversal como columnas Art. 273-275 (sin Ec. 124) | Art. 300 c)-g) |
| Sin elementos de borde, si ρ longitudinal en el extremo > 28/fy | refuerzo transversal según Art. 273 y 300 con s ≤ 20 cm | Art. 301 |
| Vigas de acoplamiento | ln/h ≥ 4 como vigas; < 4 se permiten diagonales; < 2 con Vu > 1.06·√f'c·bw·h obligan diagonales (≥ 4 barras por grupo, Ø = 0.85, Vn = 2·Avd·fy·sen α ≤ 2.65·√f'c·bw·h; Av ≥ 0.0025·bw·s1, Avh ≥ 0.0015·bw·s2, s ≤ d/5 y ≤ 30 cm) | Art. 325, Ec. (146) |
| Slump en muros | 2.5 a 10 cm | Tabla 10 |
| Desencofrado de muros | 3 días; o 0.5·f'c (t ≤ 20 cm) / 0.2·f'c (gruesos) | Tablas 14, 15 |

**Muros de bloques de hormigón:** el R-033 remite al «Reglamento para Diseño y Construcción de Mampostería Estructural» para su diseño, espesores y aplastamiento (Art. 10 (25); Art. 94 b); Art. 95; Art. 246).

---

## 9. Detallado sísmico — resumen consolidado

(Aplica a elementos que son parte del sistema de resistencia sísmica en edificios de pórticos, Art. 89; en edificios de bloques las columnas no lo son, Art. 91.)

| Elemento | Requisito | Cita |
|---|---|---|
| Ganchos sísmicos | 135° + ≥ 6·db y ≥ 7.5 cm, doblado 4·db, hacia el interior de la sección | Art. 10 (35); Art. 32 c) |
| Estribo de confinamiento | rectangular cerrado ≥ ø3/8" o zuncho; todas las ramas con gancho sísmico | Art. 10 (35) |
| Vigas: sección | bw ≥ 25 cm; bw > 0.3·h; h < ln/4; bw ≤ b col + 1.5·h | Art. 97 |
| Vigas: cuantías | Tabla 7 ≤ ρ < 0.025; As+ nudo ≥ ½ As−; As en cualquier sección ≥ ¼ As− máx de nudos | Art. 126 |
| Vigas: confinamiento | 2·h desde la cara del apoyo; s ≤ d/4 y ≤ 12 cm; primero a ≤ 5 cm; resto s ≤ d/2; estribos ≥ ø3/8" cerrados 135° | Art. 138-142 |
| Vigas: cortante de diseño | Ve con Mpr (fypr = 1.25·fy, Ø = 1.0); Vc = 0 según Art. 130; Ø = 0.60 | Art. 128-131 |
| Columnas: sección | ≥ 30 cm; relación ≤ 2.5; ≥ 20·db barra de viga | Art. 227, 279 |
| Columnas: barras | ø ≥ 3/4"; 0.01 ≤ ρt ≤ 0.06; solapes mitad central ≤ 50 % | Art. 266 |
| Columnas: columna fuerte | ΣMc ≥ 1.2·ΣMg | Art. 267 |
| Columnas: zona de nudo | λo ≥ máx(h col; ln/6; 50 cm); s ≤ mín(b/4; 10·øe; 10 cm); primer estribo ≤ 5 cm; ash Ec. (124)-(125); dentro del nudo s ≤ 15·øe y ≤ 15 cm; 30 cm dentro de la zapata | Art. 274-276 |
| Columnas: zona central | s ≤ mín(6·db long.; b/2; 15 cm) | Art. 277 b) |
| Columnas: cortante | Ve por Mpr de columna (≤ el de vigas); Vc = 0 según Art. 262 | Art. 257-262 |
| Nudos | confinamiento Art. 276 (½ si confinado en 4 caras, s ≤ 15 cm); ØVn con 5.3 / 4.0 / 3.2·√f'c·AJ, Ø = 0.85; ldh ≥ 8·db, 15 cm, fy·db/(17.2·√f'c) | Art. 280-285 |
| Muros | elementos de borde si fcu > 0.2·f'c; ρv, ρh ≥ 0.0025; 2 ø3/4" en extremos y huecos | Art. 298-301, 313, 319, 324 |
| Cimentación | vigas de arrostramiento obligatorias, Pur = 0.25·Aa·Pu, estribos Art. 138 | Art. 371, 374, 377 |
| Losas en voladizo | refuerzo inferior ≥ 50 % del superior por inversión sísmica | Art. 215 |
| Elementos no sismorresistentes (escaleras, cisternas, techos, etc.) | verificar capacidad vertical bajo derivas de diseño; ductilidad mínima | Art. 92 |

---

## 10. Escaleras y otros elementos

| Concepto | Valor | Cita |
|---|---|---|
| Escaleras y rampas | se consideran elementos **no** parte del sistema sismorresistente; deben mantener capacidad vertical bajo las derivas; ductilidad mínima | Art. 92 a) |
| Carga muerta de terminaciones en escaleras | ≥ **175 kg/m²** | Art. 53 |
| Cisternas y piscinas | idem Art. 92 b); combinaciones con fluidos U = 1.4D + 1.4F (11), 1.2D + 1.6L + 1.2F (12); presión de tierras 1.2D + 1.6L + 1.6H (10) | Art. 92 b); Art. 57 |
| Hormigón poco permeable (aplicable a cisternas si se especifica) | a/c ≤ 0.5, f'c ≥ 280 | Tabla 11 |
| Muros de contención | el informe de suelos debe dar las características para calcular empujes | Art. 14 c) |
| Elementos de techo (losas, viguetas) y secundarios de entrepiso | no sismorresistentes, Art. 92 c), d) | Art. 92 |
| Pedestal | elemento a compresión con longitud libre ≤ 3 × dimensión mínima | Art. 10 (60) |
| Columna (definición) | relación longitud / menor dimensión ≥ 3 | Art. 10 (20) |
| Dado de apoyo de vigas sobre muros | 60 cm, cuantía mínima arriba y abajo | Art. 96, 113 |

---

## 11. Control de calidad, construcción y tolerancias (Título X)

### 11.1 Dosificación y consistencia

| Concepto | Valor | Cita |
|---|---|---|
| Resistencia promedio de dosificación sin datos estadísticos | f'cr = f'c + **100 kg/cm²** | Art. 422 |
| Mezclas de prueba | ≥ 3 cilindros por mezcla, ASTM C 192, ensayo a 28 días ASTM C 39 | Art. 423 |
| Dosificación | por peso; en obra se permite por volumen | Art. 424 |
| **Tabla 10 — Slump** | Fundaciones 2.5-7.5 cm; vigas y muros 2.5-10 cm; columnas 2.5-10 cm; losas y pavimentos 2.5-7.5 cm | Art. 420, Tabla 10 |
| **Tabla 12 — Proporciones de prueba por volumen** | f'c 180: 1 cemento : 3 arena : 5 grava : 0.7 agua; f'c 210: 1 : 2 : 4 : 0.5 (1 funda ≈ 1 pie³ ≈ 0.0283 m³; 1 pie³ = 28.32 L = 7.48 gal); ajustar según agregados | Art. 423, Tabla 12 |
| Hormigón premezclado | ASTM C 94 | Art. 428 |
| Tiempo agua–colocación | ≤ 1 h sin retardante; ≤ 3 h con retardante tipo B o D (ASTM C 494) | Art. 429 |
| Agua en obra al camión | **prohibida**; solo fluidificante con remezclado ≥ 1 min/m³ y ≥ 5 min | Art. 430 |
| **Mezclado en obra** | permitido hasta f'c 280; mezcladora aprobada; recipientes calibrados ±1 %; mezclar ≥ 1.5 min tras cargar todo; registro de tandas | Art. 431 |
| **Mezclado a mano** | solo pequeñas obras hasta **f'c 210**; superficie limpia e impermeable (prohibido sobre el terreno); recipientes ±5 %; orden arena+cemento → grava → agua; máx. 4 fundas de 42.5 kg por mezcla; remezclar cada ≤ 10 min; colocar en ≤ 1 h | Art. 432 |
| Colocación | con aprobación del Supervisor tras revisar armaduras; sin principio de fraguado; capas compactables; operación continua hasta juntas previstas; vibrar hasta que refluya pasta | Art. 433-438 |
| Vigas/losas sobre columnas o muros | vaciar cuando el hormigón vertical dejó de ser plástico | Art. 441 |
| Juntas | limpiar y humedecer antes de hormigonar; llaves o rugosidad | Art. 439, 443 |
| Encofrados | prohibido aluminio en contacto con el hormigón; madera humedecida; desencofrantes autorizados por el Supervisor | Art. 380, 382, 384 |
| Tuberías de aluminio embebidas | prohibidas salvo revestidas | Art. 444 |
| Fluidos por tuberías embebidas | solo tras alcanzar f'c, salvo agua ≤ 32 °C y ≤ 3.5 kg/cm² | Art. 451 |

### 11.2 Ensayos de resistencia (probetas)

| Concepto | Valor | Cita |
|---|---|---|
| Un ensayo | promedio de **2 cilindros 15 × 30 cm** de la misma mezcla a 28 días | Art. 452 |
| **Frecuencia** | ≥ 1 pareja por día; ≥ 1 por cada **40 m³**; ≥ 1 por cada **200 m²** de losas o muros; ≥ 1 pareja de columnas por piso; ≥ 1 pareja por cada 50 ligas/mezclas de cada clase | Art. 453 |
| Obras pequeñas | si resultan < 5 ensayos (10 cilindros), muestrear ≥ 5 mezclas al azar (mínimo 10 cilindros) | Art. 454 |
| Clase de hormigón < 10 m³ | pueden suprimirse ensayos a juicio del Supervisor | Art. 455 |
| Muestreo / fabricación / ensayo | ASTM C 172 / C 31 / C 39 | Art. 456, 457 |
| Curado inicial de cilindros en obra | ≤ 48 h en molde, protegidos del sol, 16-27 °C, ambiente húmedo; luego agua saturada de cal a 23 ± 2 °C | Art. 458, 459 |
| **Criterio de aceptación** | a) promedio de cada 3 ensayos consecutivos ≥ f'c; b) ningún ensayo individual < f'c − 35 kg/cm² | Art. 460 |
| Incumplimiento de b) | revisar diseño con f'c reducido o extraer núcleos (ACI 318 §5.6.5); demoler o reparar si está afectada la capacidad | Art. 462, 463 |
| Un solo cilindro | no sirve para aceptar ni rechazar | Art. 464 |

### 11.3 Curado y desencofrado

**Tabla 13 — Tiempo de curado** (Art. 465): vigas y losas autoportantes **10 días**; muros y columnas **7 días**; pisos y pavimentos **7 días**. Riego directo sin deslavado o recubrimientos plásticos equivalentes (Art. 466, 467).

**Tabla 14 — Tiempo mínimo de desencofrado** (Art. 470): vigas y losas autoportantes **10 días**; muros y columnas **3 días**; pisos y pavimentos **2 días**.

**Tabla 15 — Resistencia mínima para desencofrar antes** (promedio de 2 cilindros curados en campo): vigas y losas autoportantes **0.7·f'c**; muros ≤ 20 cm **0.5·f'c**; muros gruesos y columnas **0.2·f'c**. Retirar sin sacudidas (Art. 468, 469).

### 11.4 Tolerancias

| Concepto | Valor | Cita |
|---|---|---|
| **Tabla 9 — altura útil d y recubrimiento** | d ≤ 20 cm: d ± 1 cm, recubrimiento −1 cm; d > 20 cm: d ± 1.3 cm, recubrimiento −1.3 cm | Art. 415, 416, Tabla 9 |
| Distancia libre al fondo del encofrado | −0.6 cm | Art. 417 |
| Recubrimiento | nunca menos de −1/3 del mínimo especificado | Art. 417 |
| Puntos de doblez y extremos de barras | ± 5 cm; en extremos de vigas ± 1.3 cm | Art. 418 |
| Recipientes de dosificación | ±1 % (mezcladora), ±5 % (a mano) | Art. 431 c), 432 b) |
| Tolerancias dimensionales generales de la construcción | no fijadas; remite a ACI 117 para casos no cubiertos | Art. 4 a) |

---

## 12. Tablas transcritas (complementarias)

### Tabla 2 — Malla electrosoldada (Art. 28)

| Alambre | ø cm | Área cm² | cm²/m @10 cm | @15 cm | @20 cm | @25 cm |
|---|---|---|---|---|---|---|
| W-1.50 | 0.351 | 0.097 | 0.968 | 0.645 | 0.484 | 0.387 |
| W-2.00 | 0.405 | 0.129 | 1.290 | 0.860 | 0.645 | 0.516 |
| W-2.25 | 0.430 | 0.145 | 1.452 | 0.968 | 0.726 | 0.581 |
| W-2.30 | 0.435 | 0.148 | 1.484 | 0.989 | 0.742 | 0.594 |
| W-2.50 | 0.453 | 0.161 | 1.613 | 1.075 | 0.806 | 0.645 |
| W-2.70 | 0.471 | 0.174 | 1.742 | 1.161 | 0.871 | 0.697 |
| W-2.90 | 0.488 | 0.187 | 1.871 | 1.247 | 0.935 | 0.748 |
| W-3.00 | 0.496 | 0.194 | 1.935 | 1.290 | 0.968 | 0.774 |
| W-3.50 | 0.536 | 0.226 | 2.258 | 1.505 | 1.129 | 0.903 |
| W-4.00 | 0.573 | 0.258 | 2.581 | 1.720 | 1.290 | 1.032 |
| W-4.50 | 0.608 | 0.290 | 2.903 | 1.935 | 1.452 | 1.161 |
| W-5.00 | 0.641 | 0.323 | 3.226 | 2.151 | 1.613 | 1.290 |
| W-5.50 | 0.672 | 0.355 | 3.548 | 2.366 | 1.774 | 1.419 |
| W-6.00 | 0.702 | 0.387 | 3.871 | 2.581 | 1.935 | 1.548 |
| W-6.50 | 0.731 | 0.419 | 4.194 | 2.796 | 2.097 | 1.677 |
| W-7.00 | 0.758 | 0.452 | 4.516 | 3.011 | 2.258 | 1.806 |
| W-7.50 | 0.785 | 0.484 | 4.839 | 3.226 | 2.419 | 1.935 |
| W-8.00 | 0.811 | 0.516 | 5.161 | 3.441 | 2.581 | 2.065 |

### Tabla 3 — Tipos de hormigón (Art. 43)

| f'c [kg/cm²] | Uso |
|---|---|
| 180 | Solo en zapatas de muros de bloques (y viviendas económicas de interés social de ≤ 1 piso, Art. 43 a)) |
| ≥ 210 | Uso general |

Costa (< 100 m): f'c ≥ 280 (Art. 43 b)).

### Tabla 8 — Separadores (Art. 392): ver §2.

### Tabla 11 — Condiciones especiales (Art. 421)

| Exposición | a/c máx. por peso | f'c mín. |
|---|---|---|
| Hormigón poco permeable | 0.5 | 280 |
| Agua de mar o ambientes corrosivos | 0.4 | 350 |

### Tabla A.1 (Anexo 1) — β1 y mr5

| f'c | β1 | mr5 |
|---|---|---|
| ≤ 280 | 0.85 | 0.205 |
| 350 | 0.80 | 0.195 |
| 420 | 0.75 | 0.185 |
| 500 | 0.69 | 0.173 |
| 560 | 0.65 | 0.164 |

Si mr ≤ mr5, siempre Ø = 0.90 (Anexo 1 §3). Límite sin armadura de compresión (εs = 0.004): fy 2800 → mrl = 0.211 / 0.201 / 0.191 / 0.179 / 0.170 y ωl = 0.310 / 0.291 / 0.273 / 0.252 / 0.237 para f'c ≤ 280 / 350 / 420 / 500 / 560; fy 4200 → mrl = 0.207 / 0.197 / 0.187 / 0.176 / 0.166, mismos ωl (Anexo 1 §4).

### Anexo 5 — Diagrama de interacción aproximado (Art. 232 a))

ØPon = Ø·[0.85·f'c·(Ag − Ast) + Ast·fy] (5.1); ØPn(max) = 0.80·ØPon estribos (5.2) / 0.85·ØPon zunchadas (5.3), Ø = 0.65 / 0.70. Balanceado rectangular: ØPbn = Ø·0.42·f'c·b·h (5.4); ØMbn = Ø·[0.32·Pbn·h + (0.6·Ase + 0.15·Ass)·fy·(h/2 − d')] (5.5, reconstruida), Ø = 0.65. Circular zunchada: ØPbn = Ø·0.5·f'c·Ac (5.6); ØMbn = Ø·[0.2·Pbn·h + 0.6·Ast·fy·(h/2 − d')] (5.7), Ø = 0.70. Tracción: ØPtn = −Ø·Ast·fy, Ø = 0.90 (5.8). Interpolación lineal entre (ØPon, 0), (ØPbn, ØMbn) y (ØPtn, 0) (5.9, 5.10). Anexos 6 y 7: diagramas gráficos E.1-E.16 y F.1-F.8 (f'c 210, fy 2800 y 4200, b'/b = h'/h = 0.10-0.25) — **no legibles en el texto extraído**; parámetros nu = Nu/(b·h·f'c), mu = Mu/(b·h²·f'c), W = As tot·fy/(f'c·b·h).

### Anexo 2 — Tablas 2.1 a 2.6 (mr → Ø, ka, kc, εs, ω) y Anexo 4 — Tablas C.1 a C.12 (coeficientes de losas)

Se transcriben íntegras a continuación (generadas por script desde el texto, filas validadas: Ly/Lx de 0.50 a 2.00 en pasos de 0.05; «--» = no aplica). **Advertencia sobre las Tablas C:** en el PDF cada tabla lleva un croquis con las condiciones de borde (bordes empotrados/simples) que **no existe en el texto extraído**; por eso aquí no se indica qué caso de apoyo corresponde a cada tabla ni a cada mitad (izquierda/derecha) de las tablas dobles. Solo se observa, sin afirmar la condición, cuántos bordes tienen coeficiente S: C.1 y C.7 ninguno; C.2, C.3, C.8, C.9, C.10 uno; C.4, C.5, C.6, C.11, C.12 dos. Uso: Mf = q·L²/F (vano), MSO = q·L²/S (apoyo, negativo), Art. 177-179. Consultar el PDF para identificar el caso antes de usar una tabla.


### Anexo 2 — Tablas de diseño a flexión (mr → Ø, ka, kc, εs, ω); Art. 103, Anexo 1

**Tabla 2.1** — fy = 2800 kg/cm², f'c ≤ 280 kg/cm² (εsb = 0.0013, β1 = 0.85, kcl = 0.429, kal = 0.364, Øl = 0.832, mrl = 0.211)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.080 | 0.0347 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.088 | 0.0311 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.096 | 0.0282 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.105 | 0.0257 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.113 | 0.0235 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.122 | 0.0217 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.130 | 0.0200 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.139 | 0.0186 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.148 | 0.0173 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.157 | 0.0162 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.165 | 0.0151 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.174 | 0.0142 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.183 | 0.0134 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.193 | 0.0126 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.202 | 0.0119 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.211 | 0.0112 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.221 | 0.0106 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.230 | 0.0100 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.240 | 0.0095 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.249 | 0.0090 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.259 | 0.0086 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.269 | 0.0081 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.279 | 0.0077 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.289 | 0.0074 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.300 | 0.0070 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.310 | 0.0067 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.320 | 0.0064 | 0.232 |
| 0.185 | 0.900 | 0.281 | 0.331 | 0.0061 | 0.239 |
| 0.190 | 0.900 | 0.291 | 0.342 | 0.0058 | 0.247 |
| 0.195 | 0.900 | 0.300 | 0.353 | 0.0055 | 0.255 |
| 0.200 | 0.900 | 0.309 | 0.364 | 0.0052 | 0.263 |
| 0.205 | 0.900 | 0.319 | 0.375 | 0.0050 | 0.271 |
| 0.210 | 0.849 | 0.352 | 0.414 | 0.0043 | 0.299 |
| 0.211 | 0.843 | 0.356 | 0.418 | 0.0042 | 0.302 |

**Tabla 2.2** — fy = 2800 kg/cm², f'c = 350 kg/cm² (εsb = 0.0013, β1 = 0.80, kcl = 0.429, kal = 0.343, Øl = 0.832, mrl = 0.201)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.085 | 0.0325 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.093 | 0.0291 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.102 | 0.0263 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.111 | 0.0240 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.120 | 0.0220 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.129 | 0.0202 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.138 | 0.0187 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.148 | 0.0173 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.157 | 0.0161 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.166 | 0.0150 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.176 | 0.0141 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.185 | 0.0132 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.195 | 0.0124 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.205 | 0.0117 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.214 | 0.0110 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.224 | 0.0104 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.234 | 0.0098 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.245 | 0.0093 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.255 | 0.0088 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.265 | 0.0083 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.275 | 0.0079 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.286 | 0.0075 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.297 | 0.0071 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.307 | 0.0068 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.318 | 0.0064 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.329 | 0.0061 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.340 | 0.0058 | 0.232 |
| 0.185 | 0.900 | 0.281 | 0.352 | 0.0055 | 0.239 |
| 0.190 | 0.900 | 0.291 | 0.363 | 0.0053 | 0.247 |
| 0.195 | 0.900 | 0.300 | 0.375 | 0.0050 | 0.255 |
| 0.200 | 0.864 | 0.321 | 0.402 | 0.0045 | 0.273 |
| 0.201 | 0.860 | 0.324 | 0.405 | 0.0044 | 0.275 |

**Tabla 2.3** — fy = 2800 kg/cm², f'c = 420 kg/cm² (εsb = 0.0013, β1 = 0.75, kcl = 0.429, kal = 0.321, Øl = 0.832, mrl = 0.191)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.090 | 0.0303 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.100 | 0.0271 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.109 | 0.0245 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.119 | 0.0223 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.128 | 0.0204 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.138 | 0.0188 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.148 | 0.0173 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.157 | 0.0161 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.167 | 0.0149 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.177 | 0.0139 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.187 | 0.0130 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.198 | 0.0122 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.208 | 0.0114 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.218 | 0.0107 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.229 | 0.0101 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.239 | 0.0095 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.250 | 0.0090 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.261 | 0.0085 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.272 | 0.0080 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.283 | 0.0076 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.294 | 0.0072 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.305 | 0.0068 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.316 | 0.0065 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.328 | 0.0061 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.340 | 0.0058 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.351 | 0.0055 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.363 | 0.0053 | 0.232 |
| 0.185 | 0.899 | 0.282 | 0.376 | 0.0050 | 0.239 |
| 0.190 | 0.889 | 0.287 | 0.383 | 0.0048 | 0.244 |
| 0.191 | 0.892 | 0.286 | 0.381 | 0.0049 | 0.243 |

**Tabla 2.4** — fy = 4200 kg/cm², f'c ≤ 280 kg/cm² (εsb = 0.0020, β1 = 0.85, kcl = 0.429, kal = 0.364, Øl = 0.817, mrl = 0.207)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.080 | 0.0347 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.088 | 0.0311 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.096 | 0.0282 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.105 | 0.0257 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.113 | 0.0235 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.122 | 0.0217 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.130 | 0.0200 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.139 | 0.0186 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.148 | 0.0173 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.157 | 0.0162 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.165 | 0.0151 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.174 | 0.0142 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.183 | 0.0134 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.193 | 0.0126 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.202 | 0.0119 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.211 | 0.0112 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.221 | 0.0106 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.230 | 0.0100 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.240 | 0.0095 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.249 | 0.0090 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.259 | 0.0086 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.269 | 0.0081 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.279 | 0.0077 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.289 | 0.0074 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.300 | 0.0070 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.310 | 0.0067 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.320 | 0.0064 | 0.232 |
| 0.185 | 0.900 | 0.281 | 0.331 | 0.0061 | 0.239 |
| 0.190 | 0.900 | 0.291 | 0.342 | 0.0058 | 0.247 |
| 0.195 | 0.900 | 0.300 | 0.353 | 0.0055 | 0.255 |
| 0.200 | 0.900 | 0.309 | 0.364 | 0.0052 | 0.263 |
| 0.205 | 0.899 | 0.319 | 0.375 | 0.0050 | 0.271 |
| 0.207 | 0.817 | 0.364 | 0.429 | 0.0040 | 0.310 |

**Tabla 2.5** — fy = 4200 kg/cm², f'c = 350 kg/cm² (εsb = 0.0020, β1 = 0.80, kcl = 0.429, kal = 0.343, Øl = 0.817, mrl = 0.197)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.085 | 0.0325 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.093 | 0.0291 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.102 | 0.0263 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.111 | 0.0240 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.120 | 0.0220 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.129 | 0.0202 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.138 | 0.0187 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.148 | 0.0173 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.157 | 0.0161 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.166 | 0.0150 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.176 | 0.0141 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.185 | 0.0132 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.195 | 0.0124 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.205 | 0.0117 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.214 | 0.0110 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.224 | 0.0104 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.234 | 0.0098 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.245 | 0.0093 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.255 | 0.0088 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.265 | 0.0083 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.275 | 0.0079 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.286 | 0.0075 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.297 | 0.0071 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.307 | 0.0068 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.318 | 0.0064 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.329 | 0.0061 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.340 | 0.0058 | 0.232 |
| 0.185 | 0.900 | 0.281 | 0.352 | 0.0055 | 0.239 |
| 0.190 | 0.900 | 0.291 | 0.363 | 0.0053 | 0.247 |
| 0.195 | 0.900 | 0.300 | 0.375 | 0.0050 | 0.255 |
| 0.197 | 0.817 | 0.343 | 0.429 | 0.0040 | 0.291 |

**Tabla 2.6** — fy = 4200 kg/cm², f'c = 420 kg/cm² (εsb = 0.0020, β1 = 0.75, kcl = 0.429, kal = 0.321, Øl = 0.817, mrl = 0.187)

| mr | Ø | ka | kc | εs | ω |
|---|---|---|---|---|---|
| 0.050 | 0.900 | 0.068 | 0.090 | 0.0303 | 0.058 |
| 0.055 | 0.900 | 0.075 | 0.100 | 0.0271 | 0.063 |
| 0.060 | 0.900 | 0.082 | 0.109 | 0.0245 | 0.070 |
| 0.065 | 0.900 | 0.089 | 0.119 | 0.0223 | 0.076 |
| 0.070 | 0.900 | 0.096 | 0.128 | 0.0204 | 0.082 |
| 0.075 | 0.900 | 0.103 | 0.138 | 0.0188 | 0.088 |
| 0.080 | 0.900 | 0.111 | 0.148 | 0.0173 | 0.094 |
| 0.085 | 0.900 | 0.118 | 0.157 | 0.0161 | 0.100 |
| 0.090 | 0.900 | 0.126 | 0.167 | 0.0149 | 0.107 |
| 0.095 | 0.900 | 0.133 | 0.177 | 0.0139 | 0.113 |
| 0.100 | 0.900 | 0.141 | 0.187 | 0.0130 | 0.120 |
| 0.105 | 0.900 | 0.148 | 0.198 | 0.0122 | 0.126 |
| 0.110 | 0.900 | 0.156 | 0.208 | 0.0114 | 0.133 |
| 0.115 | 0.900 | 0.164 | 0.218 | 0.0107 | 0.139 |
| 0.120 | 0.900 | 0.172 | 0.229 | 0.0101 | 0.146 |
| 0.125 | 0.900 | 0.180 | 0.239 | 0.0095 | 0.153 |
| 0.130 | 0.900 | 0.188 | 0.250 | 0.0090 | 0.159 |
| 0.135 | 0.900 | 0.196 | 0.261 | 0.0085 | 0.166 |
| 0.140 | 0.900 | 0.204 | 0.272 | 0.0080 | 0.173 |
| 0.145 | 0.900 | 0.212 | 0.283 | 0.0076 | 0.180 |
| 0.150 | 0.900 | 0.220 | 0.294 | 0.0072 | 0.187 |
| 0.155 | 0.900 | 0.229 | 0.305 | 0.0068 | 0.194 |
| 0.160 | 0.900 | 0.237 | 0.316 | 0.0065 | 0.202 |
| 0.165 | 0.900 | 0.246 | 0.328 | 0.0061 | 0.209 |
| 0.170 | 0.900 | 0.255 | 0.340 | 0.0058 | 0.216 |
| 0.175 | 0.900 | 0.263 | 0.351 | 0.0055 | 0.224 |
| 0.180 | 0.900 | 0.272 | 0.363 | 0.0053 | 0.232 |
| 0.185 | 0.896 | 0.283 | 0.377 | 0.0050 | 0.240 |
| 0.187 | 0.817 | 0.321 | 0.429 | 0.0040 | 0.273 |


### Anexo 4 — Coeficientes para momentos en losas en dos direcciones (Art. 177-179)

**Tabla C.1** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|
| 0.50 | 150.78 | 9.42 | -- | -- |
| 0.55 | 107.89 | 9.87 | -- | -- |
| 0.60 | 80.41 | 10.42 | -- | -- |
| 0.65 | 62.09 | 11.08 | -- | -- |
| 0.70 | 49.46 | 11.88 | -- | -- |
| 0.75 | 40.49 | 12.81 | -- | -- |
| 0.80 | 33.95 | 13.91 | -- | -- |
| 0.85 | 29.08 | 15.18 | -- | -- |
| 0.90 | 25.36 | 16.64 | -- | -- |
| 0.95 | 22.48 | 18.31 | -- | -- |
| 1.00 | 20.21 | 20.21 | -- | -- |
| 1.05 | 18.40 | 22.36 | -- | -- |
| 1.10 | 16.93 | 24.78 | -- | -- |
| 1.15 | 15.73 | 27.51 | -- | -- |
| 1.20 | 14.73 | 30.55 | -- | -- |
| 1.25 | 13.91 | 33.95 | -- | -- |
| 1.30 | 13.21 | 37.74 | -- | -- |
| 1.35 | 12.63 | 41.94 | -- | -- |
| 1.40 | 12.13 | 46.59 | -- | -- |
| 1.45 | 11.70 | 51.72 | -- | -- |
| 1.50 | 11.33 | 57.37 | -- | -- |
| 1.55 | 11.01 | 63.57 | -- | -- |
| 1.60 | 10.74 | 70.36 | -- | -- |
| 1.65 | 10.49 | 77.79 | -- | -- |
| 1.70 | 10.28 | 85.87 | -- | -- |
| 1.75 | 10.09 | 94.67 | -- | -- |
| 1.80 | 9.93 | 104.22 | -- | -- |
| 1.85 | 9.78 | 114.56 | -- | -- |
| 1.90 | 9.65 | 125.74 | -- | -- |
| 1.95 | 9.53 | 137.80 | -- | -- |
| 2.00 | 9.42 | 150.78 | -- | -- |

**Tabla C.2** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 209.29 | 11.71 | -- | -8.20 | | 0.50 | 133.96 | 9.78 | -32.00 | -- |
| 0.55 | 148.50 | 12.16 | -- | -8.29 | | 0.55 | 97.69 | 10.38 | -27.74 | -- |
| 0.60 | 109.61 | 12.70 | -- | -8.41 | | 0.60 | 74.34 | 11.13 | -25.82 | -- |
| 0.65 | 83.72 | 13.35 | -- | -8.57 | | 0.65 | 58.67 | 12.04 | -24.48 | -- |
| 0.70 | 65.89 | 14.12 | -- | -8.77 | | 0.70 | 47.78 | 13.13 | -21.33 | -- |
| 0.75 | 53.23 | 15.02 | -- | -9.01 | | 0.75 | 39.97 | 14.42 | -18.11 | -- |
| 0.80 | 44.02 | 16.06 | -- | -9.31 | | 0.80 | 34.23 | 15.93 | -15.81 | -- |
| 0.85 | 37.15 | 17.26 | -- | -9.67 | | 0.85 | 29.90 | 17.69 | -14.13 | -- |
| 0.90 | 31.93 | 18.62 | -- | -10.10 | | 0.90 | 26.58 | 19.73 | -12.88 | -- |
| 0.95 | 27.89 | 20.16 | -- | -10.61 | | 0.95 | 23.97 | 22.05 | -11.93 | -- |
| 1.00 | 24.71 | 21.91 | -- | -11.20 | | 1.00 | 21.91 | 24.71 | -11.20 | -- |
| 1.05 | 22.17 | 23.86 | -- | -11.89 | | 1.05 | 20.24 | 27.72 | -10.63 | -- |
| 1.10 | 20.13 | 26.05 | -- | -12.69 | | 1.10 | 18.89 | 31.12 | -10.19 | -- |
| 1.15 | 18.46 | 28.50 | -- | -13.60 | | 1.15 | 17.77 | 34.94 | -9.83 | -- |
| 1.20 | 17.08 | 31.21 | -- | -14.64 | | 1.20 | 16.84 | 39.23 | -9.54 | -- |
| 1.25 | 15.93 | 34.23 | -- | -15.81 | | 1.25 | 16.06 | 44.02 | -9.31 | -- |
| 1.30 | 14.97 | 37.56 | -- | -17.14 | | 1.30 | 15.40 | 49.35 | -9.12 | -- |
| 1.35 | 14.16 | 41.24 | -- | -18.63 | | 1.35 | 14.84 | 55.28 | -8.96 | -- |
| 1.40 | 13.47 | 45.29 | -- | -20.29 | | 1.40 | 14.36 | 61.84 | -8.83 | -- |
| 1.45 | 12.89 | 49.74 | -- | -22.15 | | 1.45 | 13.95 | 69.08 | -8.72 | -- |
| 1.50 | 12.38 | 54.61 | -- | -24.15 | | 1.50 | 13.60 | 77.06 | -8.63 | -- |
| 1.55 | 11.94 | 59.95 | -- | -24.59 | | 1.55 | 13.28 | 85.82 | -8.55 | -- |
| 1.60 | 11.56 | 65.77 | -- | -25.08 | | 1.60 | 13.01 | 95.42 | -8.49 | -- |
| 1.65 | 11.23 | 72.11 | -- | -25.63 | | 1.65 | 12.78 | 105.91 | -8.43 | -- |
| 1.70 | 10.94 | 79.00 | -- | -26.22 | | 1.70 | 12.57 | 117.35 | -8.38 | -- |
| 1.75 | 10.69 | 86.48 | -- | -26.84 | | 1.75 | 12.38 | 129.79 | -8.34 | -- |
| 1.80 | 10.46 | 94.59 | -- | -27.49 | | 1.80 | 12.21 | 143.31 | -8.30 | -- |
| 1.85 | 10.26 | 103.35 | -- | -28.17 | | 1.85 | 12.07 | 157.94 | -8.27 | -- |
| 1.90 | 10.08 | 112.81 | -- | -28.88 | | 1.90 | 11.94 | 173.77 | -8.25 | -- |
| 1.95 | 9.92 | 123.00 | -- | -30.42 | | 1.95 | 11.82 | 190.87 | -8.22 | -- |
| 2.00 | 9.78 | 133.96 | -- | -32.00 | | 2.00 | 11.71 | 209.27 | -8.20 | -- |

**Tabla C.3** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 270.64 | 15.05 | -- | -12.15 | | 0.50 | 151.42 | 11.45 | -32.20 | -- |
| 0.55 | 196.19 | 15.92 | -- | -12.22 | | 0.55 | 115.15 | 12.58 | -29.42 | -- |
| 0.60 | 148.08 | 16.96 | -- | -12.31 | | 0.60 | 91.13 | 13.96 | -27.39 | -- |
| 0.65 | 115.66 | 18.17 | -- | -12.43 | | 0.65 | 74.53 | 15.61 | -25.44 | -- |
| 0.70 | 92.96 | 19.57 | -- | -12.58 | | 0.70 | 62.63 | 17.56 | -22.00 | -- |
| 0.75 | 76.54 | 21.15 | -- | -12.76 | | 0.75 | 53.83 | 19.85 | -19.59 | -- |
| 0.80 | 64.28 | 22.91 | -- | -12.98 | | 0.80 | 47.16 | 22.48 | -17.86 | -- |
| 0.85 | 54.88 | 24.84 | -- | -13.25 | | 0.85 | 41.96 | 25.48 | -16.60 | -- |
| 0.90 | 47.50 | 26.95 | -- | -13.57 | | 0.90 | 37.82 | 28.86 | -15.66 | -- |
| 0.95 | 41.58 | 29.22 | -- | -13.95 | | 0.95 | 34.46 | 32.61 | -14.95 | -- |
| 1.00 | 36.77 | 31.67 | -- | -14.40 | | 1.00 | 31.67 | 36.77 | -14.40 | -- |
| 1.05 | 32.80 | 34.31 | -- | -14.92 | | 1.05 | 29.33 | 41.33 | -13.97 | -- |
| 1.10 | 29.51 | 37.16 | -- | -15.51 | | 1.10 | 27.35 | 46.33 | -13.64 | -- |
| 1.15 | 26.76 | 40.23 | -- | -16.20 | | 1.15 | 25.64 | 51.79 | -13.37 | -- |
| 1.20 | 24.44 | 43.56 | -- | -16.98 | | 1.20 | 24.18 | 57.76 | -13.16 | -- |
| 1.25 | 22.48 | 47.16 | -- | -17.86 | | 1.25 | 22.91 | 64.28 | -12.98 | -- |
| 1.30 | 20.82 | 51.06 | -- | -18.85 | | 1.30 | 21.80 | 71.42 | -12.84 | -- |
| 1.35 | 19.40 | 55.28 | -- | -19.97 | | 1.35 | 20.84 | 79.22 | -12.72 | -- |
| 1.40 | 18.18 | 59.85 | -- | -21.22 | | 1.40 | 20.00 | 87.74 | -12.62 | -- |
| 1.45 | 17.13 | 64.80 | -- | -22.61 | | 1.45 | 19.27 | 97.05 | -12.54 | -- |
| 1.50 | 16.22 | 70.14 | -- | -24.15 | | 1.50 | 18.62 | 107.22 | -12.47 | -- |
| 1.55 | 15.44 | 75.90 | -- | -25.85 | | 1.55 | 18.05 | 118.30 | -12.42 | -- |
| 1.60 | 14.75 | 82.11 | -- | -26.60 | | 1.60 | 17.54 | 130.36 | -12.37 | -- |
| 1.65 | 14.14 | 88.80 | -- | -27.18 | | 1.65 | 17.10 | 143.46 | -12.32 | -- |
| 1.70 | 13.61 | 95.98 | -- | -27.81 | | 1.70 | 16.70 | 157.70 | -12.29 | -- |
| 1.75 | 13.14 | 103.71 | -- | -28.47 | | 1.75 | 16.35 | 173.11 | -12.26 | -- |
| 1.80 | 12.72 | 111.99 | -- | -29.16 | | 1.80 | 16.03 | 189.80 | -12.23 | -- |
| 1.85 | 12.35 | 120.87 | -- | -29.88 | | 1.85 | 15.74 | 207.80 | -12.20 | -- |
| 1.90 | 12.01 | 130.39 | -- | -30.63 | | 1.90 | 15.49 | 227.23 | -12.18 | -- |
| 1.95 | 11.72 | 140.56 | -- | -31.40 | | 1.95 | 15.26 | 248.14 | -12.17 | -- |
| 2.00 | 11.45 | 151.43 | -- | -32.20 | | 2.00 | 15.05 | 270.60 | -12.15 | -- |

**Tabla C.4** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|
| 0.50 | 189.75 | 11.86 | -48.00 | -8.50 |
| 0.55 | 135.30 | 12.38 | -43.86 | -8.73 |
| 0.60 | 100.49 | 13.02 | -40.82 | -9.04 |
| 0.65 | 77.34 | 13.81 | -38.71 | -9.43 |
| 0.70 | 61.41 | 14.74 | -37.41 | -9.92 |
| 0.75 | 50.12 | 15.86 | -33.28 | -10.53 |
| 0.80 | 41.92 | 17.17 | -27.53 | -11.28 |
| 0.85 | 35.83 | 18.70 | -23.33 | -12.18 |
| 0.90 | 31.21 | 20.47 | -20.19 | -13.25 |
| 0.95 | 27.64 | 22.51 | -17.82 | -14.52 |
| 1.00 | 24.84 | 24.84 | -16.00 | -16.00 |
| 1.05 | 22.62 | 27.49 | -14.58 | -17.72 |
| 1.10 | 20.82 | 30.49 | -13.46 | -19.71 |
| 1.15 | 19.37 | 33.87 | -12.57 | -21.99 |
| 1.20 | 18.17 | 37.67 | -11.86 | -24.59 |
| 1.25 | 17.17 | 41.92 | -11.28 | -27.53 |
| 1.30 | 16.34 | 46.67 | -10.80 | -30.85 |
| 1.35 | 15.64 | 51.94 | -10.41 | -34.57 |
| 1.40 | 15.04 | 57.79 | -10.08 | -37.19 |
| 1.45 | 14.54 | 64.26 | -9.81 | -37.61 |
| 1.50 | 14.10 | 71.38 | -9.58 | -38.18 |
| 1.55 | 13.72 | 79.21 | -9.39 | -38.87 |
| 1.60 | 13.40 | 87.79 | -9.22 | -39.66 |
| 1.65 | 13.11 | 97.18 | -9.08 | -40.52 |
| 1.70 | 12.86 | 107.42 | -8.96 | -41.45 |
| 1.75 | 12.64 | 118.56 | -8.85 | -42.44 |
| 1.80 | 12.45 | 130.66 | -8.76 | -43.47 |
| 1.85 | 12.27 | 143.77 | -8.68 | -44.55 |
| 1.90 | 12.12 | 157.95 | -8.61 | -45.66 |
| 1.95 | 11.98 | 173.26 | -8.55 | -46.82 |
| 2.00 | 11.86 | 189.75 | -8.50 | -48.00 |

**Tabla C.5** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 200.60 | 13.28 | -50.91 | -9.00 | | 0.50 | 252.53 | 15.12 | -67.88 | -12.38 |
| 0.55 | 147.17 | 14.25 | -46.52 | -9.46 | | 0.55 | 183.05 | 16.04 | -62.02 | -12.55 |
| 0.60 | 112.69 | 15.43 | -43.30 | -10.07 | | 0.60 | 138.20 | 17.13 | -57.73 | -12.78 |
| 0.65 | 89.52 | 16.86 | -41.05 | -10.86 | | 0.65 | 108.03 | 18.43 | -54.74 | -13.07 |
| 0.70 | 73.36 | 18.56 | -36.99 | -11.84 | | 0.70 | 86.97 | 19.94 | -48.98 | -13.44 |
| 0.75 | 61.72 | 20.57 | -30.96 | -13.06 | | 0.75 | 71.79 | 21.68 | -42.67 | -13.90 |
| 0.80 | 53.08 | 22.88 | -26.65 | -14.55 | | 0.80 | 60.53 | 23.64 | -37.50 | -14.46 |
| 0.85 | 46.50 | 25.53 | -23.49 | -16.35 | | 0.85 | 51.93 | 25.83 | -33.22 | -15.13 |
| 0.90 | 41.34 | 28.52 | -21.14 | -18.50 | | 0.90 | 45.23 | 28.26 | -29.63 | -15.94 |
| 0.95 | 37.21 | 31.86 | -19.37 | -21.03 | | 0.95 | 39.89 | 30.93 | -26.59 | -16.89 |
| 1.00 | 33.85 | 35.57 | -18.00 | -24.00 | | 1.00 | 35.57 | 33.85 | -24.00 | -18.00 |
| 1.05 | 31.06 | 39.66 | -16.94 | -26.46 | | 1.05 | 32.03 | 37.04 | -21.16 | -19.29 |
| 1.10 | 28.73 | 44.17 | -16.10 | -29.04 | | 1.10 | 29.10 | 40.52 | -18.93 | -20.78 |
| 1.15 | 26.75 | 49.12 | -15.43 | -31.74 | | 1.15 | 26.66 | 44.33 | -17.15 | -22.49 |
| 1.20 | 25.08 | 54.56 | -14.89 | -34.56 | | 1.20 | 24.61 | 48.51 | -15.72 | -24.44 |
| 1.25 | 23.64 | 60.53 | -14.46 | -37.50 | | 1.25 | 22.88 | 53.08 | -14.55 | -26.65 |
| 1.30 | 22.40 | 67.08 | -14.10 | -40.56 | | 1.30 | 21.42 | 58.11 | -13.60 | -29.14 |
| 1.35 | 21.34 | 74.26 | -13.81 | -43.74 | | 1.35 | 20.17 | 63.61 | -12.82 | -31.93 |
| 1.40 | 20.41 | 82.14 | -13.56 | -47.04 | | 1.40 | 19.10 | 69.65 | -12.16 | -35.05 |
| 1.45 | 19.61 | 90.76 | -13.36 | -50.46 | | 1.45 | 18.19 | 76.26 | -11.62 | -38.52 |
| 1.50 | 18.91 | 100.19 | -13.19 | -54.00 | | 1.50 | 17.40 | 83.50 | -11.16 | -40.50 |
| 1.55 | 18.30 | 110.48 | -13.04 | -54.98 | | 1.55 | 16.71 | 91.40 | -10.77 | -41.23 |
| 1.60 | 17.76 | 121.69 | -12.92 | -56.09 | | 1.60 | 16.11 | 100.01 | -10.44 | -42.07 |
| 1.65 | 17.28 | 133.90 | -12.81 | -57.31 | | 1.65 | 15.59 | 109.39 | -10.16 | -42.98 |
| 1.70 | 16.86 | 147.15 | -12.72 | -58.62 | | 1.70 | 15.13 | 119.58 | -9.92 | -43.97 |
| 1.75 | 16.48 | 161.52 | -12.64 | -60.01 | | 1.75 | 14.72 | 130.62 | -9.71 | -45.01 |
| 1.80 | 16.15 | 177.07 | -12.57 | -61.47 | | 1.80 | 14.37 | 142.59 | -9.52 | -46.11 |
| 1.85 | 15.85 | 193.88 | -12.51 | -63.00 | | 1.85 | 14.05 | 155.51 | -9.37 | -47.25 |
| 1.90 | 15.58 | 212.00 | -12.46 | -64.58 | | 1.90 | 13.76 | 169.46 | -9.23 | -48.43 |
| 1.95 | 15.34 | 231.52 | -12.41 | -66.21 | | 1.95 | 13.51 | 184.47 | -9.11 | -49.66 |
| 2.00 | 15.12 | 252.49 | -12.38 | -67.88 | | 2.00 | 13.28 | 200.61 | -9.00 | -50.91 |

**Tabla C.6** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|
| 0.50 | 243.84 | 15.24 | -72.00 | -12.75 |
| 0.55 | 177.24 | 16.22 | -65.79 | -13.10 |
| 0.60 | 134.32 | 17.41 | -61.24 | -13.56 |
| 0.65 | 105.49 | 18.83 | -56.81 | -14.14 |
| 0.70 | 85.42 | 20.51 | -48.98 | -14.88 |
| 0.75 | 70.99 | 22.46 | -42.67 | -15.80 |
| 0.80 | 60.31 | 24.70 | -37.50 | -16.92 |
| 0.85 | 52.19 | 27.25 | -33.22 | -18.26 |
| 0.90 | 45.87 | 30.09 | -29.63 | -19.87 |
| 0.95 | 40.84 | 33.26 | -26.59 | -21.77 |
| 1.00 | 36.77 | 36.77 | -24.00 | -24.00 |
| 1.05 | 33.42 | 40.63 | -21.87 | -26.46 |
| 1.10 | 30.65 | 44.87 | -20.20 | -29.04 |
| 1.15 | 28.32 | 49.54 | -18.86 | -31.74 |
| 1.20 | 26.37 | 54.67 | -17.79 | -34.56 |
| 1.25 | 24.70 | 60.31 | -16.92 | -37.50 |
| 1.30 | 23.29 | 66.52 | -16.20 | -40.56 |
| 1.35 | 22.08 | 73.34 | -15.61 | -43.74 |
| 1.40 | 21.04 | 80.82 | -15.12 | -47.04 |
| 1.45 | 20.14 | 89.02 | -14.71 | -50.46 |
| 1.50 | 19.36 | 98.01 | -14.37 | -54.00 |
| 1.55 | 18.68 | 107.83 | -14.08 | -57.66 |
| 1.60 | 18.09 | 118.54 | -13.83 | -59.49 |
| 1.65 | 17.57 | 130.21 | -13.62 | -60.78 |
| 1.70 | 17.11 | 142.89 | -13.44 | -62.18 |
| 1.75 | 16.70 | 156.64 | -13.28 | -63.65 |
| 1.80 | 16.34 | 171.54 | -13.14 | -65.20 |
| 1.85 | 16.02 | 187.64 | -13.02 | -66.82 |
| 1.90 | 15.73 | 205.01 | -12.92 | -68.49 |
| 1.95 | 15.47 | 223.73 | -12.83 | -70.22 |
| 2.00 | 15.24 | 243.84 | -12.75 | -72.00 |

**Tabla C.7** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 19.58 | 12.71 | -- | -- | | 0.50 | 164.85 | 8.09 | -- | -- |
| 0.55 | 17.17 | 14.36 | -- | -- | | 0.55 | 137.25 | 8.16 | -- | -- |
| 0.60 | 15.37 | 16.30 | -- | -- | | 0.60 | 115.75 | 8.24 | -- | -- |
| 0.65 | 14.00 | 18.52 | -- | -- | | 0.65 | 98.76 | 8.36 | -- | -- |
| 0.70 | 12.94 | 21.01 | -- | -- | | 0.70 | 85.14 | 8.49 | -- | -- |
| 0.75 | 12.10 | 23.77 | -- | -- | | 0.75 | 74.09 | 8.65 | -- | -- |
| 0.80 | 11.43 | 26.79 | -- | -- | | 0.80 | 65.01 | 8.83 | -- | -- |
| 0.85 | 10.88 | 30.07 | -- | -- | | 0.85 | 57.49 | 9.03 | -- | -- |
| 0.90 | 10.44 | 33.61 | -- | -- | | 0.90 | 51.21 | 9.25 | -- | -- |
| 0.95 | 10.07 | 37.39 | -- | -- | | 0.95 | 45.92 | 9.50 | -- | -- |
| 1.00 | 9.77 | 41.42 | -- | -- | | 1.00 | 41.42 | 9.77 | -- | -- |
| 1.05 | 9.51 | 45.68 | -- | -- | | 1.05 | 37.58 | 10.06 | -- | -- |
| 1.10 | 9.30 | 50.18 | -- | -- | | 1.10 | 34.28 | 10.37 | -- | -- |
| 1.15 | 9.12 | 54.91 | -- | -- | | 1.15 | 31.43 | 10.70 | -- | -- |
| 1.20 | 8.96 | 59.85 | -- | -- | | 1.20 | 28.95 | 11.05 | -- | -- |
| 1.25 | 8.83 | 65.01 | -- | -- | | 1.25 | 26.79 | 11.43 | -- | -- |
| 1.30 | 8.72 | 70.39 | -- | -- | | 1.30 | 24.90 | 11.82 | -- | -- |
| 1.35 | 8.62 | 75.97 | -- | -- | | 1.35 | 23.24 | 12.24 | -- | -- |
| 1.40 | 8.53 | 81.75 | -- | -- | | 1.40 | 21.77 | 12.68 | -- | -- |
| 1.45 | 8.46 | 87.72 | -- | -- | | 1.45 | 20.47 | 13.14 | -- | -- |
| 1.50 | 8.40 | 93.89 | -- | -- | | 1.50 | 19.32 | 13.62 | -- | -- |
| 1.55 | 8.34 | 100.24 | -- | -- | | 1.55 | 18.29 | 14.12 | -- | -- |
| 1.60 | 8.30 | 106.77 | -- | -- | | 1.60 | 17.37 | 14.64 | -- | -- |
| 1.65 | 8.26 | 113.48 | -- | -- | | 1.65 | 16.55 | 15.19 | -- | -- |
| 1.70 | 8.22 | 120.35 | -- | -- | | 1.70 | 15.82 | 15.75 | -- | -- |
| 1.75 | 8.19 | 127.39 | -- | -- | | 1.75 | 15.16 | 16.34 | -- | -- |
| 1.80 | 8.16 | 134.59 | -- | -- | | 1.80 | 14.57 | 16.94 | -- | -- |
| 1.85 | 8.14 | 141.94 | -- | -- | | 1.85 | 14.03 | 17.57 | -- | -- |
| 1.90 | 8.12 | 149.44 | -- | -- | | 1.90 | 13.55 | 18.22 | -- | -- |
| 1.95 | 8.11 | 157.08 | -- | -- | | 1.95 | 13.11 | 18.89 | -- | -- |
| 2.00 | 8.09 | 164.87 | -- | -- | | 2.00 | 12.71 | 19.58 | -- | -- |

**Tabla C.8** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 26.32 | 18.79 | -- | -3.40 | | 0.50 | 207.90 | 8.00 | -33.10 | -- |
| 0.55 | 22.20 | 20.37 | -- | -3.73 | | 0.55 | 166.58 | 8.06 | -26.99 | -- |
| 0.60 | 19.19 | 22.20 | -- | -4.10 | | 0.60 | 136.56 | 8.27 | -22.50 | -- |
| 0.65 | 16.96 | 24.31 | -- | -4.50 | | 0.65 | 114.14 | 8.48 | -19.09 | -- |
| 0.70 | 15.26 | 26.69 | -- | -4.95 | | 0.70 | 97.00 | 8.69 | -16.46 | -- |
| 0.75 | 13.95 | 29.36 | -- | -5.44 | | 0.75 | 83.65 | 8.93 | -14.38 | -- |
| 0.80 | 12.92 | 32.31 | -- | -5.97 | | 0.80 | 73.07 | 9.18 | -12.71 | -- |
| 0.85 | 12.11 | 35.56 | -- | -6.54 | | 0.85 | 64.56 | 9.46 | -11.35 | -- |
| 0.90 | 11.46 | 39.12 | -- | -7.15 | | 0.90 | 57.63 | 9.78 | -10.23 | -- |
| 0.95 | 10.93 | 42.98 | -- | -7.81 | | 0.95 | 51.92 | 10.12 | -9.30 | -- |
| 1.00 | 10.49 | 47.16 | -- | -8.51 | | 1.00 | 47.16 | 10.49 | -8.51 | -- |
| 1.05 | 10.13 | 51.67 | -- | -9.26 | | 1.05 | 43.17 | 10.91 | -7.84 | -- |
| 1.10 | 9.83 | 56.51 | -- | -10.05 | | 1.10 | 39.80 | 11.35 | -7.27 | -- |
| 1.15 | 9.58 | 61.68 | -- | -10.89 | | 1.15 | 36.92 | 11.84 | -6.77 | -- |
| 1.20 | 9.37 | 67.20 | -- | -11.78 | | 1.20 | 34.44 | 12.36 | -6.34 | -- |
| 1.25 | 9.18 | 73.07 | -- | -12.71 | | 1.25 | 32.31 | 12.92 | -5.97 | -- |
| 1.30 | 9.02 | 79.30 | -- | -13.70 | | 1.30 | 30.46 | 13.53 | -5.64 | -- |
| 1.35 | 8.88 | 85.89 | -- | -14.73 | | 1.35 | 28.84 | 14.17 | -5.35 | -- |
| 1.40 | 8.76 | 92.86 | -- | -15.82 | | 1.40 | 27.42 | 14.85 | -5.09 | -- |
| 1.45 | 8.65 | 100.20 | -- | -16.95 | | 1.45 | 26.18 | 15.58 | -4.86 | -- |
| 1.50 | 8.55 | 107.93 | -- | -18.14 | | 1.50 | 25.07 | 16.34 | -4.65 | -- |
| 1.55 | 8.46 | 116.05 | -- | -19.39 | | 1.55 | 24.09 | 17.15 | -4.46 | -- |
| 1.60 | 8.37 | 124.57 | -- | -20.68 | | 1.60 | 23.22 | 18.00 | -4.30 | -- |
| 1.65 | 8.29 | 133.49 | -- | -22.03 | | 1.65 | 22.45 | 18.89 | -4.14 | -- |
| 1.70 | 8.22 | 142.83 | -- | -23.44 | | 1.70 | 21.75 | 19.82 | -4.01 | -- |
| 1.75 | 8.15 | 152.58 | -- | -24.91 | | 1.75 | 21.12 | 20.80 | -3.88 | -- |
| 1.80 | 8.09 | 162.76 | -- | -26.43 | | 1.80 | 20.56 | 21.82 | -3.77 | -- |
| 1.85 | 8.02 | 173.39 | -- | -28.01 | | 1.85 | 20.05 | 22.88 | -3.66 | -- |
| 1.90 | 8.00 | 184.44 | -- | -29.64 | | 1.90 | 19.59 | 23.98 | -3.57 | -- |
| 1.95 | 8.00 | 195.94 | -- | -31.34 | | 1.95 | 19.17 | 25.13 | -3.48 | -- |
| 2.00 | 8.00 | 207.90 | -- | -33.10 | | 2.00 | 18.79 | 26.32 | -3.40 | -- |

**Tabla C.9** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 21.43 | 14.50 | -8.63 | -- | | 0.50 | 194.33 | 10.49 | -- | -8.00 |
| 0.55 | 19.11 | 16.57 | -8.40 | -- | | 0.55 | 161.71 | 10.47 | -- | -8.00 |
| 0.60 | 17.36 | 18.95 | -8.25 | -- | | 0.60 | 136.37 | 10.50 | -- | -8.00 |
| 0.65 | 16.03 | 21.65 | -8.14 | -- | | 0.65 | 116.39 | 10.56 | -- | -7.98 |
| 0.70 | 14.98 | 24.67 | -8.06 | -- | | 0.70 | 100.37 | 10.66 | -- | -7.95 |
| 0.75 | 14.16 | 27.98 | -8.00 | -- | | 0.75 | 87.39 | 10.79 | -- | -7.93 |
| 0.80 | 13.49 | 31.60 | -7.96 | -- | | 0.80 | 76.73 | 10.95 | -- | -7.92 |
| 0.85 | 12.96 | 35.51 | -7.93 | -- | | 0.85 | 67.88 | 11.14 | -- | -7.91 |
| 0.90 | 12.52 | 39.70 | -7.92 | -- | | 0.90 | 60.49 | 11.35 | -- | -7.90 |
| 0.95 | 12.15 | 44.18 | -7.90 | -- | | 0.95 | 54.25 | 11.59 | -- | -7.90 |
| 1.00 | 11.85 | 48.94 | -7.90 | -- | | 1.00 | 48.94 | 11.85 | -- | -7.90 |
| 1.05 | 11.60 | 53.98 | -7.90 | -- | | 1.05 | 44.40 | 12.14 | -- | -7.90 |
| 1.10 | 11.40 | 59.28 | -7.90 | -- | | 1.10 | 40.50 | 12.45 | -- | -7.91 |
| 1.15 | 11.22 | 64.84 | -7.90 | -- | | 1.15 | 37.11 | 12.77 | -- | -7.93 |
| 1.20 | 11.08 | 70.65 | -7.91 | -- | | 1.20 | 34.17 | 13.12 | -- | -7.94 |
| 1.25 | 10.95 | 76.72 | -7.92 | -- | | 1.25 | 31.60 | 13.49 | -- | -7.96 |
| 1.30 | 10.85 | 83.04 | -7.93 | -- | | 1.30 | 29.34 | 13.89 | -- | -7.98 |
| 1.35 | 10.77 | 89.60 | -7.94 | -- | | 1.35 | 27.34 | 14.30 | -- | -8.01 |
| 1.40 | 10.70 | 96.39 | -7.95 | -- | | 1.40 | 25.58 | 14.73 | -- | -8.04 |
| 1.45 | 10.64 | 103.41 | -7.96 | -- | | 1.45 | 24.02 | 15.18 | -- | -8.07 |
| 1.50 | 10.59 | 110.66 | -7.97 | -- | | 1.50 | 22.62 | 15.65 | -- | -8.11 |
| 1.55 | 10.55 | 118.13 | -7.98 | -- | | 1.55 | 21.38 | 16.14 | -- | -8.14 |
| 1.60 | 10.52 | 125.81 | -7.99 | -- | | 1.60 | 20.26 | 16.65 | -- | -8.19 |
| 1.65 | 10.50 | 133.70 | -8.00 | -- | | 1.65 | 19.26 | 17.18 | -- | -8.23 |
| 1.70 | 10.49 | 141.79 | -8.00 | -- | | 1.70 | 18.36 | 17.73 | -- | -8.28 |
| 1.75 | 10.48 | 150.09 | -8.00 | -- | | 1.75 | 17.55 | 18.30 | -- | -8.33 |
| 1.80 | 10.47 | 158.57 | -8.00 | -- | | 1.80 | 16.81 | 18.89 | -- | -8.38 |
| 1.85 | 10.47 | 167.24 | -8.00 | -- | | 1.85 | 16.15 | 19.50 | -- | -8.44 |
| 1.90 | 10.47 | 176.11 | -8.00 | -- | | 1.90 | 15.55 | 20.12 | -- | -8.50 |
| 1.95 | 10.48 | 185.14 | -8.00 | -- | | 1.95 | 15.00 | 20.77 | -- | -8.56 |
| 2.00 | 10.49 | 194.34 | -8.00 | -- | | 2.00 | 14.50 | 21.43 | -- | -8.63 |

**Tabla C.10** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 23.60 | 15.85 | -11.21 | -- | | 0.50 | 217.25 | 12.14 | -- | -12.00 |
| 0.55 | 21.24 | 18.16 | -11.18 | -- | | 0.55 | 179.79 | 12.19 | -- | -12.00 |
| 0.60 | 19.48 | 20.81 | -11.19 | -- | | 0.60 | 151.06 | 12.28 | -- | -12.00 |
| 0.65 | 18.12 | 23.80 | -11.24 | -- | | 0.65 | 128.55 | 12.39 | -- | -12.00 |
| 0.70 | 17.06 | 27.11 | -11.29 | -- | | 0.70 | 110.63 | 12.52 | -- | -11.96 |
| 0.75 | 16.22 | 30.75 | -11.36 | -- | | 0.75 | 96.17 | 12.69 | -- | -11.92 |
| 0.80 | 15.54 | 34.72 | -11.43 | -- | | 0.80 | 84.36 | 12.87 | -- | -11.88 |
| 0.85 | 14.99 | 39.01 | -11.49 | -- | | 0.85 | 74.59 | 13.08 | -- | -11.83 |
| 0.90 | 14.54 | 43.61 | -11.56 | -- | | 0.90 | 66.44 | 13.32 | -- | -11.78 |
| 0.95 | 14.16 | 48.52 | -11.62 | -- | | 0.95 | 59.57 | 13.57 | -- | -11.72 |
| 1.00 | 13.85 | 53.75 | -11.67 | -- | | 1.00 | 53.75 | 13.85 | -- | -11.67 |
| 1.05 | 13.58 | 59.27 | -11.72 | -- | | 1.05 | 48.76 | 14.14 | -- | -11.62 |
| 1.10 | 13.36 | 65.10 | -11.77 | -- | | 1.10 | 44.48 | 14.46 | -- | -11.57 |
| 1.15 | 13.17 | 71.23 | -11.81 | -- | | 1.15 | 40.77 | 14.80 | -- | -11.52 |
| 1.20 | 13.01 | 77.65 | -11.85 | -- | | 1.20 | 37.54 | 15.16 | -- | -11.47 |
| 1.25 | 12.87 | 84.36 | -11.88 | -- | | 1.25 | 34.72 | 15.54 | -- | -11.43 |
| 1.30 | 12.76 | 91.36 | -11.91 | -- | | 1.30 | 32.24 | 15.94 | -- | -11.39 |
| 1.35 | 12.65 | 98.64 | -11.93 | -- | | 1.35 | 30.06 | 16.36 | -- | -11.35 |
| 1.40 | 12.57 | 106.19 | -11.95 | -- | | 1.40 | 28.12 | 16.80 | -- | -11.31 |
| 1.45 | 12.49 | 114.02 | -11.97 | -- | | 1.45 | 26.40 | 17.26 | -- | -11.28 |
| 1.50 | 12.43 | 122.13 | -11.99 | -- | | 1.50 | 24.87 | 17.74 | -- | -11.25 |
| 1.55 | 12.37 | 130.50 | -12.00 | -- | | 1.55 | 23.49 | 18.24 | -- | -11.23 |
| 1.60 | 12.33 | 139.13 | -12.00 | -- | | 1.60 | 22.26 | 18.75 | -- | -11.21 |
| 1.65 | 12.29 | 148.03 | -12.00 | -- | | 1.65 | 21.16 | 19.29 | -- | -11.20 |
| 1.70 | 12.25 | 157.18 | -12.00 | -- | | 1.70 | 20.16 | 19.85 | -- | -11.18 |
| 1.75 | 12.23 | 166.59 | -12.00 | -- | | 1.75 | 19.26 | 20.43 | -- | -11.18 |
| 1.80 | 12.20 | 176.24 | -12.00 | -- | | 1.80 | 18.44 | 21.02 | -- | -11.17 |
| 1.85 | 12.18 | 186.14 | -12.00 | -- | | 1.85 | 17.70 | 21.64 | -- | -11.18 |
| 1.90 | 12.17 | 196.27 | -12.00 | -- | | 1.90 | 17.03 | 22.27 | -- | -11.18 |
| 1.95 | 12.15 | 206.65 | -12.00 | -- | | 1.95 | 16.41 | 22.93 | -- | -11.20 |
| 2.00 | 12.14 | 217.26 | -12.00 | -- | | 2.00 | 15.85 | 23.60 | -- | -11.21 |

**Tabla C.11** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 25.99 | 19.18 | -11.76 | -3.99 | | 0.50 | 232.67 | 10.24 | -49.59 | -8.00 |
| 0.55 | 22.31 | 21.00 | -10.72 | -4.52 | | 0.55 | 191.06 | 10.24 | -40.89 | -8.00 |
| 0.60 | 19.65 | 23.22 | -9.97 | -5.12 | | 0.60 | 159.34 | 10.24 | -34.30 | -7.97 |
| 0.65 | 17.67 | 25.84 | -9.43 | -5.79 | | 0.65 | 134.73 | 10.41 | -29.18 | -7.94 |
| 0.70 | 16.19 | 28.87 | -9.04 | -6.54 | | 0.70 | 115.29 | 10.59 | -25.14 | -7.92 |
| 0.75 | 15.05 | 32.28 | -8.74 | -7.35 | | 0.75 | 99.73 | 10.79 | -21.89 | -7.92 |
| 0.80 | 14.16 | 36.09 | -8.52 | -8.23 | | 0.80 | 87.12 | 11.00 | -19.25 | -7.93 |
| 0.85 | 13.46 | 40.28 | -8.36 | -9.18 | | 0.85 | 76.79 | 11.23 | -17.07 | -7.94 |
| 0.90 | 12.91 | 44.85 | -8.23 | -10.20 | | 0.90 | 68.24 | 11.49 | -15.26 | -7.98 |
| 0.95 | 12.46 | 49.80 | -8.14 | -11.29 | | 0.95 | 61.11 | 11.78 | -13.74 | -8.00 |
| 1.00 | 12.09 | 55.11 | -8.07 | -12.44 | | 1.00 | 55.11 | 12.09 | -12.44 | -8.07 |
| 1.05 | 11.79 | 60.80 | -8.00 | -13.67 | | 1.05 | 50.04 | 12.44 | -11.34 | -8.14 |
| 1.10 | 11.54 | 66.85 | -7.98 | -14.96 | | 1.10 | 45.72 | 12.82 | -10.39 | -8.22 |
| 1.15 | 11.33 | 73.25 | -7.96 | -16.32 | | 1.15 | 42.02 | 13.23 | -9.57 | -8.31 |
| 1.20 | 11.15 | 80.01 | -7.94 | -17.75 | | 1.20 | 38.84 | 13.68 | -8.85 | -8.41 |
| 1.25 | 11.00 | 87.12 | -7.93 | -19.25 | | 1.25 | 36.09 | 14.16 | -8.23 | -8.52 |
| 1.30 | 10.87 | 94.57 | -7.92 | -20.81 | | 1.30 | 33.70 | 14.68 | -7.68 | -8.65 |
| 1.35 | 10.75 | 102.36 | -7.92 | -22.44 | | 1.35 | 31.62 | 15.24 | -7.19 | -8.79 |
| 1.40 | 10.65 | 110.50 | -7.92 | -24.14 | | 1.40 | 29.80 | 15.83 | -6.76 | -8.95 |
| 1.45 | 10.55 | 118.96 | -7.93 | -25.90 | | 1.45 | 28.21 | 16.46 | -6.38 | -9.11 |
| 1.50 | 10.47 | 127.75 | -7.93 | -27.73 | | 1.50 | 26.81 | 17.13 | -6.03 | -9.29 |
| 1.55 | 10.39 | 136.86 | -7.94 | -29.62 | | 1.55 | 25.57 | 17.84 | -5.73 | -9.48 |
| 1.60 | 10.32 | 146.29 | -7.95 | -31.58 | | 1.60 | 24.48 | 18.59 | -5.45 | -9.68 |
| 1.65 | 10.25 | 156.03 | -7.96 | -33.61 | | 1.65 | 23.51 | 19.37 | -5.20 | -9.90 |
| 1.70 | 10.24 | 166.08 | -7.97 | -35.70 | | 1.70 | 22.66 | 20.20 | -4.97 | -10.13 |
| 1.75 | 10.24 | 176.44 | -7.98 | -37.85 | | 1.75 | 21.90 | 21.07 | -4.77 | -10.37 |
| 1.80 | 10.24 | 187.10 | -8.00 | -40.07 | | 1.80 | 21.22 | 21.97 | -4.58 | -10.62 |
| 1.85 | 10.24 | 198.05 | -8.00 | -42.36 | | 1.85 | 20.62 | 22.91 | -4.41 | -10.89 |
| 1.90 | 10.24 | 209.30 | -8.00 | -44.70 | | 1.90 | 20.08 | 23.90 | -4.26 | -11.16 |
| 1.95 | 10.24 | 220.83 | -8.00 | -47.11 | | 1.95 | 19.61 | 24.92 | -4.12 | -11.46 |
| 2.00 | 10.24 | 232.64 | -8.00 | -49.59 | | 2.00 | 19.18 | 25.99 | -3.99 | -11.76 |

**Tabla C.12** (condición de borde: ver croquis en el PDF; no está en el texto)

| Ly/Lx | Fx | Fy | Sx | Sy | | Ly/Lx | Fx | Fy | Sx | Sy |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.50 | 27.22 | 19.64 | -13.63 | -4.93 | | 0.50 | 235.85 | 12.00 | -69.45 | -12.00 |
| 0.55 | 23.64 | 21.80 | -12.85 | -5.75 | | 0.55 | 197.20 | 12.00 | -57.67 | -12.00 |
| 0.60 | 21.07 | 24.41 | -12.35 | -6.67 | | 0.60 | 166.81 | 12.16 | -48.61 | -11.98 |
| 0.65 | 19.18 | 27.44 | -12.03 | -7.69 | | 0.65 | 142.59 | 12.35 | -41.49 | -11.94 |
| 0.70 | 17.76 | 30.91 | -11.83 | -8.81 | | 0.70 | 123.08 | 12.53 | -35.81 | -11.90 |
| 0.75 | 16.68 | 34.79 | -11.71 | -10.03 | | 0.75 | 107.18 | 12.71 | -31.21 | -11.85 |
| 0.80 | 15.84 | 39.07 | -11.64 | -11.35 | | 0.80 | 94.10 | 12.91 | -27.44 | -11.80 |
| 0.85 | 15.19 | 43.75 | -11.61 | -12.77 | | 0.85 | 83.25 | 13.13 | -24.31 | -11.75 |
| 0.90 | 14.67 | 48.82 | -11.60 | -14.28 | | 0.90 | 74.17 | 13.36 | -21.69 | -11.70 |
| 0.95 | 14.25 | 54.25 | -11.62 | -15.89 | | 0.95 | 66.53 | 13.63 | -19.47 | -11.67 |
| 1.00 | 13.92 | 60.05 | -11.64 | -17.58 | | 1.00 | 60.05 | 13.92 | -17.58 | -11.64 |
| 1.05 | 13.64 | 66.20 | -11.66 | -19.38 | | 1.05 | 54.52 | 14.24 | -15.96 | -11.62 |
| 1.10 | 13.41 | 72.69 | -11.70 | -21.26 | | 1.10 | 49.78 | 14.59 | -14.56 | -11.61 |
| 1.15 | 13.22 | 79.51 | -11.73 | -23.23 | | 1.15 | 45.69 | 14.97 | -13.35 | -11.61 |
| 1.20 | 13.05 | 86.65 | -11.76 | -25.29 | | 1.20 | 42.15 | 15.39 | -12.29 | -11.62 |
| 1.25 | 12.91 | 94.10 | -11.79 | -27.44 | | 1.25 | 39.07 | 15.84 | -11.35 | -11.64 |
| 1.30 | 12.79 | 101.85 | -11.83 | -29.67 | | 1.30 | 36.39 | 16.33 | -10.53 | -11.68 |
| 1.35 | 12.68 | 109.89 | -11.86 | -32.00 | | 1.35 | 34.04 | 16.86 | -9.80 | -11.73 |
| 1.40 | 12.58 | 118.20 | -11.88 | -34.40 | | 1.40 | 31.98 | 17.42 | -9.15 | -11.79 |
| 1.45 | 12.49 | 126.79 | -11.91 | -36.89 | | 1.45 | 30.16 | 18.02 | -8.57 | -11.86 |
| 1.50 | 12.41 | 135.63 | -11.93 | -39.46 | | 1.50 | 28.55 | 18.66 | -8.05 | -11.95 |
| 1.55 | 12.33 | 144.71 | -11.95 | -42.11 | | 1.55 | 27.13 | 19.34 | -7.59 | -12.06 |
| 1.60 | 12.26 | 154.04 | -11.96 | -44.84 | | 1.60 | 25.87 | 20.05 | -7.17 | -12.17 |
| 1.65 | 12.19 | 163.58 | -11.98 | -47.66 | | 1.65 | 24.75 | 20.81 | -6.79 | -12.30 |
| 1.70 | 12.12 | 173.34 | -11.99 | -50.54 | | 1.70 | 23.75 | 21.60 | -6.44 | -12.45 |
| 1.75 | 12.05 | 183.32 | -11.99 | -53.51 | | 1.75 | 22.86 | 22.44 | -6.13 | -12.61 |
| 1.80 | 12.00 | 193.47 | -12.00 | -56.55 | | 1.80 | 22.07 | 23.32 | -5.85 | -12.78 |
| 1.85 | 12.00 | 203.82 | -12.00 | -59.66 | | 1.85 | 21.36 | 24.23 | -5.59 | -12.97 |
| 1.90 | 12.00 | 214.33 | -12.00 | -62.85 | | 1.90 | 20.72 | 25.19 | -5.35 | -13.18 |
| 1.95 | 12.00 | 225.01 | -12.00 | -66.12 | | 1.95 | 20.16 | 26.19 | -5.13 | -13.39 |
| 2.00 | 12.00 | 235.84 | -12.00 | -69.45 | | 2.00 | 19.65 | 27.22 | -4.93 | -13.63 |


---

## 13. Tramos del texto extraído corruptos o ilegibles

| Lugar | Problema |
|---|---|
| Art. 118 a), b) | Cantidades de barras por camada con estribos ø3/8" desordenadas («3 ø3/8" … ø1" o menores»; en b) se perdió el número que acompaña a «ø1" o menores»). |
| Art. 85, Ec. (42) | Fórmula reconstruida como hmin = ln/(30 + 3·β); verificar en el PDF. |
| Art. 221-222, Ec. (101), (104), (105) | Reacciones de losas sobre apoyos largos: (101) reconstruida; (104) y (105) ilegibles. |
| Art. 126 e), Ec. (60) | ssk reconstruida como 1000·Ab/(d − 76). |
| Art. 360, Fig. 45 | «Armadura mínima de zapatas de muros» es una figura; sus valores no están en el texto. |
| Anexo 4, Tablas C.1-C.12 | Croquis de condiciones de borde ausentes; los valores numéricos sí están y se validaron por estructura. |
| Anexo 5, Ec. (5.5) | Momento balanceado reconstruido; verificar signos y coeficientes en el PDF. |
| Anexos 6 y 7 | Diagramas E.1-E.16 y F.1-F.8 son gráficos; no hay datos en el texto. |
| Todas las figuras (Fig. 1-48) | Solo aparece el título; el contenido gráfico (ganchos, camellas, zonas de confinamiento, secciones críticas) no está. |

---

## 14. No lo trata el R-033 (o remite a otro documento)

- **Valores de cargas vivas, sismo y viento**: remite al Título 1 de la Unidad 5 «Cargas Mínimas» y, transitoriamente, al Reglamento M-001 (Art. 7, 46, 54, 56). El coeficiente Aa de la Ec. (156) no se da.
- **Diseño de muros de bloques (mampostería)**, sus espesores, aplastamiento y vigas de coronación: remite al «Reglamento para Diseño y Construcción de Mampostería Estructural» (Art. 10 (25), 94 b), 95, 246).
- **Estudio de suelos y capacidad portante qa**: remite al Reglamento de Geotecnia (Art. 14, 334, 368).
- **Fundaciones profundas (pilotes, pilas, cajones)**: fuera del alcance, remite al ACI (Art. 326).
- **Tolerancias dimensionales de la construcción** (sección, verticalidad, nivel, planitud): no fijadas; solo tolerancias de d, recubrimiento y dobleces (Tabla 9, Art. 417-418); casos no cubiertos → ACI 117 (Art. 4 a)).
- **Longitud de desarrollo en función de f'c, recubrimiento, posición de la barra o revestimiento**: solo valores fijos 50·db recto y 25·db con gancho (Art. 33), salvo dentro de nudos (Art. 285). No hay empalmes clase A/B ni factores de modificación; no hay porcentaje máximo de barras empalmadas en vigas (sí en losas y columnas).
- **Cálculo de deflexiones** cuando no se cumplen los espesores mínimos: remite a ACI 318 §9.5 y Tabla 9.5(b) (Art. 87).
- **Armadura de cortante en losas**: fuera del alcance; remite a ACI 318 (Art. 194).
- **Losas planas sin vigas, losas postensadas, prefabricadas, Hollow Core, «Doble T»**: no cubiertas (Art. 10 (51), Art. 163).
- **Espesor mínimo absoluto de losas macizas en una dirección**: solo relativo a la luz (Tabla 4); el valor absoluto (10/12 cm) se da solo para dos direcciones (Art. 85). Losas nervadas: losa superior ≥ 5 cm (Art. 165 c)).
- **Diámetro mínimo de barra en vigas y losas**: no se fija (solo en columnas, Art. 266 d), y estribos ≥ ø3/8" salvo Art. 273 a)).
- **Escaleras**: sin espesor mínimo, cuantías, apoyos ni detalles propios; solo carga de terminaciones 175 kg/m² (Art. 53) y su condición de elemento no sismorresistente (Art. 92 a)).
- **Muros de contención**: sin método de diseño (empujes, drenaje, estabilidad al vuelco/deslizamiento); solo combinaciones con H (Art. 57, 58) y datos requeridos del informe de suelos (Art. 14 c)).
- **Cisternas y piscinas**: sin espesor mínimo, cuantía específica, control de fisuración ni juntas estancas; solo combinaciones con F, requisito de hormigón poco permeable si se especifica (Tabla 11) y Art. 92 b).
- **Control de fisuración / ancho de grietas / separación máxima de barras en vigas por fisuración**: no se trata (salvo la piel del Art. 125 y 126 e)).
- **Recubrimientos numéricos para ambientes agresivos o marinos**: solo dice «mayores» (Art. 40); da f'c y a/c (Tabla 11) pero no el recubrimiento.
- **Resistencia al fuego** (recubrimientos o dimensiones por fuego): no se trata.
- **Durabilidad frente a sulfatos, reacción álcali-agregado, contenido máximo de cloruros**: no se trata.
- **Pedestales, dados sobre zapatas, anclajes de pernos e insertos**: solo definición de pedestal (Art. 10 (60)); sin dimensiones ni diseño.
- **Relación mínima canto/vuelo de zapatas, zapatas excéntricas de lindero, zapatas escalonadas o inclinadas**: no se tratan (solo espesor y dimensión mínimos y sección crítica).
- **Losa de piso sobre terreno (contrapiso), pavimentos**: solo slump, curado y desencofrado (Tablas 10, 13, 14); sin espesor ni armadura.
- **Vigas de amarre/coronación sobre muros de bloques de viviendas**: no aparecen como tales (solo vigas de arrostramiento de cimentación, Art. 370-377, y dinteles Art. 95, 96, 114).
- **Análisis de pandeo global en sistemas desplazables** fuera del caso ≤ 3 pisos: remite a ACI 318 cap. 10.10 (Art. 253).
- **Hormigón de f'c < 180, hormigón ciclópeo, hormigón liviano, aditivos (salvo ASTM C 494)**: no se tratan.
- **Curado en clima caliente, tiempo de curado según temperatura, protección contra lluvia**: no se trata (solo Tabla 13).
- **Reglas de detallado gráfico (ACI 315), planos de taller**: remite a ACI 315 (Art. 4 d)).
- **Requisitos para edificios de más de 5 pisos o más de 20 m**: fuera del alcance (Art. 3 b)); ACI 318 completo (Art. 4).
