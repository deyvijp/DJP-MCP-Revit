---
nombre: r027-mamposteria-r001-sismico
siempre: no
cuando: muros de bloques, mampostería reforzada, columnas y vigas de amarre, huecos en muros; zona sísmica, aceleraciones Ss/S1, tipo de suelo, factor R, derivas, cargas vivas y pesos; citar R-027 o R-001
---
Extracto de dos reglamentos del MOPC (República Dominicana) leídos de los PDF oficiales en /opt/revit/NORMAS: R-027 «Mampostería estructural» y R-001 «Análisis y diseño sísmico de estructuras». Cada valor lleva su artículo o tabla. Puerto Plata es Zona sísmica I y Santo Domingo Zona II (R-001 Tabla 2). Lo que no aparece, no lo tratan (sección final).

# Extracto normativo para vivienda de 1 a 3 niveles en República Dominicana
## R-027 «Mampostería Estructural» (Decreto 280-07, SEOPC 2007) y R-001 «Análisis y Diseño Sísmico de Estructuras» (Decreto 201-11, MOPC 2011)

Fuente: texto extraído de los PDF (`r027.txt`, `r001.txt`). Solo se recoge lo que dice el texto. Los tramos donde la extracción llegó corrupta (fórmulas convertidas en «sopa de símbolos», tablas desalineadas, figuras perdidas) se marcan con **[TEXTO CORRUPTO]** y, cuando la fórmula se pudo reconstruir a partir de los símbolos presentes y verificar contra los ejemplos numéricos del propio reglamento, se indica **[reconstruida y verificada]**.

Convención de citas: «R-027 §N» = artículo/acápite N del R-027; «R-001 Art. N» = artículo N del R-001.

---

# PARTE I — R-027: REGLAMENTO PARA DISEÑO Y CONSTRUCCIÓN DE EDIFICIOS EN MAMPOSTERÍA ESTRUCTURAL

## 1. Alcance, tipos de mampostería y requisitos generales

### 1.1 Campo de aplicación
- Edificios multipisos **no mayores de seis (6) pisos**, cuyos elementos estructurales principales son **muros de mampostería armada** dispuestos en las direcciones principales. — R-027 §1.2.1
- Lo no cubierto se rige por los códigos ACI más recientes: ACI 117, 301, 304, 315, 318, **ACI 530** (mampostería), ASCE 5-02 y **NSR-98 Colombia (Mampostería Estructural)**. — R-027 §1.2.2
- Se permiten otros métodos si el diseñador presenta evidencia; debe adjuntar copia de las normas usadas, cumplir el «Reglamento de Cargas Mínimas» y el detallado de armaduras ACI para ductilidad sísmica. — R-027 §1.2.3 a–c
- Requisitos de aplicación: — R-027 §1.6
  - §1.6.1 Uso: estructuras cuyos elementos resistentes a cargas gravitacionales y laterales sean muros de mampostería estructural armada.
  - §1.6.2 Número de pisos: no más de seis (6).
  - §1.6.3 Sistema: muros de mampostería armada **unidos por un diafragma de losa**.
  - §1.6.4 **Esbeltez máxima H/tb ≤ 30** (puede excederse con análisis de segundo orden).
  - §1.6.5 Aplicación transitoria: se ajusta al Reglamento M-001 de Análisis Sísmico vigente hasta ser sustituido por el Título 1 de la Unidad 5 (Cargas Mínimas).
- Unidades: Sistema Métrico Decimal (MKS). — R-027 §1.7.4

### 1.2 Clasificación de la mampostería (tipos permitidos)
- **Mampostería reforzada**: piezas/bloques de perforación vertical (cámara) unidos con mortero, **reforzados internamente** con barras que cumplen el Artículo 4. — R-027 §1.8.1
- **Mampostería no reforzada**: bloques con o sin perforación vertical que **no cumple la cuantía mínima** de este código; para su diseño se aplica el capítulo 3.3 del ACI 530-02/ASCE 5-02/TMS 402-02. — R-027 §1.8.2
- Comentario: la cuantía mínima se exige «para evitar el uso de mampostería no reforzada, ya que **no está contemplado como opción de diseño en este código**». — R-027 C5
- **Muros con elementos de amarre** («confinados» en el lenguaje corriente): «aquellos que se construyan **rodeados de vigas y columnas**, con el objetivo de aumentar su resistencia a carga axial, flexión y cortante cuando las solicitaciones externas lo ameriten. La resistencia … debe ser evaluada con acción íntegra y monolítica entre columnas, vigas y mampostería». — R-027 §6.1.1
- Comentario: el refuerzo de muros con vigas y columnas de amarre «es práctica común en República Dominicana, ya que ha demostrado un comportamiento sísmico aceptable para construcciones multi-niveles a base de muros de carga». — R-027 C6.1
- Definiciones útiles — R-027 §1.5:
  - Cámaras: huecos del block. Cámaras llenas: huecos del block llenos de hormigón.
  - Columna de amarre: elemento vertical unido íntegramente a la pared, que cumple §6.2.
  - Viga de amarre: elemento horizontal unido íntegramente a la pared, que cumple §6.3.
  - Nudo: intersección perpendicular entre muros.
  - Dado de apoyo: prisma de hormigón armado que distribuye cargas concentradas en el plano del muro.
  - Junta de construcción: interrupción de la colocación del hormigón.
  - Junta de expansión: separación entre porciones adyacentes de la estructura que permite movimientos e impide fisuras (solo se define; sin reglas de separación).
  - Curado: mantener el hormigón a temperatura estable y con humedad **por lo menos los primeros 7 días**.
  - Columna: relación longitud/menor dimensión ≥ 3.

### 1.3 Documentos del proyecto
- Memoria de cálculo con: configuración estructural, descripción del sistema, cargas, materiales y resistencias, resultados de análisis y diseño; justificación de la cimentación. — R-027 §1.7.1
- Informe de mecánica de suelos: tipo de investigación, esfuerzo admisible, características para empujes. — R-027 §1.7.2
- Planos estructurales deben indicar: f'b (block), f'j (mortero), f'cm (hormigón en cámara), fy, cargas vivas y muertas, esfuerzo admisible del terreno, detalles de refuerzo. — R-027 §1.7.3 a–g

## 2. Fundamentos de diseño, factores φ y combinaciones de carga

- Criterio: **U ≤ φ·RN**. — R-027 §2.1
- Factores de reducción de resistencia — R-027 §2.3:

| Solicitación | φ | Cita |
|---|---|---|
| Flexión | 0.80 | §2.3.1 |
| Compresión | 0.65 | §2.3.2 |
| Flexo-compresión | φ = 0.80 − 0.15·Pu/(0.10·f'm·Ab) ≥ 0.65, con Ab = L·tb **[TEXTO CORRUPTO; reconstruida con C2.3 y verificada en ejemplo Muro 3: φ = 0.751]** | §2.3.3 |
| Cortante | 0.60 | §2.3.4 |
| Aplastamiento | 0.65 | §2.3.5 |

- Comentario: en flexo-compresión φ crece linealmente de 0.65 a 0.80 para Pu menores de 0.10·f'm·Ab. — R-027 C2.3

- Combinaciones de carga (reproducidas del «Reglamento de Cargas Mínimas en Edificaciones») — R-027 §2.4.1:
  - Muerta y viva: U = 1.4D; U = 1.2D + 1.6LL
  - Con lluvia en techos: U = 1.2D + 1.6LL + 0.5(R ó Lr); U = 1.2D + 1.0LL + 1.6(R ó Lr)
  - Con viento: U = 1.2D + 1.0LL ± 1.6W + 0.5(R ó Lr); U = 1.2D ± 0.8W + 1.6(R ó Lr); U = 0.9D ± 1.6W
  - **Con sismo: U = 1.2D + 1.0LL ± 1.0E; U = 0.9D ± 1.0E**
  - Con empuje de tierra: U = 1.2D + 1.6LL + 1.6He
  - Con fluidos: U = 1.4D + 1.4F; U = 1.2D + 1.6LL + 1.2F
  - Asentamientos, retracción, temperatura: U = 0.75(1.4D + 1.4T + 1.7LL); U = 1.4(D + T)

## 3. Dimensiones mínimas y cuantía de muros

- **Espesor mínimo de muros de bloques de hormigón usados como sismo-resistentes: 0.20 m (8").** — R-027 §2.2.1
- Puede bajarse a **0.15 m (6")** si la **cuantía de muros Qm en la dirección considerada ≥ 2 %**. — R-027 §2.2.2
- Cuantía de muros (ecs. 2.1 y 2.2): Qmx = Σ(Lx·tb)/Ap ; Qmy = Σ(Ly·tb)/Ap, con Ap = área en planta. **[TEXTO CORRUPTO; reconstruida de los símbolos ΣL, tb, Ap]** — R-027 §2.2.3
- Muros inclinados: ΣL se evalúa con las proyecciones sobre los ejes ortogonales. — R-027 C2.2.3
- Comentario: edificios de mampostería con cuantías ≥ 2 % en ambas direcciones tuvieron buen desempeño (Chile 1985). — R-027 C2.2
- Muros con elementos de amarre: **espesor ≥ 15 cm (6")**. — R-027 §6.1.2
- Muros de contención: espesor bruto ≥ 20 cm. — R-027 §11.3

## 4. Materiales: bloques, mortero, hormigón de cámara, f'm, módulos

### 4.1 Resistencia del block f'b (área bruta, 28 días) — R-027 §2.5.1, Tabla 2.1

| Tipo | Uso | Observación | f'b (kg/cm²) |
|---|---|---|---|
| I | Edificaciones que **no excedan 4 niveles** | Bloques industrializados con control de calidad | **50 – 60** |
| II | Edificaciones mayores a 4 niveles | Bloques industrializados con control de calidad y que por lo menos el **90 %** de las piezas ensayadas cumpla el mínimo del intervalo | **≥ 70** |

- Comentario: la información estadística nacional mostró rangos de resistencia de bloques entre **10 y 65 kg/cm²**. — R-027 C2.5.1

### 4.2 Hormigón en cámara (f'cm) — R-027 §2.5.2, §2.5.3
- **f'cm ≥ 120 kg/cm²** a 28 días; **agregado máximo 1.27 cm (1/2")**.
- **Revenimiento ≥ 8"** (alto revenimiento, sin equipo especializado de vibración).

### 4.3 Mortero de junta (f'j) — R-027 §2.5.4, §2.5.5
- **f'j ≥ 80 kg/cm²**, no requiere ser > 120 kg/cm². Buena plasticidad, consistencia y retención de agua; dosificación recomendada **1:3 (cemento:arena)**.
- Juntas: el mortero cubre totalmente las caras horizontales y verticales; espesor mínimo que permita capa uniforme y alineación; **espesor de junta ≤ 2 cm**.
- Comentario: morteros < 80 kg/cm² dan f'm muy bajos (C2.5.4). Juntas > 2 cm pierden ~15 % de resistencia por cada 1/8" (0.3 cm) de exceso (C2.5.5).

### 4.4 Resistencia a compresión de la mampostería f'm — R-027 §2.5.6

**Tabla 2.2 — f'm (kg/cm²) con mortero f'j = 80 kg/cm²** [tabla llegó desalineada; reordenada y verificada con las relaciones de C2.5.6: f'm/f'b = 0.40, sólidos 56.9 % (6") y 47.9 % (8")]

| f'b (kg/cm²) | Área bruta Ab, 15 cm (6") | Área bruta Ab, 20 cm (8") | Área efectiva Ae, 15 cm (6") | Área efectiva Ae, 20 cm (8") |
|---|---|---|---|---|
| 50 | 20 | 20 | 35 | 42 |
| 60 | 24 | 24 | 42 | 50 |
| 70 | 28 | 28 | 49 | 58 |

**Tabla 2.3 — f'm (kg/cm²) con mortero f'j = 120 kg/cm²** [ídem; relación f'm/f'b ≈ 0.56]

| f'b (kg/cm²) | Ab, 15 cm (6") | Ab, 20 cm (8") | Ae, 15 cm (6") | Ae, 20 cm (8") |
|---|---|---|---|---|
| 50 | 28 | 28 | 49 | 58 |
| 60 | 34 | 34 | 59 | 70 |
| 70 | 39 | 39 | 69 | 81 |

- Se permite interpolación lineal en valores intermedios. — R-027 §2.5.6
- Comentario: porcentaje de sólidos ≈ 56.9 % (bloque 6") y 47.9 % (bloque 8"); f'm/f'b nunca pasó de 0.56 (f'j = 120) ni de 0.40 (f'j = 80). — R-027 C2.5.6
- En los ejemplos del reglamento se usa **f'm = 70 kg/cm² «(Tabla III)»** (bloque 8", f'b = 60, f'j = 120, área efectiva), γm = 1800 kg/m³. — R-027 Ejemplos 1–4
- Para aplastamiento (ecs. 10.1 y 10.2) f'm se toma con relación al **área bruta**. — R-027 §10.5

### 4.5 Módulos — R-027 §2.6
- **Em = 900·f'm** (ec. 2.3). — §2.6.2
- Ev = Em / [2(1+ν)], con **ν = 0.25** (ec. 2.4). — §2.6.3 (ejemplos: Em = 630 230 ton/m², Ev = 252 092 ton/m² para f'm = 70)

## 5. Espesor equivalente (Art. 3) — R-027 Tabla 2.4

Para resistencia y armaduras se usa un espesor equivalente por peso (muro macizo de igual longitud). — R-027 Art. 3

| Espaciamiento de cámaras llenas | Bloque 8" = 20 cm | Bloque 6" = 15 cm |
|---|---|---|
| @ 0.20 m | 7.60" = 19.30 cm | 5.60" = 14.22 cm |
| @ 0.40 m | 5.80" = 14.73 cm | 4.50" = 11.43 cm |
| @ 0.60 m | 5.20" = 13.21 cm | 4.10" = 10.42 cm |
| @ 0.80 m | 4.90" = 12.45 cm | 4.00" = 7.87 cm **(sic)** |

- **Aviso de inconsistencia en el texto**: 4.00" equivale a 10.16 cm, no a 7.87 cm; la Tabla 7.2 (te·Fe para 6" @0.80 y Kp·H = 2.00 m → 9.03 cm) solo es coherente con te = 10.16 cm. El «7.87» parece error del original.
- Comentario: no se distingue el peso volumétrico de bloque, hormigón de cámara y acero. — R-027 C3

## 6. Especificaciones sobre refuerzo (Art. 4)

- Refuerzo vertical: barras redondas **corrugadas**, embebidas en el hormigón de la cámara. — R-027 §4.1.1
- Refuerzo horizontal: barras corrugadas colocadas **en la mitad del espesor** del muro y amarradas al refuerzo vertical. — R-027 §4.1.2
- Cumplir dobleces, solapes y cuantías mínimas del Reglamento. — §4.1.3
- **Armado vertical anclado con gancho estándar de 90° en su fundación.** — R-027 §4.1.4
- Refuerzo horizontal: gancho 90° en intersecciones perpendiculares de muros; gancho 180° en extremos libres. — R-027 §4.1.5
- **Intersecciones de muros y extremos libres: al menos una barra de 3/8" (0.95 cm).** — R-027 §4.1.6
- Desviación horizontal permitida del refuerzo vertical: **≤ 1" por cada 6" de altura**. — R-027 §4.1.7
- **fy: mínimo 2 800 kg/cm² (40 ksi), máximo 4 200 kg/cm² (60 ksi).** — R-027 §4.2.1
- Diámetros — R-027 §4.3:
  - Vertical distribuido: **3/8" ≤ Ø ≤ 3/4"**; **≤ 1/2" si tb < 20 cm (8")**. — §4.3.1 (C4.3.1: fallas de adherencia con > 3/4" en 8" y > 1/2" en 6")
  - Horizontal distribuido: **3/8" ≤ Ø ≤ 1/2"**. — §4.3.2
  - Para resistencia fuera del plano, refuerzo distribuido **≤ 1/2"**. — §4.3.3
- **Espaciamiento máximo del refuerzo vertical en cámaras: 80 cm** (siempre). — R-027 §4.4.1
- **Solape: 30·db, nunca < 30 cm.** — R-027 §4.5.1
- Ganchos de barras longitudinales — R-027 §4.6.1:
  - a. 90° + extensión recta ≥ 12·db, diámetro de doblado 6·db.
  - b. 180° + extensión ≥ 4·db y ≥ 6.0 cm, diámetro de doblado 6·db.
- Ganchos de estribos en elementos de amarre — R-027 §4.6.2:
  - a. 90° + extensión ≥ 6·db, doblado 4·db.
  - b. 135° + extensión ≥ 6·db y ≥ 7.5 cm, doblado 4·db.

## 7. Muros armados en dos direcciones (Art. 5) — refuerzo mínimo horizontal y vertical

- Los muros resistentes a fuerzas laterales deben armarse vertical y horizontalmente y cumplir §5.1–§5.4. — R-027 Art. 5
- **Exención**: §5.1–§5.4 pueden ignorarse si **Vu ≤ 0.25·√f'm·0.8·L·te** (ec. 5.1). **[TEXTO CORRUPTO; reconstruida y verificada: ejemplo Muro 9 → 0.25·√70·0.8·415·19.30 = 13 402 kg]** — R-027 Art. 5
  - Comentario: el límite considera el aporte del refuerzo vertical mínimo más la mampostería. — C5
  - Ejemplo Muro 3 (L = 130 cm, Vu = 2 000 kg < 2 708 kg): «El muro no requiere ρmin horizontal»; Muro 28 alternativa Ø3/8"@20: «puede usarse armado vertical solamente». — Ejemplos 2 y 3
- **Cuantía mínima vertical: ρv = ΣAsv/(tb·L) ≥ 0.0006** (ec. 5.2). — R-027 §5.1
- **Cuantía mínima horizontal: ρh = ΣAsh/(tb·H) ≥ 0.0006** (ec. 5.3). — R-027 §5.2
- **Combinada: ρv + ρh ≥ 0.0012** (ec. 5.4). — R-027 §5.3
- **Espaciamiento máximo: vertical ≤ 60 cm; horizontal ≤ 60 cm.** — R-027 §5.4.1, §5.4.2
- Referencia de los ejemplos: Ø3/8" @ 60 cm horizontal en muro de 20 cm da ρh = 1.183/(100×20) = 0.0006 (justo el mínimo); Ø3/8" @ 40 vertical da ρv = 0.00088; Ø1/2" @ 20 da ρv = 0.0032. — Ejemplos 1 y 2

## 8. Elementos de amarre: columnas (castillos) y vigas (soleras) — Art. 6

### 8.1 Generales — R-027 §6.1
- §6.1.2 Espesor de muro con elementos de amarre **≥ 15 cm (6")**.
- §6.1.3 **Hormigón de los elementos de amarre: f'c ≥ 180 kg/cm²** a 28 días.
- §6.1.4 Vigas y columnas de amarre cumplen el «Reglamento para Construcciones de Hormigón Armado en Edificios».

### 8.2 Columnas de amarre — R-027 §6.2
- §6.2.1 **Continuas desde la cimentación hasta la parte superior del muro**, **vaciadas directamente contra el muro**. Puede considerarse columna de amarre el refuerzo concentrado en los nudos si tiene **más de tres barras en igual número de cámaras**.
- §6.2.2 **Dimensión mínima ≥ espesor bruto del muro.**
- §6.2.3 **Área mínima ≥ 400 cm²** (p. ej. 20×20 cm).
- §6.2.4 Ubicación recomendada: a) extremos de muros estructurales; b) intersecciones con otros muros estructurales; c) **puntos intermedios a separación ≤ 2 veces la altura del muro y ≤ 5 m**.
- §6.2.5.1 Refuerzo longitudinal mínimo: el mayor de **0.01·Ac** (ec. 6.1) o **3 barras ≥ 1/2"** (ejemplo: 0.01×20×20 = 4.00 cm² > 3×1.27 = 3.81 cm²).
- §6.2.5.2 Refuerzo transversal: **estribos cerrados Ø ≥ 1/4", espaciamiento ≤ 20 cm**.
- Comentario: la resistencia a flexo-compresión crece más con refuerzo concentrado en extremos que con el distribuido. — C6.2

### 8.3 Vigas de amarre — R-027 §6.3
- §6.3.1 **Vaciadas directamente sobre el muro en toda su longitud y ancladas en las columnas de amarre** de los extremos.
- §6.3.2 **Dimensión mínima ≥ espesor bruto del muro.**
- §6.3.3 **Área mínima ≥ 300 cm²** (p. ej. 20×15 cm).
- §6.3.4 **Separación entre vigas de amarre ≤ 1.50 m centro a centro.**
- §6.3.5.1 Refuerzo longitudinal mínimo: el mayor de **14·Av/fy** (ec. 6.2) o **4 barras ≥ 3/8"**.
- §6.3.5.2 Estribos cerrados **Ø ≥ 1/4" @ ≤ 20 cm**.
- Comentario: las vigas de confinamiento aportan alta resistencia a cortante y **pueden sustituir el armado horizontal distribuido** cuando la demanda es alta. — C6.3

## 9. Carga axial y flexión en el plano (Art. 7)

- Hipótesis — R-027 §7.1: unión block-mortero monolítica con espesor equivalente (Art. 3) reducido por esbeltez (§7.2); deformaciones proporcionales a la distancia al eje neutro; **εmu = 0.0025** en la fibra extrema; fs = Es·εs ≤ fy; no se considera tracción de la mampostería; bloque rectangular **0.85·f'm** con **a = 0.85·C**.
- Esbeltez — R-027 §7.2:
  - §7.2.1 Si **H/tb > 28** deben colocarse elementos rigidizantes perpendiculares (contrafuertes) con separación **≤ 2 veces la altura libre** y longitud **≥ 4·tb**. (C7.2.1: alternativamente un espesor nominal de rigidez equivalente.)
  - §7.2.2 **Ae = L·te·Fe** (ec. 7.1); si **Kp·H/tb ≤ 28: Fe = 1 − [Kp·H/(40·tb)]²** (ec. 7.2); si **Kp·H/tb > 28: Fe = [20·tb/(Kp·H)]²** (ec. 7.3). **[TEXTO CORRUPTO; reconstruidas y verificadas: ejemplo Kp·H = 262 cm, tb = 20 → Fe = 0.893]**
  - §7.2.3 **Kp = 0.85** si las losas de hormigón se vacían sobre los muros y el refuerzo vertical cruza la entrecara; **Kp = 1.0** con losas prefabricadas, entrepisos/techos de madera o metal.
  - C7.2.2: el límite 28 proviene de r = 0.28·tb (H/r ≤ 99).
- Resistencia — R-027 §7.3:
  - §7.3.2 **φPn,max = 0.80·φ·[0.85·f'm·(Ae − Ast) + Ast·fy]** (ec. 7.4), Ast = ΣAsv + AsI + AsJ. **[reconstruida y verificada: ejemplo → 305 375 kg]**
  - §7.3.3 Flexo-compresión: diagrama de interacción (ecs. 7.5 y 7.6) con φ de §2.3 y esbeltez de §7.2. **[TEXTO CORRUPTO: ecs. 7.5–7.6 no legibles; términos presentes: 0.85·f'm·a·te·Fe, ±AsI·fsI, ±AsJ·fsJ, ±ΣAsv·fsv, brazos (L/2 − a/2), YsI, YsJ, Ysv; φPn ≤ φPn,max]**
  - §7.3.4 Método simplificado para flexión: a) si **Pu ≤ 0.10·f'm·Ab**: **φMn = φ·0.85·f'm·a·te·Fe·(0.8·L − a/2)** (7.7); **a = As·fy/(0.85·f'm·te·Fe)** (7.8); As = min(AsI, AsJ) y no necesita ser mayor que **As ≤ Mu/(φ·fy·0.8·L)** (7.9). b) si Pu > 0.10·f'm·Ab, usar §7.3.3. **[TEXTO CORRUPTO; reconstruidas; ec. 7.9 verificada con ejemplo Muro 3: As = 2.80 cm² → 3Ø1/2"]**
  - C7.3.4: si la ec. 7.9 da refuerzo menor a 1/2", **el muro no requiere un amarre especial**.
- §7.3.5 te·Fe puede tomarse de las Tablas 7.1 y 7.2:

**Tabla 7.1 — te·Fe (cm) para tb = 20 cm (8")** (altura efectiva Kp·H en m; espaciamiento de cámaras llenas)

| Kp·H (m) | @0.20 | @0.40 | @0.60 | @0.80 |
|---|---|---|---|---|
| 2.00 | 18.09 | 13.81 | 12.38 | 11.67 |
| 2.10 | 17.97 | 13.72 | 12.30 | 11.59 |
| 2.20 | 17.84 | 13.62 | 12.21 | 11.51 |
| 2.30 | 17.70 | 13.51 | 12.12 | 11.42 |
| 2.40 | 17.56 | 13.40 | 12.02 | 11.33 |
| 2.50 | 17.42 | 13.29 | 11.92 | 11.23 |
| 2.60 | 17.26 | 13.17 | 11.81 | 11.13 |
| 2.70 | 17.10 | 13.05 | 11.71 | 11.03 |
| 2.80 | 16.94 | 12.93 | 11.59 | 10.92 |
| 2.90 | 16.76 | 12.79 | 11.47 | 10.81 |
| 3.00 | 16.59 | 12.66 | 11.35 | 10.70 |
| 3.10 | 16.40 | 12.52 | 11.23 | 10.58 |
| 3.20 | 16.21 | 12.37 | 11.10 | 10.46 |
| 3.30 | 16.02 | 12.22 | 10.96 | 10.33 |
| 3.40 | 15.81 | 12.07 | 10.82 | 10.20 |
| 3.50 | 15.61 | 11.91 | 10.68 | 10.07 |
| 3.60 | 15.39 | 11.75 | 10.53 | 9.93 |
| 3.70 | 15.17 | 11.58 | 10.38 | 9.79 |
| 3.80 | 14.95 | 11.41 | 10.23 | 9.64 |

**Tabla 7.2 — te·Fe (cm) para tb = 15 cm (6")**

| Kp·H (m) | @0.20 | @0.40 | @0.60 | @0.80 |
|---|---|---|---|---|
| 2.00 | 12.64 | 10.16 | 9.26 | 9.03 |
| 2.10 | 12.48 | 10.03 | 9.14 | 8.92 |
| 2.20 | 12.31 | 9.89 | 9.02 | 8.79 |
| 2.30 | 12.13 | 9.75 | 8.89 | 8.67 |
| 2.40 | 11.94 | 9.60 | 8.75 | 8.53 |
| 2.50 | 11.75 | 9.45 | 8.61 | 8.40 |
| 2.60 | 11.55 | 9.28 | 8.46 | 8.25 |
| 2.70 | 11.34 | 9.12 | 8.31 | 8.10 |
| 2.80 | 11.12 | 8.94 | 8.15 | 7.95 |
| 2.90 | 10.90 | 8.76 | 7.99 | 7.79 |
| 3.00 | 10.67 | 8.57 | 7.82 | 7.62 |
| 3.10 | 10.42 | 8.38 | 7.64 | 7.45 |
| 3.20 | 10.18 | 8.18 | 7.46 | 7.27 |
| 3.30 | 9.92 | 7.97 | 7.27 | 7.09 |
| 3.40 | 9.65 | 7.76 | 7.07 | 6.90 |
| 3.50 | 9.38 | 7.54 | 6.87 | 6.70 |
| 3.60 | 9.10 | 7.32 | 6.67 | 6.50 |
| 3.70 | 8.81 | 7.08 | 6.46 | 6.30 |
| 3.80 | 8.52 | 6.85 | 6.24 | 6.08 |

## 10. Cortante (Art. 8)

- **Vn = Vm + Vs** (ec. 8.1). — R-027 §8.2
- Vm según relación de aspecto HT/L (HT = altura total del muro desde fundación a techo): — R-027 §8.3 **[TEXTO CORRUPTO; reconstruidas y verificadas: ejemplo 0.60·√70·0.8·415·19.3 = 32 166 kg]**
  - **HT/L ≥ 2: Vm = 0.60·√f'm·0.8·L·te** (8.2)
  - **1.5 < HT/L < 2: Vm = 0.725·√f'm·0.8·L·te** (8.3)
  - **HT/L ≤ 1.5: Vm = 0.85·√f'm·0.8·L·te** (8.4)
- **Vs = Ash·fy·0.8·L / S**, con **Vs ≤ 2·√f'm·0.8·L·te** (8.5). — R-027 §8.4 **[verificada: ejemplo 107 220 kg]**
- Procedimiento de los ejemplos: Vs,req = Vu/φ − Vm; si sale negativo, colocar ρmin horizontal (Ø3/8"@60). — Ejemplos 1–3
- Comentario: los coeficientes 0.60, 0.725 y 0.85 incluyen refuerzo vertical distribuido, peso propio y carga axial. — C8

## 11. Flexión fuera del plano (Art. 9) — muros de cierre perimetral y viento

- Aplica a muros con carga axial y/o flexión fuera del plano; se cumplen §7.1 y §7.2. — R-027 Art. 9
- **φPn,max = 0.80·φ·[0.85·f'm·(Ae − Ast) + Ast·fy]**, Ast = ΣAsv (9.1). — R-027 §9.1
- a) **Pu ≤ 0.10·f'm·Ab**: **φMn = φ·0.85·f'm·a·L·Fe·(tb/2 − a/2)** (9.2); **a = ΣAsv·fy/(0.85·f'm·L·Fe)** (9.3). **[TEXTO CORRUPTO; reconstruidas y verificadas con Muro 4: a = 1.798 cm, φMn = 72 360 kg·cm]** — R-027 §9.2a
- b) Pu > 0.10·f'm·Ab: diagrama de interacción, ecs. 9.4 y 9.5. **[TEXTO CORRUPTO: términos presentes φPn = φ[0.85·f'm·a·L·Fe ± ΣAsv·fsv] ≤ φPn,max; φMn con 0.85·f'm·a·L·Fe, tb, a/2, ΣAsv·fsv·Ysv]** — R-027 §9.2b
- Comentario: los muros del perímetro exterior deben diseñarse para viento u otra fuerza normal al plano con las ecs. 9.1, 9.2, 9.4, 9.5 y cargas axiales mínimas; no se cuenta el refuerzo de las columnas de amarre para la resistencia fuera del plano. — C9
- Ejemplo Muro 4 (cierre perimetral): tb = 20 cm, H = 2.50 m, W = 450 kg/m², Wu = 1.6×450 = 720 kg/m, Mu = 720×2.5²/8 = 562.5 kg·m, f'm = 70, fy = 2 800, Kp = 0.85, Fe = 0.929, Ø = 0.80 → φMn = 723.6 kg·m; **Ø3/8" @ 0.20 adecuado** (R = 0.78). — Ejemplo 4

## 12. Aplastamiento: apoyos de vigas y dinteles (Art. 10)

- Apoyos de vigas y/o dinteles directamente sobre mampostería requieren verificar aplastamiento (§10.2); si no cumple, usar **dados de apoyo** (§10.3, §10.4). **Las cámaras bajo el ancho apoyado deben estar llenas de hormigón (§2.5.3) y con al menos una varilla de 3/8".** — R-027 §10.1
- Mampostería: **φPa = φ·0.85·f'm·tb·bw** (10.1). **[TEXTO CORRUPTO; reconstruida]** — §10.2
- Dado de apoyo: **φPa = φ·0.85·f'm·tb·LD** (10.2); **LD ≥ 2·bw y ≥ 40 cm; altura del dado ≥ 20 cm**. — §10.3
- El dado cumple el refuerzo mínimo de vigas de amarre (§6.3.5). — §10.4
- f'm en área bruta (Tablas 2.2 y 2.3). — §10.5

## 13. Muros de contención de mampostería (Art. 11)

- §11.2 Resistencia según Art. 9.
- §11.3 Espesor bruto ≥ 8" (20 cm).
- §11.4 **Altura libre ≤ 1.5 m.**
- §11.5 **Todas las cámaras llenas** y al menos una varilla 3/8".
- §11.6 Columnas de amarre @ ≤ 3 m (cumpliendo §6.2).
- §11.7 Viga de amarre en el extremo libre (cumpliendo §6.3).
- §11.8 Sobrecarga sobre el relleno ≤ 500 kg/m².
- §11.9 Puede omitirse si se demuestra analíticamente la resistencia (§2.1).

## 14. Huecos de puertas y ventanas (Art. 12)

- **En todo el perímetro de las aberturas de puertas y ventanas: por lo menos dos barras de 1/2", tanto vertical como horizontalmente, prolongadas ≥ 30 cm más allá de la abertura a ambos lados.** — R-027 §12.1
- La figura C12 (perdida) rotula «Dintel y/o Viga» sobre las aberturas. — R-027 C12 **[FIGURA PERDIDA]**
- Apoyos de dinteles: ver Art. 10 (cámaras llenas + 1Ø3/8" bajo el apoyo, verificación de aplastamiento, dado de apoyo ≥ 2bw, ≥ 40 cm, h ≥ 20 cm).

## 15. Llenado de celdas (síntesis de lo que exige el texto)
- Cámaras con refuerzo vertical: el refuerzo «deberá estar embebido en el hormigón de la cámara» (§4.1.1); el espesor equivalente depende del espaciamiento de cámaras llenas @0.20/0.40/0.60/0.80 m (Tabla 2.4) → no se exige llenar todas.
- Cámaras bajo apoyos de vigas/dinteles: llenas + 1Ø3/8" (§10.1).
- Muros de contención: todas las cámaras llenas (§11.5).
- Hormigón de cámara: f'cm ≥ 120 kg/cm², agregado ≤ 1/2", revenimiento ≥ 8" (§2.5.2–§2.5.3).

## 16. Control de calidad (lo que dice el texto)
- Bloques «industrializados con control de calidad»; para Tipo II (> 4 niveles) al menos el 90 % de las piezas ensayadas cumple el mínimo. — Tabla 2.1
- f'b se determina «sobre la base de la información estadística existente sobre el producto». — §2.5.1
- Planos deben especificar f'b, f'j, f'cm, fy. — §1.7.3
- Curado ≥ 7 días. — §1.5 (definición)
- Sanciones por incumplimiento: capítulos V y VI de la Ley 687. — §1.4

## 17. Datos del edificio modelo de los ejemplos (referencia de práctica)
Uso apartamentos familiares, Santo Domingo D.N., 4 pisos, entrepiso 2.62 m (H total 10.48 m), suelo no definido, E = 900·f'm, Ev = Em/[2(1+ν)]; muros tb = 20 cm, f'm = 70 kg/cm², fy = 4 200 kg/cm²; armados típicos: Ø1/2"@20 o Ø3/8"@40 vertical, Ø3/8"@60 horizontal, columnas de amarre 20×20 con 6Ø1/2" o 3Ø1/2". — R-027 Comentarios p. 50 y Ejemplos 1–4

---

# PARTE II — R-001: REGLAMENTO PARA EL ANÁLISIS Y DISEÑO SÍSMICO DE ESTRUCTURAS (Decreto 201-11, 2011)

## 1. Objetivo y alcance
- Requerimientos mínimos de análisis y diseño sísmico para **todas las estructuras** del territorio nacional. — R-001 Art. 1, Art. 2
- Estructuras especiales (presas, puentes, tanques, **muros de contención**, silos, torres, etc.) usan los mapas de isoaceleraciones 8, 9 y 10 del Apéndice A. — R-001 Art. 3 y Párrafo
- Aplica también a edificaciones existentes modificadas/ampliadas y a evaluación de vulnerabilidad. — R-001 Art. 4

## 2. Definiciones relevantes — R-001 Art. 6
- 1) **Campo cercano**: estructuras a ≤ 5 km a ambos lados de una falla (Mapa 11).
- 6) **Cuantía muro-área**: área total de muros de carga en la dirección analizada / área total de cada piso.
- 7) Desplazamiento horizontal relativo: diferencia de desplazamientos entre dos pisos consecutivos.
- 9) **Diafragma rígido**: losa plana de hormigón armado con espesor ≥ 5 cm y relación largo/ancho ≤ 4. 8) Diafragma flexible: lo que no cumpla lo anterior.
- 16) **Muros de bloques armados en dos direcciones**: bloques huecos de concreto o arcilla con acero vertical y horizontal espaciado regularmente.
- 17) **Muros de bloques verticalmente armados**: solo acero vertical regular.
- 18) **Muros de bloques confinados**: bloques huecos de concreto o arcilla, verticalmente armados, **enmarcados por vigas y columnas**.
- 19) Rigidez de piso Kpi = Σ[1/(he³/(12·Ee·Ige) + he/(Ae·Ge))] **[TEXTO CORRUPTO; reconstrucción tentativa de los símbolos]**
- 20) **Piso suave**: rigidez lateral de un piso < 70 % de la del piso superior, o < 80 % del promedio de los tres superiores; **para la rigidez se incluyen los elementos no estructurales rígidos (mampostería, ladrillos, etc.) adosados a los elementos verticales**.
- 21) **Piso débil**: resistencia lateral < 80 % del piso superior.
- 22) Pórticos especiales: falla por flexión en vigas fuera de nudos; ACI 318 Cap. 21 / AISC Seismic Design Manual. 23) Pórticos intermedios de HA: confinamiento en nudos.
- 25) Retranqueos: torre sobre plataforma de área considerablemente mayor.
- 26) **Sismo extremo**: 2 % de excedencia en 50 años (Tr = 2 475 años). 27) **Sismo severo**: 10 % en 50 años (Tr = 475 años).

## 3. Zonificación sísmica

- El país se divide en **dos zonas** según Ss (Tr 2 475 años, 2 %/50 años), Mapa No. 1: — R-001 Art. 8
  - **Zona I = alta sismicidad: Ss > 0.95 g.**
  - **Zona II = mediana sismicidad: Ss ≤ 0.95 g.**

**Tabla 1 — Valores de Ss y S1 por zona** — R-001 Art. 9

| Zona | Ss | S1 |
|---|---|---|
| I | **1.55 g** | **0.75 g** |
| II | **0.95 g** | **0.55 g** |

**Tabla 2 — Poblaciones por zona sísmica** — R-001 Art. 10

| Provincia | Zona I | Zona II |
|---|---|---|
| Azua | – | Todas las localidades |
| Bahoruco | – | Todas las localidades |
| Barahona | – | Todas las localidades |
| Dajabón | Todas las localidades | – |
| **Distrito Nacional y Santo Domingo** | – | **Todas las localidades** |
| Duarte | Todas las localidades | – |
| El Seybo | Otras localidades | Batey Block de Haití, Piedra Grande, Casabe |
| Elías Piña | Billiguín, La Sierrecita, Francisco José, Los Algodones, Río Limpio, Pedro Sánchez, Burunde, Musú, El Maniel | Otras localidades |
| Espaillat | Todas las localidades | – |
| Hato Mayor | Arroyo de Agua, Palo de Caña, Sabana de la Mar, Tío Pepe, Loma Clara, Trepada Alta, El Centro, Río Chiquito, Arroyón, Pedro Pablo, El Brinco, Guachimán, El Carrito, El Escobar, La Cruz, El Valle, Alto de Piedra, El Caño, Río Arriba, Manaclita, Rincón Fogón, Los Callejones, El Cabao, Capitán, Caño Hondo, Arenitas, Las Cañitas, Magua, El Bohío, San Rafael, Mango Limpio, Km 20, Las Palmeras, Km 15, Sabana Grande, Moña Gorra, Guamira, Las Sorias, El Cercado, Manchado | Otras localidades |
| Hermanas Mirabal | Todas las localidades | – |
| Independencia | – | Todas las localidades |
| La Altagracia | Todas las localidades | – |
| La Romana | Todas las localidades | – |
| La Vega | Otras localidades | La Ciénaga, Mata de Café, Angostura, La Cotorra, Los Sánchez, Maldonado, Tireo Arriba, Tireo Abajo, El Naranjal, Los Coralillos, El Cercado, Constanza, Colonia Japonesa, Colonia Húngara, Sabina, Los Botados, Vallecito Lechuga, Sabana Quéliz, Nizao, La Nevera, Piedra Gorda |
| María Trinidad Sánchez | Todas las localidades | – |
| Monseñor Nouel | Jima, Palero, Fula, Los Platanitos, Sabana del Puerto, La Manaclita, Miranda, Jayaco Arriba, La Ceiba, Cabina Clara, Masipedro, Caribe, El Verde, Hato Viejo, Los Arroces, Bonao | Otras localidades |
| Monte Cristi | Todas las localidades | – |
| Monte Plata | El Manguito, Bañadero, Higuerito, Rincón Claro, Batey Nuevo, Batey San Antonio, Zapote, Batey Los Guineos, Batey Hato San Pedro, Batey Altagracia, Batey Piraco, Los Mapalos, La Charca, Los Limones, Lambedera, Osua, Carmona, Juan Sánchez, Batey Cojobal, Batey Enriquillo, Sabana Grande de Boyá, Gonzalo Rodeo, Batey Mejía; Puerto Grande, Rancho de Agua Piedra Chiquita, La Lomita, Batey Triple, San Pedro Cabeza de Toro, Batey Vara de Vaca, Hidalgo, Sabana de los Javieles, Cruce de la Elmurst, Mata Seco, Antón Sánchez, Sabana del Medio, Plantón, La Jaquita, La Guázuma, Payabo, Hoyo de Pun Cruce Las Mellizas, Frías, El Bosque Arriba, El Mamey, Cruce de Boñé, Sabana del Estado, El Cerrito, El Guanito | Otras localidades |
| Pedernales | – | Todas las localidades |
| Peravia | – | Todas las localidades |
| **Puerto Plata** | **Todas las localidades** | – |
| Samaná | Todas las localidades | – |
| San Cristóbal | – | Todas las localidades |
| San Juan | – | Todas las localidades |
| Santiago | Todas las localidades | – |
| Santiago Rodríguez | Todas las localidades | – |
| San José de Ocoa | – | Todas las localidades |
| Sánchez Ramírez | Todas las localidades | – |
| San Pedro de Macorís | Batey Piñones, Batey Regajo, Boca de Cumayasa | Otras localidades |
| Valverde Mao | Todas las localidades | – |

- **Conclusión para los proyectos del usuario**: **Puerto Plata (incl. San Felipe / Cerro Mar) = Zona I → Ss = 1.55 g, S1 = 0.75 g. Santo Domingo y Distrito Nacional = Zona II → Ss = 0.95 g, S1 = 0.55 g.** — R-001 Tabla 1 y Tabla 2
- Mapas de isoaceleraciones (Apéndice A): Ss y S1 para Tr 50, 475 y 2 475 años (Mapas 2–7) y en roca (Mapas 8–10). **Los Mapas 6 y 7 (Tr 2 475) se usan para los métodos del Título IV Cap. V.** — R-001 Art. 11. **[MAPAS PERDIDOS: solo quedaron etiquetas de curvas; Mapa 6 muestra valores de Ss entre 0.60 y 1.51; Mapa 7 valores de S1 entre 0.22 y 0.77; no es posible ubicar ciudades]**

## 4. Clasificación del sitio (suelos) y factores de sitio

**Tabla 3 — Clasificación del sitio (propiedades promedio en los primeros 30 m)** — R-001 Art. 12

| Clase | Designación | Vs (m/s) | N (SPT) | Su (kg/cm²) |
|---|---|---|---|---|
| A | Roca fuerte | Vs > 1 500 | N/A | N/A |
| B | Roca | 760 < Vs ≤ 1 500 | N/A | N/A |
| C | Suelo muy denso y roca blanda | 360 < Vs ≤ 760 | N > 50 | Su ≥ 1.0 |
| D | Suelo rígido | 180 ≤ Vs ≤ 360 | 15 ≤ N ≤ 50 | 0.5 ≤ Su ≤ 1.0 |
| E | Suelo blando | Vs < 180 | N < 15 | Su < 0.5 |
| E | – | También: cualquier capa > 3 m con IP > 20, w ≥ 40 % y Su < 0.2 kg/cm² | | |
| F | – | Suelos licuables; turbas/arcillas orgánicas > 3 m; arcillas IP > 75 con espesor ≥ 7.5 m; arcillas blandas ≥ 35 m con Su ≤ 0.50 kg/cm² | | |

- Promedios en 30 m: Vs = Σdi/Σ(di/Vsi) (A); N = Σdi/Σ(di/Ni), Ni ≤ 3 golpes/cm (90 golpes/pie) (B); Nch = ds/Σ(di/Ni) para estratos granulares (C), tomando el menor de B o C; Su = Σdi/Σ(di/Su,i), Su,i ≤ 2.5 kg/cm², solo estratos con IP > 20 (D). **[TEXTO CORRUPTO; reconstruidas]** — R-001 Art. 13–16
- Si el sondeo no llega a 30 m, el geotécnico define el tipo. — Art. 17
- No se asigna A o B si hay > 3 m de otro suelo entre roca y fondo de cimentación. — Art. 18
- Con discrepancia entre parámetros, se toma la clase de mayor demanda sísmica. — Art. 19
- Análisis específico de sitio permitido, pero la amplificación nunca menor que Tablas 4 y 5. — Art. 20

**Tabla 4 — Fa** — R-001 Art. 21

| Clase | Ss=0.30 | 0.40 | 0.50 | 0.60 | 0.70 | 0.80 | Ss ≥ 0.90 |
|---|---|---|---|---|---|---|---|
| A | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 | 0.8 |
| B | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| C | 1.2 | 1.2 | 1.2 | 1.2 | 1.1 | 1.0 | 1.0 |
| D | 1.6 | 1.5 | 1.4 | 1.3 | 1.2 | 1.2 | 1.2 |
| E | 2.3 | 2.0 | 1.7 | 1.5 | 1.3 | 1.1 | 1.0 |
| F | nota b | | | | | | |

**Tabla 5 — Fv** — R-001 Art. 21

| Clase | S1=0.20 | 0.30 | 0.40 | S1 ≥ 0.50 |
|---|---|---|---|---|
| A | 0.8 | 0.8 | 0.8 | 0.8 |
| B | 1.0 | 1.0 | 1.0 | 1.0 |
| C | 1.6 | 1.5 | 1.4 | 1.3 |
| D | 2.0 | 1.8 | 1.6 | 1.5 |
| E | 3.2 | 2.8 | 2.4 | 2.4 |
| F | nota b | | | |

Notas: a) interpolación lineal para valores de Mapas 6/7 no incluidos; b) sitio F requiere análisis dinámico del suelo.

**Tabla 6 — Fa y Fv para Zonas I y II (valores directos)** — R-001 Art. 21

| Clase de sitio | Fa | Fv |
|---|---|---|
| A | 0.8 | 0.8 |
| B | 1.0 | 1.0 |
| C | 1.0 | 1.3 |
| D | 1.2 | 1.5 |
| E | 1.0 | 2.4 |
| F | nota a/b (análisis dinámico) | |

## 5. Clasificación por uso (factor U) — R-001 Art. 22 y Tabla 7 (Art. 36)

| Grupo | Descripción | U |
|---|---|---|
| I | Esenciales (hospitales con cirugía/emergencias, comunicaciones, bomberos, FF.AA., Policía, sedes de gobierno, tanques de agua, almacenes esenciales) | 1.50 |
| II | Riesgosas (químicos, gases tóxicos, explosivos) | 1.40 |
| III | Ocupación especial (hospitales ≥ 50 camas, escuelas, generación de energía, > 3 000 personas) | 1.20 |
| IV | **Ocupación normal: bancos, hoteles, oficinas, apartamentos familiares, edificios públicos, restaurantes** | **1.00** |
| V | Almacenes no tóxicos, edificaciones provisionales | 0.90 |

- Una vivienda / apartamentos familiares cae en **Grupo IV, U = 1.00**. — R-001 Art. 22 d, Tabla 7

## 6. Sistemas estructurales — R-001 Art. 23
- Sistema 1 Aporticado: A-I pórticos especiales de acero; A-II intermedios de acero; A-III ordinarios de acero; A-IV especiales HA; A-V intermedios HA; A-VI ordinarios HA.
- Sistema 2 Muros: M-I especiales HA; M-II ordinarios HA; M-III prefabricados intermedios HA; M-IV prefabricados ordinarios HA; **M-V especiales de mampostería armada; M-VI intermedios de mampostería armada; M-VII ordinarios de mampostería armada.**
- Sistema 3 Duales: pórticos + muros con **cuantía muro-área ≥ 0.5 %** en cada dirección, o pórticos arriostrados; reparto por rigideces; **pórticos diseñados para ≥ 25 % de la fuerza sísmica**. Subtipos De-I…De-VI (con pórticos especiales) y Di-I…Di-VI (con pórticos intermedios).
- Sistema 4 Péndulos invertidos / una sola línea resistente (> 70 % de masa en un nivel): Pi-I…Pi-VII.
- Sistema 5 Combinados: distintos sistemas en planta o elevación; **Rd = el menor de los tipos combinados**.

## 7. Criterios generales de análisis
- Elementos estructurales en **dos direcciones ortogonales**; si no son ortogonales, penalización Art. 38(d). — R-001 Art. 24
- Análisis con **100 % del sismo en una dirección + 30 % en la perpendicular**, simultáneos. — Art. 25
- Cinco métodos: simplificado, cuasi-estático, modal, paso a paso no lineal, pushover. — Art. 26; modal y paso a paso son dinámicos. — Art. 27
- Combinación con gravitacionales según Apéndice C, sin contradecir el Reglamento de Cargas Mínimas. — Art. 28
- Cuasi-estático y dinámico: incluir torsión y momentos de vuelco. — Art. 29
- **Inercias agrietadas para HA (si no se hace análisis más exhaustivo)**: columnas 0.8·Ig; muros HA 0.8·Ig; **muros de mampostería 0.6·Ig**; vigas 0.6·Ig (sin efecto T); áreas 1.0·Ag. — R-001 Art. 30

## 8. Selección del método de análisis (límites)

- **Método simplificado** — R-001 Art. 31, aplicable si:
  - a) estructuras de **Grupos IV y V**, **tipos M (M-I a M-VII)**, con **≤ 4 pisos**;
  - b) en cada nivel, la longitud total de apoyo de las losas sobre los muros de carga, en cada dirección, > 50 % de la longitud máxima posible de la losa;
  - c) **cuantía de muro Qi en cada piso > 5 %**;
  - d) **altura / dimensión mínima en planta ≤ 1.5** y planta regular;
  - e) para M-III, altura de entrepiso / espesor del muro ≤ 20;
  - f) **todos los muros estructurales llegan y se anclan en las cimentaciones**.
- **Método cuasi-estático**: edificios de **menos de 10 pisos o de 30 m de altura**. — R-001 Art. 32
- **Método dinámico**: cualquier edificio; obligatorio cuando no aplican los anteriores, con diferencias importantes de rigidez/resistencia entre pisos adyacentes, o diseños no convencionales. — Art. 33
- **Edificaciones de mampostería estructural**: — R-001 Art. 94
  - a) con **≤ 6 pisos** se permite el método **simplificado o cuasi-estático**, según el caso;
  - b) **no se permiten edificios de más de 6 pisos**;
  - c) se aplica en todo caso el **Reglamento de Mampostería Estructural** (R-027).
- Diferencia de masas entre pisos adyacentes > 20 % → análisis dinámico (cumpliendo Art. 67). — Art. 84

## 9. Espectro de diseño y coeficiente de corte basal

- Espectro elástico (5 % amortiguamiento), tres tramos: — R-001 Art. 34 **[TEXTO CORRUPTO; reconstruido]**
  - T ≤ T0: **Sa = SDS·(0.6·T/T0 + 0.4)**
  - T0 < T ≤ Ts: **Sa = SDS**
  - T > Ts: **Sa = SD1/T**
  - **SDS = (2/3)·Fa·Ss**; **SD1 = (2/3)·Fv·S1**; **T0 = 0.2·SD1/SDS**; **Ts = 5·T0**
  - Ss, S1 de Tabla 1 (o Mapas 6/7); Fa, Fv de Tabla 6 (o Tablas 4/5).
  - **Campo cercano** (Mapa 11): Sa = Fa·Ss para T ≤ Ts; Sa = Fv·S1/T para T > Ts (sin el factor 2/3). — Art. 34 Párrafo
- **Coeficiente de corte basal: Cb = U·Sa/Rd ≥ 0.03.** **[TEXTO CORRUPTO; reconstruida de los símbolos U, Sa, Rd, ≥ 0.03]** — R-001 Art. 35
- U según Tabla 7 (Art. 36); Rd según Tabla 8 (Art. 37).

## 10. Tabla 8 — Coeficientes de diseño Rd, Cd, Ko y límites de altura — R-001 Art. 37

Qi = cuantía muro-área; alturas en metros medidas desde el tope de la fundación; SL = sin límite; NP = no permitido; NA = no se aplica. **[Filas A-II/A-III y Di-I/Di-II/Di-III llegaron desalineadas; se reordenaron por posición de los valores]**

| Tipo | Descripción | Qi | Rd | Cd | Ko | Alt. máx. Zona I | Alt. máx. Zona II |
|---|---|---|---|---|---|---|---|
| **Sistema 1. Aporticados** | | | | | | | |
| A-I | Pórticos especiales de acero | NA | 5.5 | 4.75 | 0.15 | 50 | SL |
| A-II | Pórticos intermedios de acero | NA | 4.5 | 4.00 | 0.15 | NP | 12 |
| A-III | Pórticos ordinarios de acero | NA | 2.5 | 2.00 | 0.15 | NP | NP |
| A-IV | Pórticos especiales de hormigón armado | NA | 5.5 | 4.75 | 0.13 | SL | SL |
| A-V | Pórticos intermedios de hormigón armado | NA | 4.5 | 4.00 | 0.13 | 36 | SL |
| A-VI | Pórticos ordinarios de hormigón armado | NA | 2.5 | 2.00 | 0.13 | NP | NP |
| **Sistema 2. Muros** | | | | | | | |
| M-Ia | Muros especiales de HA | < 0.10 | 4.5 | 4.00 | 0.09 | 50 | SL |
| M-Ib | Muros especiales de HA | ≥ 0.10 | 4.0 | 3.50 | 0.07 | 50 | SL |
| M-IIa | Muros ordinarios de HA | < 0.10 | 3.0 | 2.50 | 0.09 | NP | 30 |
| M-IIb | Muros ordinarios de HA | ≥ 0.10 | 3.0 | 2.00 | 0.07 | NP | 30 |
| M-IIIa | Muros prefabricados intermedios de HA | < 0.10 | 3.5 | 3.50 | 0.09 | 12 | 30 |
| M-IIIb | Muros prefabricados intermedios de HA | ≥ 0.10 | 3.0 | 3.00 | 0.07 | 12 | 18 |
| M-IVa | Muros prefabricados ordinarios de HA | < 0.10 | 2.5 | 2.50 | 0.09 | NP | NP |
| M-IVb | Muros prefabricados ordinarios de HA | ≥ 0.10 | 2.0 | 2.00 | 0.07 | NP | 12 |
| **M-Va** | **Muros especiales de mampostería armada** | < 0.10 | **3.0** | 2.50 | 0.09 | **12** | **18** |
| **M-Vb** | **Muros especiales de mampostería armada** | ≥ 0.10 | **2.5** | 2.00 | 0.07 | **12** | **18** |
| **M-VIa** | **Muros intermedios de mampostería armada** | < 0.10 | **2.5** | 2.00 | 0.09 | **NP** | **12** |
| **M-VIb** | **Muros intermedios de mampostería armada** | ≥ 0.10 | **2.0** | 1.80 | 0.07 | **NP** | **12** |
| **M-VIIa** | **Muros ordinarios de mampostería armada** | < 0.10 | **2.0** | 1.80 | 0.09 | **NP** | **NP** |
| **M-VIIb** | **Muros ordinarios de mampostería armada** | ≥ 0.10 | **1.5** | 1.30 | 0.07 | **NP** | **NP** |
| **Sistema 3a. Duales con pórticos especiales** | | | | | | | |
| De-I | Pórticos de acero con arriostramiento excéntrico | NA | 5.00 | 4.00 | 0.13 | SL | SL |
| De-II | Pórticos especiales de acero con arriostramiento concéntrico | NA | 4.50 | 4.00 | 0.13 | SL | SL |
| De-III | Muros especiales de HA | NA | 4.50 | 4.00 | 0.09 | SL | SL |
| De-IV | Muros ordinarios de HA | NA | 4.00 | 3.50 | 0.09 | 18 | 30 |
| De-V | Muros especiales de mampostería armada | NA | 3.50 | 3.00 | 0.09 | 12 | 18 |
| De-VI | Muros intermedios de mampostería armada | NA | 3.00 | 2.50 | 0.09 | NP | 12 |
| **Sistema 3b. Duales con pórticos intermedios** | | | | | | | |
| Di-I | Pórticos de acero con arriostramiento excéntrico | NA | 4.50 | 4.00 | 0.13 | 12 | 15 |
| Di-II | Pórticos de acero con arriostramiento concéntrico | NA | 4.00 | 3.50 | 0.13 | NP | 12 |
| Di-III | Muros especiales de HA | NA | 3.50 | 3.00 | 0.09 | 30 | 50 |
| Di-IV | Muros especiales de mampostería armada | NA | 2.50 | 2.00 | 0.09 | NP | 12 |
| Di-V | Muros intermedios de mampostería armada | NA | 2.00 | 1.80 | 0.09 | NP | 9 |
| Di-VI | Muros ordinarios de HA | NA | 3.00 | 2.50 | 0.09 | NP | NP |
| **Sistema 4. Péndulos invertidos** | | | | | | | |
| Pi-I | Pórticos especiales de acero | NA | 1.50 | 1.50 | NA | 10 | 12 |
| Pi-II | Pórticos intermedios de acero | NA | 1.50 | 1.50 | NA | NP | 10 |
| Pi-III | Pórticos ordinarios de acero | NA | 1.30 | 1.30 | NA | NP | NP |
| Pi-IV | Pórticos especiales de hormigón | NA | 1.50 | 1.50 | NA | 10 | 12 |
| Pi-V | Pórticos intermedios de hormigón | NA | 1.50 | 1.50 | NA | NP | NP |
| Pi-VI | Pórticos ordinarios de hormigón | NA | 1.00 | 1.00 | NA | NP | NP |
| Pi-VII | Pórticos de madera | NA | 1.50 | 1.50 | NA | NP | NP |

**Lectura para vivienda de muros de bloques:**
- En **Zona I (Puerto Plata)** solo se permiten **muros especiales de mampostería armada (M-V)** hasta 12 m de altura; los intermedios (M-VI) y ordinarios (M-VII) están **NP** en Zona I.
- En **Zona II (Santo Domingo)** se permiten M-V hasta 18 m y M-VI hasta 12 m; **M-VII (ordinarios) NP en ambas zonas**.
- Pórticos ordinarios de HA (A-VI) **NP en ambas zonas**; pórticos intermedios de HA (A-V) hasta 36 m en Zona I y SL en Zona II.
- Rd de la Tabla 8 «no necesita ser menor de 1.00». — R-001 Art. 7 (notación Rd)

## 11. Irregularidades: modificación de Rd — R-001 Art. 38
- a) **Torsión**: si el desplazamiento máximo de un extremo (con excentricidad accidental) > 1.2 × promedio de los dos extremos, **Rd se reduce al 65 %**; si > 1.4, el diseño debe modificarse para bajar la relación a < 1.2.
- b) **Piso suave → Rd ≤ 1.5.**
- c) **Piso débil → Rd ≤ 1.5.**
- d) Elementos sismo-resistentes no ortogonales → Rd al 70 %.
- e) **Reentrantes > 15 %** de la dimensión en planta en la dirección de análisis → Rd al 80 %.
- Aberturas en diafragma > 50 % del área → Rd al 80 %. — Art. 83
- Redundancia con solo 2 líneas resistentes → Rd ≤ 1.50 y Cd ≥ 1.30. — Art. 87
- Pórticos rellenos de mampostería analizados sin muros → Rd disminuido 30 %. — Art. 90 b

## 12. Método simplificado (Sección 1) — R-001 Art. 39–46
- **V = Cb·W**, W = ΣWi. — Art. 39
- Período T = menor de: **T = Ko·H/√Ds** [la raíz no aparece en el texto; símbolos «Ds Ko H»] y **T = CT·H^X** (Tabla 9). — Art. 40 **[TEXTO CORRUPTO]**

**Tabla 9 — CT y X** — R-001 Art. 40

| Sistema | CT | X |
|---|---|---|
| Pórticos de acero | 0.072 | 0.80 |
| Pórticos de acero arriostrados | 0.073 | 0.75 |
| Pórticos de hormigón armado | 0.046 | 0.90 |
| **Muros de hormigón armado y de mampostería** | **0.048** | **0.75** |

- Peso por nivel: **Wi = Wmi + W'vi; W'vi = (øi·øri)·Wvi; øi·øri = 0.25** salvo análisis detallado con Tabla A-2 y Arts. 42–43. — Art. 41
- øri = 1.00 si Ae ≤ 20 m²; øri = 0.30 + 3.13/√Ae si Ae > 20 m² **[TEXTO CORRUPTO; reconstrucción tentativa]**. — Art. 42; promedio de øri o la unidad para paños distintos. — Art. 43
- **Fi = V·(Wi·hi)/Σ(Wi·hi)**. — Art. 44
- **En el simplificado no se considera torsión, vuelco ni desplazamientos horizontales.** — Art. 45
- **Resistencia a corte de los muros en cada piso ≥ cortante total actuante amplificado** según el Reglamento de Cargas Mínimas. — Art. 46

## 13. Método cuasi-estático (Sección 2) — R-001 Art. 47–65
- Aplican Arts. 39–43. — Art. 47; T según Art. 40 (péndulos: T = 2π√(M/K)). — Art. 48
- **Fi = (V − Ft)·(Wi·hi)/Σ(Wi·hi)**; **Ft = 0.07·T·V ≤ 0.25·V; Ft = 0 si T ≤ 0.7 s**; V = Ft + ΣFi. — Art. 49–52
- Losas de hormigón: Vi se reparte por rigidez. — Art. 53; prefabricados como transmisores si la conexión lo permite. — Art. 54; diafragmas flexibles: reparto por carga vertical + colectores. — Art. 55
- Torsión: **Mti = Vi·ein; ein = 1.5·ei ± ea; ea = 5 % de la dimensión máxima en planta** normal a Vi. — Art. 56–58; no se usan cortantes torsionales que reduzcan el directo. — Art. 59; ein limitado para que el cortante torsional no supere y se oponga al directo, si no, rediseñar. — Art. 60; diafragma rígido: 3 GDL por piso. — Art. 61
- Vuelco: **Mvi = 0.80·ΣFs·(hs − hi)** (s por encima de i, incluye Ft). **[TEXTO CORRUPTO; reconstruida]** — Art. 62–63
- Desplazamientos inelásticos = elásticos × **Cd** (Tabla 8). — Art. 64
- **Fuerza sísmica vertical Fv = 0.3·SDS·D** **[TEXTO CORRUPTO; símbolos «3.0 SDS D»]**; voladizos: fuerza vertical adicional mínima del 30 % de su carga muerta. — Art. 65

## 14. Métodos dinámicos (Sección 3) — R-001 Art. 66–70
- Cortante basal dinámico ≥ 65 % del cuasi-estático; si no, escalar. — Art. 67
- Modal: modos con T ≥ 0.2 s y ≥ 90 % de masa participante; **mínimo 3 modos**; combinación SRSS (suma directa para modos casi idénticos). — Art. 68
- Paso a paso: ≥ 4 acelerogramas; espectro promedio entre 0.2T y 1.5T ≥ espectro Art. 34. — Art. 69
- Pushover: fuerza total ≥ V del Art. 39; no linealidad de materiales. — Art. 70

## 15. Desplazamientos y derivas máximas — R-001 Art. 71–74
- **DTOT = |DCM| + |DT| + |DPD|** (centro de masa + torsión + P-Delta). — Art. 71
- **Deriva de entrepiso ≤ 0.008·h** para sistemas del Art. 23 A, B y C (pórticos, muros, duales); **desplazamiento total desde la base ≤ 0.008·H**. — Art. 72
- **≤ 0.005·h** para sistema D (péndulos invertidos). — Art. 73
- Si los elementos no estructurales están desconectados de la estructura, el límite puede ampliarse a **0.016·h**. — Art. 74

## 16. Separación entre edificios adyacentes — R-001 Art. 75–76
- **Separación ≥ √[(D1TOT)² + (D2TOT)²] ≥ 10 cm**, con D1TOT, D2TOT desplazamientos totales del techo. **[TEXTO CORRUPTO; reconstruida de «(D1TOT)² (D2TOT)² ≥ 10 cm»]** — Art. 75
- Alturas diferentes: se calcula con referencia al edificio de menor altura. — Art. 76

## 17. Estructuración y configuración — R-001 Art. 77–93
- Distribución regular de masas y rigideces; flujo continuo de cargas hasta fundación. — Art. 77
- Elementos verticales sismo-resistentes distribuidos en toda la planta; con núcleo central, añadir elementos iguales en el perímetro. — Art. 78
- Núcleos de elevador de HA en esquinas/centros laterales solo con otros elementos que reduzcan la torsión. — Art. 79
- Continuidad en elevación en todos los pisos; si se eliminan elementos arriba, la rigidez del entrepiso donde comienza la reducción ≥ la del inmediato superior. — Art. 80
- **No se permiten muros de HA, de mampostería ni pórticos arriostrados como elementos estructurales si no inician desde las fundaciones.** — Art. 81
- **Huecos en losa-diafragma ≤ 15 % del área en planta** (salvo justificación). — Art. 82; > 50 % → Rd al 80 %. — Art. 83
- Piscinas, tanques y equipos preferiblemente a nivel de terreno; si en pisos altos, incluir su masa. — Art. 85
- **Pisos sin vigas (losas planas sobre columnas) no aptos para sismo**; requieren núcleos, muros perimetrales u otros elementos. — Art. 86
- **Redundancia: mínimo tres líneas resistentes en cada dirección**; dos líneas solo si los elementos verticales permiten a los horizontales desarrollar su capacidad última, con Rd ≤ 1.50 y Cd ≥ 1.30. — Art. 87
- Retranqueos: un solo edificio si la torre ≥ 75 % de la base en todas las direcciones; si no, desacoplar o análisis dinámico. — Art. 88
- **Pórticos rellenos de muros de mampostería (Sistema 1)**: los muros no estructurales rígidos adosados a los elementos verticales y alineados con las líneas resistentes **deben incluirse en el modelo**; análisis en dos etapas (con muros; sin muros con Rd −30 %), usando la condición más crítica. — Art. 89–90
- Prefabricados: comportamiento similar a in situ; uniones según ACI 318 Cap. 21; losa in situ ≥ 5 cm sobre prefabricados; diafragma según ASCE 7. — Art. 91–93

## 18. Fundaciones — R-001 Art. 95–113
- Todo elemento que resiste fuerzas horizontales se ancla en la fundación. — Art. 95
- Cumplir Título 1-A (cargas) y Reglamento Geotécnico (Unidad 4 / R-024). — Art. 96
- Incluir momentos de vuelco. — Art. 97
- **Con combinaciones sísmicas, la capacidad del suelo puede incrementarse hasta 30 %.** — Art. 98
- **Zapatas aisladas**: en edificaciones **> 4 pisos o > 12 m** deben arriostrarse en su parte superior en dos direcciones, excepto en suelos A y B. — Art. 99
- Edificaciones separadas por junta de construcción: zapata común. — Art. 100
- **Vigas riostras**: diseñar para el asentamiento diferencial del estudio geotécnico o, en su defecto, **asentamiento mínimo 2.5 cm y fuerza de tracción-compresión 0.10·P** (P = carga axial máxima de columna exterior). — Art. 101, Art. 106
- Platea según R-024. — Art. 102; fundaciones mixtas permitidas, pero obligan a riostras en ambas direcciones (excepto suelos A y B). — Art. 103–104
- Pilotes: cabezales unidos por riostras en ambas direcciones; según R-024. — Art. 105, 107
- Fundaciones escalonadas: elementos de unión por nivel; desplante bajo el bloque de deslizamiento. — Art. 108
- Licuefacción: evitar; si se permite, mejorar suelo o fundación profunda. — Art. 110
- **Muros de contención se calculan por sismo** si la altura de suelo retenido ≥ 4.00 m, o si excede 2.00 m y la distancia a la edificación es menor que la altura del muro. — Art. 112
- Muros de sótano: en hormigón armado. — Art. 113

## 19. Elementos no estructurales (tabiques, fachadas) — R-001 Art. 117–118 y Apéndice D
- Se consideran no estructurales: muros no estructurales exteriores e interiores, ductos, plafones, equipos, etc., capaces de absorber el desplazamiento relativo de pisos. — Art. 118
- Rigen el Apéndice D y ASCE 7 «Seismic Design Requirements for Nonstructural Components». — Art. 117
- Fuerza sísmica de diseño en el c.g. del elemento, en 2 direcciones ortogonales: **Fp = 0.4·ap·SDS·Wp·(1 + 2·z/h)/(Rp/Ip)**, con **0.3·SDS·Ip·Wp ≤ Fp ≤ 1.6·SDS·Ip·Wp**; Ip = 1.00. **[TEXTO CORRUPTO; reconstruida de los símbolos]** — Apéndice D.2
- Desplazamiento relativo de diseño: Dp = δA,i − δA,j (misma estructura); Dp = δA,i + δB,j (estructuras distintas). — Apéndice D.3

**Tabla D.1 — Coeficientes para elementos arquitectónicos (extracto)** — R-001 Apéndice D

| Elemento | ap | Rp |
|---|---|---|
| Particiones y paredes no estructurales interiores: **paredes de mampostería no reforzada** | 1.0 | 1.5 |
| Otras paredes y panderetas | 1.0 | 2.5 |
| Parapetos y paredes interiores en voladizo (sin arriostrar sobre su c.m.) | 2.5 | 2.5 |
| Chimeneas y estantes soportados por la estructura (ídem) | 2.5 | 2.5 |
| Parapetos arriostrados sobre su c.m. | 1.0 | 2.5 |
| Chimeneas y estantes arriostrados | 1.0 | 2.5 |
| **Paredes exteriores no estructurales** | 1.0 | 2.5 |
| Elemento de pared exterior / cuerpo de conexión | 1.0 | 2.5 |
| Sujetadores del sistema de conexión | 1.25 | 1.0 |
| Revestimientos de madera: deformabilidad limitada / baja | 1.0 / 1.0 | 2.5 / 1.5 |
| Penthouses | 2.5 | 3.5 |
| Plafones | 1.0 | 2.5 |
| Gabinetes de almacenaje y equipos de laboratorio | 1.0 | 2.5 |
| Pisos de acceso: especiales / otros | 1.0 / 1.0 | 2.5 / 1.5 |
| Apéndices y ornamentos | 2.5 | 2.5 |
| Señales y pantallas | 2.5 | 2.5 |
| Otros elementos rígidos: alta / limitada / baja deformabilidad | 1.0 / 1.0 / 1.0 | 3.5 / 2.5 / 1.5 |
| Otros elementos flexibles: alta / limitada / baja deformabilidad | 2.5 / 2.5 / 2.5 | 3.5 / 2.5 / 1.5 |

## 20. Diseño por desempeño (Título VII) — R-001 Art. 114–116
- Niveles de amenaza: alta (Tr 50 años, Mapas 2–3), moderada (Tr 475, Mapas 4–5), baja (Tr 2 475, Mapas 6–7); en todo caso las solicitaciones mínimas son las de Títulos III y IV. — Art. 114
- Niveles de desempeño: ocupación inmediata; continuidad con daños menores; seguridad de vida; prevención de colapso. — Art. 116

## 21. Apéndice A — Pesos y cargas vivas

**Tabla A-1 — Peso de materiales** — R-001 Apéndice A **[una celda en blanco en el original; alineación deducida por conteo]**

| Material | Peso |
|---|---|
| Hormigón armado | 2.40 t/m³ |
| **Bloques huecos de concreto** | **1.80 t/m³** |
| Bloques huecos de arcilla | 1.20 t/m³ |
| Mosaicos de granito | 2.3 t/m³ |
| Mosaicos de concreto | 1.9 t/m³ |
| Mortero para colocación de mosaicos | 1.8 t/m³ |
| Maderas duras | 0.80 t/m³ |
| Acero | 7.80 t/m³ |
| Asfalto | 1.30 t/m³ |
| Aluminio | 2.60 t/m³ |
| Zinc | 7.04 t/m³ |
| Mármol | 1.50 t/m³ (sic) |
| Yeso | 1.00 t/m³ |
| Parquet | 0.80 t/m³ (alineación dudosa) |
| Arcilla y arena en seco | 1.63 t/m³ |
| Arcilla y piedra en seco | 1.63 t/m³ |
| Arena seca suelta | 1.68 t/m³ |
| Arena seca compactada | 1.92 t/m³ |
| Grava suelta | 1.68 t/m³ |
| Grava compactada | 1.92 t/m³ |
| Tierra suelta seca | 1.20 t/m³ |
| Tierra seca compactada | 1.52 t/m³ |
| Asbesto cemento | 0.025 t/m² |
| Teja de barro | 0.070 t/m² |
| Ladrillo de barro de 5 cm | 0.060 t/m² |
| Plafón colgado con malla metálica y enyesado | 0.050 t/m² |
| Plafón de metal troquelado | 0.010 t/m² |

**Tabla A-2 — Cargas vivas (kg/m²) y coeficiente øi** — R-001 Apéndice A

| Edificación | Carga (kg/m²) | øi |
|---|---|---|
| **1.1 Residencias y apartamentos: a) balcones (I), escaleras (I, II)** | **400** | 0.15 |
| **1.1 b) Otras áreas** | **200** | 0.15 |
| 1.2 Hoteles: pasillos, vestíbulos, balcones, escaleras, uso público | 500 | 0.20 |
| 1.2 Dormitorios y áreas privadas | 200 | 0.20 |
| 2. Comercios: tiendas (ver almacenaje); bares y restaurantes | 500 | 0.20 |
| 3.1 Escuelas: pasillos, salas, escaleras, balcones / aulas | 500 / 300 | 0.25 |
| 3.2 Hospitales: pasillos, público, cirugía, escaleras / cuartos | 500 / 200 | 0.30 |
| 3.3 Biblioteca: salas de lectura / estanterías | 300 / 600 | 0.25 |
| 4. Oficinas: pasillos y escaleras / oficinas | 500 / 250 | 0.20 |
| 5. Industrias ligeras / semi-pesadas / pesadas (III) | 400 / 600 / 800 | 0.25 |
| 6.1 Reunión: asientos fijos individuales / móviles o colectivos / salones de baile / pasillos y vestíbulos | 300 / 500 / 600 / 500 | 0.25 |
| 6.2 Gimnasios | 500 | 0.25 |
| 7.1 Almacenamiento ligero / semi-pesado / pesado (III) | 400 / 600 / 800 | 0.25 |
| 7.2 Garajes automóviles (IV) / vehículos en general (V) | 400 / 900 | 0.25 |
| 8. Aceras (VI) | 1 250 | 0.25 |
| **9.1 Techos planos o con inclinación ≤ 10 % (5°43')** | **100** | 0.10 |
| 9.2 Techos con inclinación 10 a 20 % | 70 | 0.10 |
| 9.3 Techos con inclinación > 20 % (11°19') | 50 | 0.10 |

Notas: (I) barandas de balcones: 75 kg/m horizontal en la parte superior; escaleras 30 kg/m. (II) Escalones aislados: carga concentrada 150 kg en residencias, 200 kg en otros. (III) Valores indicativos, nunca < 400 kg/m². (IV) Reducible a 250 kg/m² comparando con rueda de 1 000 kg. (V) Reducible a 500 kg/m² con rueda de 3 000 kg; camión cargado 6 000 kg; 600 kg/m² para vigas. (VI) Aceras con vehículos: rueda según IV o V. (VII) Carga viva de techos solo reducible con desagües adecuados; nunca < 50 kg/m². (VIII) Elementos en contacto con la cubierta (correas, cabios, cordón superior de tijerillas): carga mínima por reparación 100 kg/m.

## 22. Apéndice C — Combinaciones de carga (ejemplo para ACI 318) — R-001 Apéndice C
1) 1.4(D + F)
2) 1.2(D + F + T) + 1.6(L + H) + 0.5(Lr o R)
3) 1.2D + 1.6(Lr o R) + L
4) **1.2D + 1.0E + L**, con **E = EH + EV**
5) **0.9D + 1.0E + 1.6H**, con **E = EH − EV**; el factor de H se toma 0 si H contrarresta E.
En (2), H = 0 si contrarresta D y L. Todos los miembros, incluso los que no son parte del sistema lateral, se diseñan para estas combinaciones.

---

# PARTE III — CONTRADICCIONES Y NOTAS DE COHERENCIA ENTRE AMBOS TEXTOS
- R-027 §1.6.5 remite al «Reglamento M-001» (predecesor); R-001 (2011) es posterior y en su Art. 94 c remite al Reglamento de Mampostería Estructural. Se leen juntos.
- Cuantía de muros: R-027 §2.2.2 usa **Qm ≥ 2 %** para permitir 15 cm; R-001 Art. 31 c exige **Qi > 5 %** para el método simplificado y la Tabla 8 distingue Qi < 0.10 / ≥ 0.10 para Rd.
- Combinaciones: R-027 §2.4 (1.2D + 1.0LL ± 1.0E; 0.9D ± 1.0E) y R-001 Apéndice C (1.2D + 1.0E + L; 0.9D + 1.0E + 1.6H) no son idénticas en el factor de L.
- Vocabulario: R-001 define «muros de bloques confinados» (Art. 6 def. 18) pero **la Tabla 8 no tiene una fila para ellos**; R-027 los llama «muros con elementos de amarre» (Art. 6) y no los trata como tipo de mampostería distinto.
- Tabla 2.4 de R-027: «4.00" = 7.87 cm» es inconsistente (ver Parte I §5).

---

# PARTE IV — NO LO TRATAN (lo esperable que NO aparece en el texto de R-027 ni de R-001)

**Sobre tipología y reglas prescriptivas de vivienda**
1. **Reglas específicas para viviendas de 1 a 3 niveles**: ningún artículo simplificado, exención ni tabla prescriptiva por número de pisos bajo; solo el límite general ≤ 6 pisos (R-027 §1.2.1; R-001 Art. 94) y el método simplificado ≤ 4 pisos (R-001 Art. 31).
2. **«Mampostería confinada» como sistema con reglas propias**: R-027 no la define ni fija requisitos obligatorios distintos de los «elementos de amarre» (Art. 6), cuyo uso es «cuando las solicitaciones lo ameriten» y cuya ubicación es «recomendada» (§6.2.4). R-001 la define (Art. 6 def. 18) pero **no le asigna Rd, Cd ni límite de altura** en la Tabla 8.
3. **Qué distingue a un muro de mampostería armada «especial», «intermedio» u «ordinario»** (M-V, M-VI, M-VII de R-001 Tabla 8): ningún texto define los requisitos de detallado de cada categoría.
4. **Longitud máxima obligatoria de muro entre columnas de confinamiento**: solo la recomendación ≤ 2H y ≤ 5 m (R-027 §6.2.4 c) y 3 m para muros de contención (§11.6).
5. **Altura máxima de entrepiso o de muro en metros**: solo vía esbeltez H/tb ≤ 30 (§1.6.4) y H/tb > 28 → rigidizantes (§7.2.1).
6. **Relación mínima longitud/altura de muro, longitud mínima de muro o distancia mínima entre huecos**: no.
7. **Densidad mínima de muros por m² de planta para vivienda**: no (solo Qm ≥ 2 % para reducir espesor y Qi > 5 % para el método simplificado).

**Sobre huecos, dinteles y apoyos**
8. **Dimensiones, peralte, refuerzo o longitud mínima de apoyo de dinteles**: no; solo el refuerzo perimetral 2Ø1/2" + 30 cm (R-027 §12.1), la verificación de aplastamiento y el dado de apoyo (Art. 10).
9. **Límite de área o ancho máximo de aberturas en muros**: no.
10. **Refuerzo en esquinas de huecos (diagonales) o refuerzo horizontal bajo/sobre ventanas específico**: no (solo el perimetral genérico).

**Sobre muros no estructurales, tabiques y juntas**
11. **Tabiques / muros no estructurales de bloque**: R-027 no los trata; R-001 solo da la fuerza Fp del Apéndice D (Tabla D.1: ap = 1.0, Rp = 1.5 para mampostería no reforzada) y obliga a modelar los rellenos rígidos en pórticos (Art. 89–90). No hay espesor mínimo, altura máxima, anclaje ni refuerzo mínimo de tabiques.
12. **Juntas de dilatación/expansión**: solo definidas (R-027 §1.5); sin separación máxima, ancho ni detalle. R-001 Art. 100 solo exige zapata común bajo junta de construcción.
13. **Juntas de control en muros largos**: no.

**Sobre materiales y control de calidad**
14. **Programa de ensayos**: frecuencia de muestreo de bloques, mortero u hormigón de cámara; ensayo de prismas de mampostería; normas ASTM/NORDOM de bloques; absorción; tolerancias dimensionales: no (solo «bloques industrializados con control de calidad» y 90 % de piezas para Tipo II).
15. **Bloques de arcilla**: R-027 solo trata bloques de hormigón; R-001 los menciona en definiciones sin reglas.
16. **Recubrimiento del refuerzo dentro de la cámara, separadores, limpieza de celdas, ventanas de inspección, altura máxima de vaciado de cámaras, curado de la mampostería**: no (solo revenimiento ≥ 8" y agregado ≤ 1/2").
17. **Peso volumétrico de la mampostería armada**: R-027 usa γm = 1 800 kg/m³ solo en los ejemplos; R-001 Tabla A-1 da bloques huecos de concreto 1.80 t/m³; no hay peso por m² de muro terminado.
18. **Malla o refuerzo de junta (ladder/truss) como refuerzo horizontal**: no; solo barras corrugadas.

**Sobre análisis sísmico**
19. **Aceleraciones por municipio**: solo dos zonas con Ss/S1 únicos (Tabla 1); los mapas de isoaceleraciones se perdieron en la extracción y de todos modos no listan ciudades.
20. **Categoría de diseño sísmico, factor de sobrerresistencia Ωo, factor de redundancia ρ, período límite TL, coeficiente sísmico mínimo distinto de Cb ≥ 0.03**: no.
21. **Tabla formal de irregularidades en planta/elevación con penalizaciones completas**: solo Art. 38 (torsión, piso suave, piso débil, no ortogonalidad, reentrantes > 15 %), Art. 82–84 y Art. 87–88.
22. **Derivas diferenciadas por material o por grupo de uso**: un único 0.008h (Art. 72) para A, B, C; 0.005h para péndulos; 0.016h con no estructurales desconectados.
23. **Cargas de viento**: ninguno de los dos las da (R-001 remite al Título 1-C; R-027 solo usa 450 kg/m² como dato de ejemplo).
24. **Cimentación de muros de mampostería** (ancho de zapata corrida, profundidad mínima de desplante, viga de fundación bajo muros): no en R-027; R-001 solo da criterios generales (Art. 95–110) y remite al R-024.
25. **Escaleras, losas de techo, aleros y pretiles de vivienda**: no hay reglas específicas (solo cargas vivas de Tabla A-2 y parapetos en Tabla D.1).
26. **Muros de mampostería en sótano**: R-001 Art. 113 exige hormigón armado; R-027 Art. 11 limita muros de contención de bloque a 1.5 m de altura libre.

---

# PARTE V — INVENTARIO DE TRAMOS CORRUPTOS O PERDIDOS EN LA EXTRACCIÓN

**R-027 (`r027.txt`)**
- Todas las fórmulas numeradas (2.1, 2.2, 2.3.3, 2.4, 5.1–5.4, 6.1, 6.2, 7.1–7.9, 8.2–8.5, 9.1–9.5, 10.1, 10.2) llegaron como símbolos sueltos; las marcadas «reconstruida y verificada» coinciden numéricamente con los ejemplos 1–4 del reglamento; las ecs. 7.5, 7.6, 9.4 y 9.5 (diagramas de interacción) **no** se pudieron reconstruir con certeza.
- Tablas 2.2 y 2.3 (f'm) llegaron con las celdas en orden de columna; se reordenaron y verificaron con C2.5.6.
- Tabla 2.4: valor «4.00" = 7.87 cm» inconsistente en el original.
- Comentarios: falta el tramo de las páginas 33–34 (el texto salta de la portada de comentarios, p. 32, a C2 en la p. 35); no hay C1.
- Figuras de C4.1.4, C4.1.6, C4.1.7, C4.5.1, C4.6, C6, C7, C9, C12 y los diagramas de interacción: perdidas (solo quedan rótulos como «Asv», «1Ø3/8"», «Dintel y/o Viga»).
- Referencia bibliográfica (p. 75) vacía; el archivo termina en la p. 75 y no incluye las pp. 76–80 anunciadas.
- Ejemplo 3 contiene un error aritmético del original: «Ae = 130 × (12.45 × 0.893) = 415 × 11.12 = 1445.32 cm²» (debería decir 130 × 11.12).

**R-001 (`r001.txt`)**
- Fórmulas de rigidez de piso (Art. 6 def. 19), ecuaciones A–D de suelos (Art. 13–16), espectro (Art. 34), Cb (Art. 35), T (Art. 40), øri (Art. 42), Fi (Art. 44, 49), Mvi (Art. 63), Fv (Art. 65), combinación modal (Art. 68), separación (Art. 75), Fp y Dp (Apéndice D): símbolos sueltos; reconstruidas según se indica.
- Tabla 8: filas A-II/A-III y Di-I/Di-II/Di-III con celdas desalineadas; reordenadas por posición.
- Tabla A-1: una celda en blanco desplaza la alineación (parquet/mármol dudosos).
- Mapas 1–11: perdidos (solo etiquetas de curvas). Los títulos de los Mapas 5 y 10 no aparecen.
- Figuras 1–10 y Apéndice B (esquemas de piso suave): perdidos.
- Art. 92 cita una «Tabla V» que no existe con ese nombre en el texto (probablemente la Tabla 8).
