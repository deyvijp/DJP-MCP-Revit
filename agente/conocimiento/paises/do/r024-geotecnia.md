---
nombre: r024-geotecnia
siempre: no
cuando: estudio de suelos, sondeos, capacidad portante, profundidad de cimentación, asentamientos, rellenos, nivel freático, taludes; citar el R-024
---
Extracto del R-024 «Reglamento para estudios geotécnicos en edificaciones» del MOPC (República Dominicana), leído del PDF oficial en /opt/revit/NORMAS/r-024_GEOTECNICOS.pdf. El estudio geotécnico es obligatorio para toda edificación nueva: no existe tabla de capacidad portante presunta, así que cualquier q adm que se use sin estudio es un supuesto de prediseño y hay que decirlo.

# Extracto del R-024 — «Reglamento para Estudios Geotécnicos en Edificaciones» (Unidad 4 del Reglamento General de Edificaciones, SEOPC/MOPC, Decreto 577-06, 21 nov 2006)

Aplicado a una **vivienda de 1 a 3 niveles**. Fuente: texto OCR de 60 páginas (`r024.txt`). Todo valor lleva su cita. Lo que el reglamento no trata está al final, en «No lo trata el R-024».

Convención de marcas:
- **[CORRUPTO]** = tramo del OCR con la fórmula desordenada; se transcribe la reconstrucción más plausible a partir de los símbolos presentes, pero debe verificarse contra el PDF original.
- **[TAL CUAL]** = valor transcrito literalmente aunque parezca erróneo en el original.

---

## 0. Ámbito, autoridad y sanciones

| Tema | Disposición | Cita |
|---|---|---|
| Objetivo | Regula los estudios geotécnicos mínimos requeridos para el diseño de los sistemas de fundaciones en edificaciones. **No** considera socavación ni fuerzas de oleaje; las fundaciones sujetas a ellas deben protegerse con defensas apropiadas. | Art. 1, sec. 1.1 |
| Campo de aplicación | «Aplicación general para **todas las edificaciones** a ser construidas en el Territorio Nacional». «**No se aceptarán cálculos estructurales** de los proyectos que no cumplan con estas disposiciones.» Edificaciones construidas sin licencia: regularización según art. 2.1.4 de la Unidad 1. | Art. 1, sec. 1.2 |
| Sanciones | Incumplimiento → sanciones de los capítulos V y VI de la Ley 687. | Art. 1, sec. 1.4 |
| Método de diseño | Los límites de asentamientos, presiones admisibles de contacto, esfuerzos admisibles y fórmulas de esta Unidad 4 se usan con las combinaciones de carga del **Diseño por Esfuerzo Admisible** del Reglamento. | Art. 1, sec. 1.5 |
| Quién puede hacer el estudio | Solo un ingeniero civil, o profesional afín con **maestría en ingeniería geotécnica**, con exequátur, colegiado en el CODIA, con experiencia en geotecnia. | Art. 2, sec. 2.1 |

---

## 1. ¿Cuándo es obligatorio el estudio geotécnico? ¿Puede omitirse o simplificarse?

### 1.1 Obligatoriedad
> «El dueño o responsable técnico del proyecto deberá someter a la SEOPC, junto a los documentos de solicitud de licencia del proyecto, un estudio geotécnico para **toda nueva edificación o ampliación** y para excavaciones, incluyendo aquellas adyacentes a edificaciones existentes» — **Art. 2, sec. 2.2**.

- No existe en el texto ninguna exención por tamaño, área, número de niveles ni uso residencial. Una vivienda de 1 a 3 niveles es «nueva edificación» y requiere el estudio (sec. 1.2 y 2.2).
- Las **ampliaciones** también lo requieren (sec. 2.2).

### 1.2 Única simplificación explícita: grupos de casas de ≤ 2 niveles
> «Para el caso particular de **grupos de edificaciones de no más de dos niveles de altura, como urbanizaciones de casas**, se requerirá como mínimo **un sondeo cada 5 unidades**, siempre que no se trate de una **zona cavernosa**.» — **Art. 2, sec. 2.4.1**.

Observaciones literales del texto:
- Aplica a **grupos** (urbanizaciones), no a una casa aislada.
- Aplica solo hasta **2 niveles**; una casa de 3 niveles queda fuera de esta reducción.
- Se pierde la reducción en zona cavernosa (véase además sec. 2.6.5, zonas cársticas).

### 1.3 Estudios de alcance ampliado (según Categoría Sísmica de Diseño de la Unidad 5)
| Categoría Sísmica de Diseño | Requisito adicional | Cita |
|---|---|---|
| C | Estudio de alcance ampliado con evaluación de: inestabilidad de taludes, licuefacción de suelos saturados y rupturas superficiales por fallas o deformaciones laterales. | sec. 2.6.6 |
| D, E o F | Lo de C, más: (a) presiones laterales sísmicas en sótanos y estructuras de retención; (b) evaluación de consecuencias de licuefacción y pérdida de resistencia (asentamientos diferenciales, deslizamiento, reducción de capacidad portante) y medidas de mitigación. Aceleraciones pico del terreno a partir de estudio específico de sitio con medición in situ de ondas p y s. **Excepción:** no se requiere estudio de amplificación si se usa aceleración pico = **SDS/2.5** (SDS definido en Título 1, Unidad 5). | sec. 2.6.7 |

(La Categoría Sísmica de Diseño se define en el Título 1 de la Unidad 5; el R-024 no dice cuál corresponde a una vivienda.)

---

## 2. Investigación de campo: métodos y ensayos exigidos

| Requisito | Detalle | Cita |
|---|---|---|
| Muestreo | Clasificación de suelos/rocas a partir de observación de muestras y ensayos; muestras recuperadas por **sondeos, calicatas u otros métodos** en sitios y profundidades pertinentes. | sec. 2.3 |
| SPT | Según **ASTM D1586**. «No se utilizarán correlaciones para calcular los valores de SPT-N a partir de conteos de golpes de equipos que no se ajusten a dicho estándar.» | sec. 2.3 |
| CPT | Permitido según **ASTM D3441**, pero debe auxiliarse de sondeos con recuperación de muestras: al menos **10 % de los puntos CPT, mínimo 3 sondeos**. | sec. 2.3 |
| Testigos de roca | Según **ASTM D2113**; reportar % de recuperación por tirada y **RQD según ASTM D6032**. | sec. 2.3 |
| Clasificación | **SUCS según ASTM D2487**; descripción visual-manual permitida según **ASTM D2488**. | sec. 2.3 |
| Investigaciones adicionales | A juicio del geotecnista: cavernas, estabilidad de taludes, resistencia, profundidad de estratos portantes, compresibilidad, licuefacción, potencial de expansión y efectos de variación de humedad sobre la resistencia. | sec. 2.3 |
| Manto rocoso | Si hay variabilidad o posible discontinuidad vertical de la roca, los sondeos se extenderán **al menos 3 m dentro de la roca**. | sec. 2.3.1 |
| Responsabilidad del alcance | Cantidad y tipo de sondeos, profundidades, intervalo de muestreo y ensayos de campo/laboratorio los define el ingeniero geotécnico; deben **igualar o exceder** los mínimos de la sec. 2.4. | sec. 2.4 |

**Nota:** el texto no enumera una lista cerrada de ensayos de laboratorio obligatorios (véase «No lo trata»). Los que menciona indirectamente como base de cálculo son: SPT (sec. 2.3, 4.5.3, 7.2.2), resistencia al corte no drenada su (sec. 2.6.1), Índice de Plasticidad y humedad natural (Tabla 2.1), relación de vacíos / índices de compresión Cc, Ccr, Cα y presión de preconsolidación (sec. 4.5.4–4.5.5), compresión uniaxial de testigos Co (sec. 4.6.1), velocidad de onda cortante Vs (sec. 2.6.1), contenido de finos tamiz No. 200 (sec. 7.2.2.2).

---

## 3. Número mínimo y espaciamiento de sondeos

| Caso | Mínimo | Cita |
|---|---|---|
| Regla general bajo la estructura | Espaciamiento **≤ 20 m** (salvo zonificación previa por geofísica aceptada por la SEOPC: imágenes geoeléctricas, sísmicas, geo-radar u otro). **Al menos tres sondeos no alineados** bajo la estructura. | sec. 2.4.1 |
| Grupos de edificaciones ≤ 2 niveles (urbanizaciones de casas) | **Mínimo 1 sondeo cada 5 unidades**, si no es zona cavernosa. | sec. 2.4.1 |
| Cortes / excavaciones (estabilidad y efecto sobre vecinos) | Mínimo **2 sondeos en cada pared** de la excavación; espaciamiento ≤ 20 m; perforados desde la superficie original, tras el perfilado geofísico y antes de excavar; pueden retirarse de la pared una distancia horizontal ≤ altura del corte. | sec. 2.4.1 |
| Con CPT | Sondeos ≥ 10 % de puntos CPT, mínimo 3. | sec. 2.3 |

**El reglamento no fija número de sondeos en función del área construida en m²** (véase «No lo trata»).

---

## 4. Profundidad mínima de exploración

### 4.1 Cimentaciones superficiales (zapatas) — sec. 2.4.2
Profundidad mínima de exploración **Zx bajo la cota de cimentación**:

| Geometría de zapata | Zx mínimo | Cita |
|---|---|---|
| L/B ≤ 2 | **Zx ≥ 2 B** | sec. 2.4.2 (a) |
| L/B > 5 | **Zx > 4 B** | sec. 2.4.2 (b) |
| 2 < L/B < 5 | Interpolación lineal entre los dos límites | sec. 2.4.2 |
| Columnas con separación entre centros < 2 × ancho máximo de zapata | Se suponen zapatas **combinadas** para calcular Zx | sec. 2.4.2 |
| Plateas | La **menor** de Zx = 1.5 B o la profundidad bajo la cual los estratos inferiores aportan < 10 % de los asentamientos totales | sec. 2.4.2 |
| Tope | No tiene que ser mayor que la profundidad del manto rocoso identificado según 2.3.1, a menos que la roca sea el plano principal de fundación | sec. 2.4.2 |

(B = ancho de zapata, L = largo.)

### 4.2 Cimentaciones profundas — sec. 2.4.3
- Pilotes que no terminan en roca: Zx = la **mayor** de (a) Lp + 6 m, (b) Lp + 2 × ancho del grupo de pilotes (Lp = longitud estimada de pilotes y cabezal).
- Pilotes hasta roca: **≥ 3 m o 10 diámetros** bajo la punta, el mayor.

### 4.3 Excavaciones — sec. 2.4.4
- Zx = **1.5 × altura prevista del corte** desde la superficie original.

---

## 5. Contenido mínimo del informe geotécnico — sec. 2.5

El informe «resumirá los resultados de las investigaciones de campo y laboratorio así como los análisis y recomendaciones». Como mínimo:

1. Breve descripción de la geología regional y local.
2. Descripción del alcance de las investigaciones y metodologías.
3. Planta de ubicación de sondeos y perfiles geofísicos con sus designaciones.
4. Bitácoras finales de los sondeos con descripción de muestras por profesional calificado (sec. 2.3).
5. Perfil estratigráfico y **clasificación del sitio en una de las Clases de Sitio de la Tabla 2.1**.
6. Ubicación del **nivel freático**, si fue encontrado.
7. **Asentamientos totales y diferenciales esperados**.
8. Recomendaciones de cimentación: tipo de cimientos, **esfuerzos máximos admisibles sobre terreno natural y rellenos** para cimientos superficiales, y recomendaciones de mejoramiento del terreno contra suelos expansivos, zonas cavernosas y suelos granulares licuables.
9. Recomendaciones para cimentaciones profundas según el Capítulo 5.
10. Recomendaciones para excavaciones, estabilidad de taludes, estructuras de retención y mitigación de efectos sobre estructuras adyacentes.
11. **Recomendaciones para rellenos compactados.**

Si hay pilotes, el informe se amplía con los 9 puntos de la **sec. 5.1.1** (tipos de pilote, capacidad última y de trabajo con % punta/fricción, resistencia lateral, cota mínima de punta, factores de grupo, asentamientos, métodos de instalación, criterios de hinca, pruebas de carga).

---

## 6. Clasificación sísmica del sitio — sec. 2.6.1 y Tabla 2.1

- Se clasifica la estratigrafía en una de **seis** clases (A–F); se asigna siempre la **más desfavorable** que aplique.
- Precedencia de datos: **Vs** > **su** (cohesivos) > **SPT-N** (granulares).
- Se dividen los **30 m superiores** en n estratos de espesor di; se usa el promedio:

**Ec. (2.1) [CORRUPTO]** — reconstrucción a partir de los símbolos «∑ ∑ = n i i i x d d X 1 1»:

```
X = Σ(i=1..n) d_i  /  Σ(i=1..n) (d_i / x_i)
```
donde xi = valor de la propiedad (Vs, su o SPT-N) en cada estrato y X = valor promediado para la Tabla 2.1. Se limita **SPT-N ≤ 100 golpes/pie** y **su ≤ 240 kPa** en las sumatorias (sec. 2.6.1).

**TABLA 2.1 — DEFINICIÓN DE LA CLASE DE SITIO**

| Clase | Nombre | Vs [m/s] | su [kPa] | SPT-N [golpes/0.3 m] |
|---|---|---|---|---|
| A | Roca sana | > 1 500 | No aplica | No aplica |
| B | Roca | 750 a 1 500 | No aplica | No aplica |
| C | Roca blanda o suelos muy densos | 370 a 750 | > 100 | > 50 |
| D | Suelos firmes | 190 a 370 | 50 a 100 | 15 a 50 |
| E | Suelos blandos | < 190 | < 50 | < 15 |
| E | También: perfiles con más de 3 m de arcillas o limos con **todas** estas propiedades: Ip > 20, humedad natural **wn > 4 %** [TAL CUAL], su < 25 kPa | | | |
| F | Perfil con **cualquiera** de: (1) suelos susceptibles a pérdida de resistencia sísmica (licuables, arcillas sensitivas muy blandas); (2) > 3 m de turbas y/o arcillas muy orgánicas; (3) > 7 m de arcillas de muy alta plasticidad (Ip > 75); (4) > 35 m de arcillas blandas a medianas | | | |

---

## 7. Criterios de seguridad — Art. 3

### 7.1 Asentamientos admisibles
| Cimentación | Asentamiento absoluto máximo (cargas de servicio) | Asentamiento diferencial máximo | Cita |
|---|---|---|---|
| Zapatas aisladas y combinadas | **25 mm** | **6 mm entre apoyos espaciados 3 m**, es decir **β ≤ 2×10⁻³** (β = distorsión angular) | sec. 3.2 |
| Plateas | **50 mm** | **6 mm para apoyos a 3 m**, β ≤ 2×10⁻³; la platea debe tener rigidez suficiente para lograrlo | sec. 3.3 |
| Pilotes | El asentamiento calculado no debe causar distorsiones dañinas ni esfuerzos que excedan los admisibles (sin valor numérico) | sec. 5.1.11 |

- Si los asentamientos esperados superan estos máximos, se estudiará **mejorar el subsuelo, usar plateas o cimentación profunda** (sec. 3.2; para plateas: mejorar subsuelo o cimentación profunda, sec. 3.3).
- El geotecnista puede defender asentamientos mayores si lo demuestra por análisis sustentado en datos **y verificación con mediciones en obra** sin consecuencias negativas para estructura, uso ni ocupantes (sec. 3.2 y 3.3).

### 7.2 Factores de seguridad — capacidad portante
| Caso | F.S. | Cita |
|---|---|---|
| Suelos cohesivos y rocas, zapatas: presión de contacto bajo cargas de servicio **< 1/3 de la capacidad última** (es decir F.S. ≥ 3) | 3 | sec. 3.2 |
| Zapatas en roca fracturada | mínimo **3** | sec. 4.6.1 |
| Deslizamiento de zapata | **≥ 1.5** | sec. 4.5.1.4, ec. (4.22) |
| Pilotes: solo sondeos + análisis estático | **3** | sec. 3.4 (a) |
| Pilotes: además pruebas dinámicas ASTM D4945 | **2.25** | sec. 3.4 (b) |
| Pilotes: además pruebas estáticas ASTM D1143 / D3689 | **2** | sec. 3.4 (c) |
| Micropilotes (fricción, sin punta) | **2.5** | sec. 5.9.4 |
| Caisson — encajamiento en roca | 2 | sec. 5.8.3 |

**Ec. (3.1):** `Q_trabajo = Q_ult / F.S.` (legible en el OCR aunque desordenada).

**Nota:** el texto **no fija un F.S. numérico general para zapatas en suelos granulares**; para ellos rige la ec. (4.2) con F.S. sin valor explícito, más el criterio de asentamiento (sec. 4.5). Véase «No lo trata».

### 7.3 Estabilidad global de muros y taludes — sec. 3.5.1
| Condición | F.S. mínimo |
|---|---|
| Construcción (corto plazo) | > 1.2 |
| Servicio (largo plazo) | > 1.5 |
| Sismo | > 1.1 |

### 7.4 Deformaciones inducidas a estructuras adyacentes por excavaciones — sec. 3.5.2
- Deformación unitaria horizontal **εh < 0.15 %** y distorsión angular **β < 0.20 %** impuestas a la edificación vecina por el corte.
- El estudio de efecto sobre vecinos por excavación de sótanos debe someterse a la SEOPC **antes** de iniciar (sec. 2.6.8 y 6.2.1).

---

## 8. Cimentaciones superficiales — Art. 4

### 8.1 Disposiciones generales
| Tema | Disposición | Cita |
|---|---|---|
| Zapatas sobre relleno | Mismas consideraciones de capacidad portante, asentamiento y estabilidad sísmica que sobre suelo natural; considerar el relleno **y** el suelo natural que lo subyace. | sec. 4.1.1 |
| Distribución de presión | Presión de contacto máxima < presión admisible del suelo/roca; presiones lo más uniformes posible para minimizar asentamientos desiguales. | sec. 4.1.2 |
| Propiedades | Análisis de capacidad y asentamientos con propiedades derivadas de mediciones de campo o laboratorio. | sec. 4.2 |
| Excentricidad | La resultante R en la base debe quedar **dentro de B/6 del centro** (sin levantamiento de extremos). **No se recomiendan zapatas con base inclinada.** | sec. 4.5 (suelos), 4.6 (rocas) |
| Esfuerzo admisible | El **menor** de: (1) capacidad portante última / F.S.; (2) presión que limite los asentamientos a los del Cap. 3. | sec. 4.5 |
| Parámetros de resistencia | Para todos los suelos usar parámetros **drenados** (c = c′, φ = φ′). En cohesivos, calcular **además** la capacidad a corto plazo con parámetros no drenados. | sec. 4.5.1 |
| Agua subterránea | Capacidad portante con el **nivel de agua más alto anticipado** bajo la zapata; peso unitario ponderado según ec. (4.23)–(4.27). | sec. 4.5.1.5 |

### 8.2 Profundidad mínima de desplante — sec. 4.3
> «Las zapatas serán desplantadas a la profundidad donde aparezca el estrato competente y donde cesen los efectos de cambios de humedad pero con una **profundidad mínima de 0.70 m** por debajo del nivel final del terreno.»
> «Las zapatas apoyadas sobre relleno deberán tener una profundidad mínima de **0.85 m**.»

### 8.3 Separación de zapatas respecto a taludes — sec. 4.1.3
| Situación | Retiro mínimo | Tope |
|---|---|---|
| Zapata junto a talud que **asciende** | distancia horizontal ≥ **½ de la altura del talud** (espacio para caída de material) | no mayor que **5 m** |
| Zapata junto a talud que **desciende** | cimentar con profundidad suficiente para apoyar en material no relajado; retiro ≥ **1/3 de la altura del talud** | no mayor que **12 m** |

Los taludes que afecten la edificación se evalúan y estabilizan según sec. 3.5. El geotecnista puede modificar estos retiros con base en exploración y análisis (sec. 4.1.3).

### 8.4 Vigas riostras (Categoría Sísmica D, E o F) — sec. 4.4
- Obligatorias para conectar **todas las zapatas individuales** apoyadas en **Sitio Clase E o F** en estructuras con Categoría Sísmica de Diseño D, E o F.
- Deben resistir en tracción y compresión una carga horizontal = **carga máxima de las zapatas × SDS/10**.

### 8.5 Capacidad portante en suelos — sec. 4.5.1

**Ec. (4.1) [CORRUPTO]** — reconstrucción a partir de los símbolos «q q q q c c c c ult d i s qN d i s BN d i s cN q + + = γ γ γ γ γ 2 1»:

```
q_ult = c·Nc·sc·dc·ic + q·Nq·sq·dq·iq + ½·γ·B·Nγ·sγ·dγ·iγ
```
Donde (sec. 4.5.1, literal): Nc, Nγ, Nq = factores de capacidad de carga [-] según φ (Tabla 4.1); dc, dγ, dq = factores de profundidad [-]; ic, iγ, iq = factores de carga inclinada [-]; sc, sγ, sq = factores de forma; B = ancho [L]; c = cohesión [FL⁻²]; γ = peso unitario efectivo [FL⁻³]; q = esfuerzo efectivo vertical en el plano de cimentación. El geotecnista puede usar otros métodos con predicciones iguales o mejores.

**Ec. (4.2):** `q_adm = q_ult / F.S.`

**TABLA 4.1 — FACTORES DE CAPACIDAD PORTANTE**

| φ (°) | Nc | Nq | Nγ |
|---|---|---|---|
| 0 | 5.14 | 1.00 | 0.00 |
| 5 | 6.49 | 1.57 | 0.45 |
| 10 | 8.35 | 2.47 | 1.22 |
| 15 | 11.0 | 3.94 | 2.65 |
| 20 | 14.8 | 6.40 | 5.39 |
| 25 | 20.7 | 10.7 | 10.9 |
| 30 | 30.1 | 18.4 | 22.4 |
| 35 | 46.1 | 33.3 | 48.0 |
| 40 | 75.3 | 64.2 | 109 |
| 45 | 134 | 135 | 272 |
| 50 | 267 | 319 | 763 |

**Falla local / punzonamiento** (sec. 4.5.1): usar parámetros reducidos en (4.1):
- **Ec. (4.3)** `c* = (2/3)·c` [CORRUPTO, reconstruido de «c c 3 2 * =»]
- **Ec. (4.4)** `φ* = tan⁻¹[(2/3)·tan φ]` [CORRUPTO, reconstruido]

**Cargas excéntricas** — sec. 4.5.1.1 [CORRUPTO, reconstruido]:
- (4.5) `B′ = B − 2·eB`; (4.6) `L′ = L − 2·eL`; (4.7) `A′ = B′·L′`
- El qult con dimensiones reducidas es una presión uniforme equivalente; multiplicada por A′ da la capacidad última. Para el diseño estructural de la zapata se usa la **presión real trapezoidal**.
- Para eL < L/6: (4.8) `q_max = (Q/(B·L))·(1 + 6·eL/L)`; (4.9) `q_min = (Q/(B·L))·(1 − 6·eL/L)`
- Para L/6 < eL < L/2: (4.10) `q_max = 2·Q / (3·B·[L/2 − eL])`; (4.11) `q_min = 0`; (4.12) `L1 = 3·[(L/2) − eL]` (L1 = longitud del triángulo de presión).
- Para eB en dirección B: mismas ecuaciones intercambiando eL↔eB y L↔B.

**Factores de forma** — sec. 4.5.1.2, para L < 5B [CORRUPTO, reconstruido]:
- (4.13) `sc = 1 + (B/L)·(Nq/Nc)`
- (4.14) `sq = 1 + (B/L)·tan φ`
- (4.15) `sγ = 1 − 0.4·(B/L)`
- Zapatas continuas (L > 5B): factores = 1. Circulares: B = L. Carga excéntrica: usar B′, L′.

**Factores de carga inclinada** — sec. 4.5.1.3 [CORRUPTO, reconstruido]:
- (4.16) `iq = [1 − P/(Q + B·L·c·cot φ)]^n`
- (4.17) `ic = iq − (1 − iq)/(Nq − 1)` (φ > 0)
- (4.18) `ic = 1 − n·P/(B·L·c·Nc)` (φ = 0)
- (4.19) `iγ = [1 − P/(Q + B·L·c·cot φ)]^(n+1)`
- (4.20) `n = [(2 + L/B)/(1 + L/B)]·cos²θ + [(2 + B/L)/(1 + B/L)]·sin²θ`
- θ = ángulo de la componente tangencial P respecto al eje longitudinal de la zapata.

**Deslizamiento** — sec. 4.5.1.4:
- (4.21) `P_max = Q·tan δ + B·L·ca` [CORRUPTO, reconstruido]; δ = ángulo de fricción y ca = adhesión en el contacto suelo-zapata.
- (4.22) `FS = P_max / P ≥ 1.5`
- Se **ignora la resistencia pasiva** frente a la zapata. Con excentricidad, BL = área realmente en compresión.

**Aguas subterráneas** — sec. 4.5.1.5 (zw = profundidad del agua bajo el fondo de zapata; γm = peso unitario húmedo; γ′ = efectivo) [CORRUPTO, reconstruido]:
- Si φ < 37°: (4.23) zw ≥ B → `γ = γm` (sin efecto); (4.24) zw < B → `γ = γ′ + (zw/B)·(γm − γ′)`; (4.25) zw ≤ 0 → `γ = γ′`.
- Si φ ≥ 37°: (4.26) `γ = (2D − zw)·(zw/D²)·γm + (γ′/D²)·(D − zw)²`; (4.27) `D = ½·B·tan(45° + φ/2)`.

### 8.6 Asentamientos en suelos — sec. 4.5.2 a 4.5.5
- (4.28) `St = Se + Sc + Ss` (elástico + consolidación + compresión secundaria).
- Se calculan con **carga muerta + carga viva reducida, sin factorizar**; considerar además terraplenes, vibraciones, sismo donde aplique (sec. 4.5.2).
- Dos grupos: (1) arenas y limos no plásticos; (2) arcillas y limos plásticos.
- **Nota:** el OCR salta de la ec. (4.28) a la (4.30); **la ec. (4.29) no aparece** en el texto.

**Arenas y limos no plásticos** — sec. 4.5.3 (método Terzaghi, Peck & Mesri 1996 basado en SPT; otros métodos permitidos):
- (4.30) `ZI = B^0.75 [m]` [CORRUPTO, reconstruido de «] m [ 75 .0 B Z I =»]; B = ancho de zapata.
- (4.31) `N = Σ(Ni·Δzi) / ZI` [CORRUPTO, reconstruido]; promedio ponderado de golpes dentro de ZI.
- (4.32) `St [mm] = 1.7 · ZI · q / N^1.4` con q en kPa **[CORRUPTO — símbolos presentes: «( ) q N Z S I t 4.1 7.1 =»; los exponentes/posición de ZI deben verificarse en el PDF]**.

**Consolidación (cohesivos saturados)** — sec. 4.5.4 [CORRUPTO, reconstruido]:
- Preconsolidados (σp′ > σo′): (4.33) `Sc = Hc/(1+eo) · [Ccr·log(σp′/σo′) + Cc·log(σf′/σp′)]`
- Normalmente consolidados (σp′ = σo′): (4.34) `Sc = Hc/(1+eo) · Cc·log(σf′/σo′)`
- Hc = espesor del estrato; eo = relación de vacíos inicial; Ccr = índice de recompresión; Cc = índice de compresión; σp′ = presión de preconsolidación; σo′ = esfuerzo efectivo inicial.
- Subdividir la capa comprimida en incrementos de **0.5 a 2 m**; Sc total = Σ Sci.

**Secundarios** — sec. 4.5.5 [CORRUPTO, reconstruido]:
- (4.35) `Ss = Cα·Hc/(1+eo) · log(t2/tp)`; Cα = índice de compresión secundaria; tp = tiempo para 90 % de consolidación primaria; t2 = vida útil de la estructura.

### 8.7 Zapatas en roca — sec. 4.6
- Resultante dentro de B/6 (sec. 4.6). Considerar discontinuidades, meteorización.
- (4.36) `q_ult = Nms · Co` — Co = resistencia uniaxial de testigos hasta **2B** bajo la zapata (usar la roca más débil del intervalo); Nms según Tabla 4.2 (sec. 4.6.1).
- (4.37) `q_adm = q_ult / F.S.` con **F.S. mínimo 3** (sec. 4.6.1).

**TABLA 4.2 — FACTOR MULTIPLICADOR Nms**

| RQD [%] | A | B | C | D | E |
|---|---|---|---|---|---|
| 100–95 | 3.8 | 4.3 | 5.0 | 5.2 | 6.1 |
| 95–90 | 1.4 | 1.6 | 1.9 | 2.0 | 2.3 |
| 90–75 | 0.28 | 0.32 | 0.38 | 0.40 | 0.46 |
| 75–50 | 0.049 | 0.056 | 0.066 | 0.069 | 0.081 |
| 50–25 | 0.015 | 0.016 | 0.019 | 0.020 | 0.024 |
| 25–0 | Calcular qult para masa de suelo equivalente | | | | |

Rocas: A = carbonatadas; B = argiláceas; C = arenáceas; D = ígneas de grano fino; E = ígneas de grano grueso y metamórficas.

**Asentamiento elástico en roca fracturada** — sec. 4.6.2 [CORRUPTO]:
- Circular/cuadrada (4.38): símbolos «( ) m e E I B q S 2 1 2 ρ υ − =» y «= z I β π ρ» → reconstrucción `Se = q·(B/2)·(1 − ν²)·Iρ / Em`, `Iρ = √π / βz`.
- Rectangular (4.39): `Se = q·B·(1 − ν²)·Iρ / Em`, `Iρ = √(L/B) / βz`.
- Em = módulo elástico del macizo; ν = Poisson. Em por refracción sísmica in situ, sondeos y laboratorio, o bien:
- (4.40) `Em = αE · Eo`; (4.41) `αE = 0.0231·(RQD) − 1.32 ≥ 0.15` [CORRUPTO, reconstruido de «15 .0 32 .1 ) ( 0231 .0 ≥ − = RQD E α»]. Para análisis preliminar sin ensayos in situ: **αE = 0.15**.

**TABLA 4.3 — FACTOR DE FORMA Y RIGIDEZ βz**

| L/B | Flexible | Rígida |
|---|---|---|
| Circular | 1.04 | 1.13 |
| 1 | 1.06 | 1.08 |
| 2 | 1.09 | 1.10 |
| 3 | 1.13 | 1.15 |
| 5 | 1.22 | 1.24 |
| 10 | 1.41 | 1.41 |

---

## 9. Tipos de cimentación recomendados según condición del suelo

El R-024 **no contiene una tabla «tipo de suelo → tipo de cimentación»**. Lo que dice, literalmente:

| Situación | Disposición | Cita |
|---|---|---|
| Regla base | El tipo de cimentación se escoge y dimensiona para cumplir los criterios de seguridad del Art. 3. | sec. 3.1 |
| Asentamientos de zapatas > 25 mm / β > 2×10⁻³ | Estudiar viabilidad de **mejorar el subsuelo, usar plateas o cimentación profunda**. | sec. 3.2 |
| Asentamientos de plateas > 50 mm | Estudiar mejorar el subsuelo o cimentación profunda. | sec. 3.3 |
| Cimientos profundos | Se usan «cuando los criterios de seguridad para cimentaciones superficiales no puedan ser cumplidos de una manera costo-efectiva». | sec. 5.1 |
| Suelos expansivos, zonas cavernosas, granulares licuables | El informe debe recomendar **mejoramiento del terreno** contra sus efectos. | sec. 2.5, punto 8 |
| Sitio Clase E o F con Categoría Sísmica D/E/F | Zapatas individuales **conectadas con vigas riostras**. | sec. 4.4 |
| Roca fracturada con RQD 25–0 % | Calcular qult como masa de suelo equivalente. | Tabla 4.2 |
| Talud descendente adyacente | Cimentar con profundidad suficiente para apoyar en material no relajado. | sec. 4.1.3 |

---

## 10. Rellenos y compactación

| Disposición | Cita |
|---|---|
| El informe debe incluir «recomendaciones para rellenos compactados». | sec. 2.5, punto 11 |
| El informe debe dar esfuerzos máximos admisibles «sobre terreno natural **y rellenos**». | sec. 2.5, punto 8 |
| Zapatas sobre relleno: mismas verificaciones que sobre suelo natural, considerando relleno y suelo subyacente. | sec. 4.1.1 |
| Zapatas sobre relleno: **profundidad mínima 0.85 m**. | sec. 4.3 |
| Pilotes a través de rellenos que se asientan: considerar **fricción negativa** como carga adicional. | sec. 5.1.10 |

El reglamento **no fija grado de compactación (% Proctor), espesor de capas, ni ensayos de control** (véase «No lo trata»).

---

## 11. Nivel freático

| Disposición | Cita |
|---|---|
| El informe debe indicar la ubicación del nivel freático si fue encontrado. | sec. 2.5, punto 6 |
| Para estructuras **con sótanos**: ubicar el nivel freático respecto a la cota del piso soterrado más bajo y recomendar medidas contra inundación. | sec. 2.6.3 |
| Capacidad portante con el **nivel de agua más alto anticipado** bajo la zapata; peso unitario ponderado según ec. (4.23)–(4.27). | sec. 4.5.1.5 |

---

## 12. Suelos expansivos, colapsables, cársticos y licuables

| Tema | Disposición | Cita |
|---|---|---|
| Expansivos | Donde se sospeche su existencia: estudios que definan capacidad expansiva, extensión superficial, espesores y **medidas de mitigación**. | sec. 2.6.2 |
| Expansivos (desplante) | Zapatas a la profundidad «donde cesen los efectos de cambios de humedad», mínimo 0.70 m. | sec. 4.3 |
| Expansivos (informe) | Recomendaciones de mejoramiento del terreno contra sus efectos. | sec. 2.5, punto 8 |
| Expansivos (investigación) | Evaluar «potencial de expansión y efectos de variaciones del contenido de humedad sobre la resistencia». | sec. 2.3 |
| Zonas cársticas | Usar **métodos geofísicos** para ubicar cavernas y bolsones, espesor y propiedades de la costra superficial (techo de caverna) y de los materiales subyacentes. | sec. 2.6.5 |
| Zonas cavernosas | Pierden la reducción de sondeos para urbanizaciones (1 c/5 unidades). | sec. 2.4.1 |
| Licuefacción | Evaluar con el **método simplificado de Seed e Idriss (Youd et al., 2001)**, sec. 7.2, u otro método igual o mejor. Requerido en estudios de Categoría Sísmica C, D, E, F. | Art. 7, sec. 7.1; sec. 2.6.6–2.6.7 |
| Colapsables | **No se mencionan** en el texto. | — |

### 12.1 Resumen del Art. 7 (licuefacción)
- Aplicable a terrenos de poca inclinación; válido solo para los **23 m superiores** (sec. 7.2).
- (7.1) `FS = CRR_corregido / CSR` [CORRUPTO, reconstruido].
- (7.2) `CSR = τav/σ′vo = 0.65·(amax/g)·(σvo/σ′vo)·rd` [CORRUPTO, reconstruido] (sec. 7.2.1).
- (7.3) `rd = 1 − 0.00765·Z` para Z ≤ 9.15 m; `rd = 1.174 − 0.0267·Z` para 9.15 m < Z ≤ 23 m (legible). Z en metros bajo la superficie natural.
- Referencia: sismo M = 7.5 y arenas limpias (finos < 5 %); SPT normalizado al 60 % de energía (sec. 7.2.2).
- (7.4) `(N1)60 = Nm·CN·CE·CB·CR·CS` [CORRUPTO, reconstruido] — factores en Tabla 7.1.
- Si (N1)60 ≥ 30 golpes/pie → estrato **no licuable** (sec. 7.2.2.1).
- (7.5) `CRR7.5 = A + B − 1/200`, con `A = 1/(34 − (N1)60) + (N1)60/135` y `B = 50/[10·(N1)60 + 45]²` [CORRUPTO, reconstruido].
- Arenas sucias (FC > 5 % pasa tamiz No. 200), sec. 7.2.2.2: (7.6) `(N1)60 LIMPIO equiv = α + β·(N1)60 SUCIO` [CORRUPTO, reconstruido]; α = 0 (FC ≤ 5 %); `α = exp[1.76 − (190/FC²)]` (5 % < FC < 35 %); α = 5 (FC ≥ 35 %); β = 1 (FC ≤ 5 %); `β = [0.99 + (FC^1.5/1 000)]` (5 % < FC < 35 %); β = 1.2 «para FC ≤5%» **[TAL CUAL — el texto repite FC ≤ 5 % para β = 1.2]**.
- (7.8) `CRR_corregido = CRR7.5 × MSF`; (7.9) `MSF = 10^2.24 / Mw^2.56` [CORRUPTO, reconstruido] (sec. 7.2.3 numeración del texto: 7.2.2.3).
- Suelos gravosos: ensayo Becker (BPT), camisa 168 mm × 3 m, martillo diésel doble acción; (7.7) `0.8·NBPT ≤ NSPT ≤ 1.1·NBPT` [CORRUPTO, reconstruido], válido para NBPT < 30 golpes/pie (sec. 7.2.3).

**TABLA 7.1 — CORRECCIONES A VALORES N DEL SPT**

| Factor | Variabilidad en el equipo | Término | Corrección |
|---|---|---|---|
| Esfuerzo efectivo | — | CN | `√(Pa/σ′vo)` [CORRUPTO: símbolos «' vo a P σ»]; **CN ≤ 1.7** |
| Relación de energía del martillo | Tipo «Donut» | CE | 0.5 a 1.0 |
| | Tipo «Seguro» | CE | 0.7 a 1.2 |
| | Tipo automático | CE | 0.8 a 1.3 |
| Diámetro de la perforación | 65 a 115 mm | CB | 1 |
| | 150 mm | CB | 1.05 |
| | 200 mm | CB | 1.15 |
| Longitud de astas | < 3 m | CR | 0.75 |
| | 3 a 4 m | CR | 0.8 |
| | 4 a 6 m | CR | 0.85 |
| | 6 a 10 m | CR | 0.95 |
| | 10 a 30 m | CR | 1 |
| Toma-muestras | Cuchara partida estándar | CS | 1 |
| | Sin revestimiento | CS | 1.1 a 1.3 |

Notas de la tabla: Pa = presión atmosférica; σ′vo = esfuerzo efectivo vertical del estrato. Si se sigue ASTM D1586-99 y el equipo está en buenas condiciones, se pueden usar los valores superiores de los rangos.

---

## 13. Taludes, muros de contención y excavaciones — Art. 6 (y 3.5, 4.1.3)

| Tema | Disposición | Cita |
|---|---|---|
| Cargas de diseño de muros | Suelos y agua, sobrecargas vivas y muertas, peso propio, temperatura y **sismo**; vida útil acorde a la obra considerando deterioro, filtraciones, corrientes eléctricas en el subsuelo. | sec. 6.1 |
| Selección del tipo de muro | Magnitud/dirección de cargas, profundidad para fundación estable, sismo, ambiente, limitaciones físicas, geometría, tolerancia a asentamientos. Cualquier sistema si demuestra cumplir la seguridad del reglamento. | sec. 6.1.1 |
| Capacidad del muro | Capacidad estructural con movimientos aceptables, soporte de fundación con asentamientos aceptables, estabilidad de taludes próximos. | sec. 6.1.2 |
| Capacidad portante de la fundación del muro | Procedimientos del Capítulo 4 u otros de buena práctica. | sec. 6.1.2.1 |
| Asentamientos del muro | Calculados y controlados para no afectar estructuras sobre el relleno retenido. | sec. 6.1.2.2 |
| Estabilidad general | Métodos de equilibrio límite: **Bishop modificado, Janbu simplificado, Spencer** u otro; F.S. según sec. 3.5.1 (1.2 / 1.5 / 1.1). Caracterizar subsuelo con ensayos in situ y de laboratorio. Evaluar también estabilidad temporal de taludes de construcción. | sec. 6.1.2.3 |
| Sismo seudoestático en taludes | **kh = ½ · apico**, **kv = 0**. | sec. 6.1.2.3 |
| Retiro de zapatas respecto a taludes | ½ H (máx. 5 m) talud ascendente; 1/3 H (máx. 12 m) talud descendente. | sec. 4.1.3 |
| Excavaciones bajo cota de fundación de vecinos | Estudio geotécnico previo sometido a la SEOPC con: estabilidad global (sec. 3.5.1), deformaciones inducidas (límites sec. 3.5.2: εh < 0.15 %, β < 0.20 %), capacidad de los vecinos para resistirlas, y mitigación (clavos de suelo, anclajes, inyecciones de compensación, pre-soporte). | sec. 6.2.1; sec. 2.6.8 |
| Sondeos para cortes | 2 por pared, ≤ 20 m; Zx = 1.5 × altura del corte. | sec. 2.4.1, 2.4.4 |

El R-024 **no da** ángulos de talud máximos, empujes presuntos ni dimensiones de muros (véase «No lo trata»).

---

## 14. Cimentaciones profundas — Art. 5 (resumen de lo aplicable si una vivienda las requiriese)

| Tema | Disposición | Cita |
|---|---|---|
| Cuándo | Cuando las superficiales no cumplen la seguridad de forma costo-efectiva. Cualquier sistema que demuestre cumplir. | sec. 5.1 |
| Capacidad | (5.1) `Q_ult = Qf + Qp`; (5.2) `Q_adm = Q_ult / F.S.` (F.S. de sec. 3.4: 3 / 2.25 / 2). | sec. 5.1.7.1 |
| Cabezales | Concreto reforzado; el suelo bajo el cabezal **no** se considera portante; pilote embebido ≥ **0.15 m** en el cabezal; cabezal sobresale ≥ **0.15 m** del borde de los pilotes. | sec. 5.1.2 |
| Arriostramiento | ≥ 3 pilotes por cabezal, radiales a ≥ 60°; 2 pilotes: arriostrados solo en su eje. Pilotes bajo muros: al tresbolillo en dos líneas a ≥ 0.30 m del c.g. del muro (salvo medidas alternas). | sec. 5.1.3 |
| Integridad | Pilotes vaciados in situ: ensayo de integridad **ASTM D5882 en ≥ 25 %** de los pilotes. | sec. 3.4, 5.1.4 |
| Espaciamiento | Según informe de suelos; **nunca < 3 diámetros** entre centros. Reducción de capacidad axial por grupo si S/B < 6 (Tabla 5.1); lateral si S/B < 8 (Tabla 5.2). | sec. 5.1.5, 5.1.7.1, 5.1.8.3 |
| Pruebas de carga | Si la carga de trabajo por análisis estático > 30 % de la carga estructural admisible de la sección: pruebas estáticas (D1143) o dinámicas (D4945) en ≥ **3 %** de los pilotes. Carga admisible del pilote de prueba = menor de ½ carga de falla o la que da asentamiento neto ≤ **19 mm**. | sec. 5.1.7.3 |
| Capacidad última requerida | Sección y suelo: ≥ **2 × carga de trabajo**. | sec. 5.1.7.5 |
| Sobrecarga por mala ubicación | ≤ 10 % de la carga admisible. | sec. 5.1.7.7 |
| Tracción | (5.3) `Qf tracción = 0.7·Qf compresión` [CORRUPTO, reconstruido]; sin succión en punta. | sec. 5.1.7.4 |
| Soporte lateral | Empotramiento a 3 diámetros (terreno firme) o 6 diámetros (blando). Carga lateral admisible ≤ ½ de la carga que produce 25 mm de desplazamiento en superficie. | sec. 5.1.8.2, 5.1.8.3 |
| Supervisión | Ingeniero geotécnico con experiencia en pilotaje, certificación escrita. | sec. 5.1.9 |
| Sismo Cat. C | Cabezales interconectados con amarres; (5.4) `Ft = Qmax·(SDS/10)` [CORRUPTO, reconstruido]; exención si losas/vigas de piso o confinamiento de roca/suelo duro dan restricción equivalente. | sec. 5.1.18.1 |
| Sismo Cat. D/E/F | ACI 318 sec. 21.8.4; **f′c ≥ 210 kg/cm² (20.5 MPa)**; curvatura (5.5) `1/R = apico / Vs²` y momento (5.6) `M = EI/R` [CORRUPTO, reconstruidos]; anclaje al cabezal ≥ 25 % de la capacidad a tracción del pilote. | sec. 5.1.18.2 |

**TABLA 5.1 — FACTORES DE REDUCCIÓN DE CAPACIDAD AXIAL DE PILOTES EN GRUPO**

| S/B | ξ |
|---|---|
| 6 | 1 |
| 5 | 0.9 |
| 4 | 0.8 |
| 3 | 0.7 |

S/B = espaciamiento centro a centro / diámetro.

**TABLA 5.2 — FACTORES DE REDUCCIÓN DE CAPACIDAD LATERAL DE PILOTES EN GRUPO**

| S/B | Fila frontal | 2.ª fila | 3.ª y demás filas |
|---|---|---|---|
| 8 | 1 | 1 | 1 |
| 6 | 0.95 | 0.8 | 0.6 |
| 3 | 0.8 | 0.5 | 0.3 |

Materiales mínimos por tipo de pilote (resistencia f′c a 28 días): prefabricado no pretensado **280 kg/cm²** (sec. 5.2.2.1); pretensado **350 kg/cm²** (sec. 5.2.3.1); vaciado in situ **175 kg/cm²** (sec. 5.4.1); Caisson **280 kg/cm²** (sec. 5.8.2); lechada de micropilote **210 kg/cm²** (sec. 5.9.2). Dimensión mínima lateral prefabricado 8" (203 mm) (sec. 5.2.1.2); pilote taladrado sin encamisar: longitud ≤ 30 diámetros salvo supervisión geotécnica (sec. 5.6.2); micropilotes 6–12" (0.15–0.30 m) (sec. 5.9.1). Las secciones 5.2–5.9 contienen además cuantías, recubrimientos y esfuerzos admisibles del material de cada tipo de pilote que no se transcriben aquí por no ser propias del diseño geotécnico de una vivienda.

---

## 15. Tramos corruptos del OCR (para verificar contra el PDF)

Todas las ecuaciones aparecen en el OCR con los símbolos desordenados (una ficha por línea). Reconstruidas y marcadas [CORRUPTO]: (2.1), (4.1), (4.3)–(4.27), (4.30)–(4.35), (4.38)–(4.39), (4.41), (5.3)–(5.6), (7.1), (7.2), (7.4)–(7.9). Legibles con claridad: (3.1), (4.2), (4.22), (4.28), (4.36), (4.37), (4.40), (5.1), (5.2), (7.3). Falta la ecuación **(4.29)** (la numeración salta). En la Tabla 2.1, la humedad natural para Clase E aparece como «wn>4%» [TAL CUAL]. En la sec. 7.2.2.2, β = 1.2 se asigna «para FC ≤5%» [TAL CUAL], duplicando el rango de β = 1. La ecuación (7.7) del ensayo Becker aparece después de (7.8) y (7.9) en el texto. La sección 4.5.3 dice «Proponemos el método…» (redacción del consultor conservada en el reglamento). Las secciones 5.2–5.9 sobre pilotes contienen fórmulas (5.7)–(5.16) también corruptas, no reconstruidas aquí.

---

## 16. No lo trata el R-024

Lo que un ingeniero esperaría encontrar y **no está** en el texto:

1. **Exención del estudio geotécnico para viviendas pequeñas o de pocos niveles.** No existe. La única flexibilización es «1 sondeo cada 5 unidades» para **grupos** de edificaciones de ≤ 2 niveles (sec. 2.4.1).
2. **Número de sondeos o calicatas en función del área construida (m²) o del número de niveles** de una edificación aislada. Solo: espaciamiento ≤ 20 m y mínimo 3 no alineados (sec. 2.4.1).
3. **Profundidad mínima absoluta de sondeo en metros** para una casa; se da solo en función de B (2B, 4B, 1.5B) o de la roca (3 m).
4. **Tabla de capacidad portante admisible presunta por tipo de suelo** (kg/cm² o kPa para arcilla, arena, grava, etc.). No la hay: qadm siempre se calcula (ec. 4.1–4.2, 4.36–4.37).
5. **Factor de seguridad numérico explícito para zapatas en suelos granulares.** Se fija «1/3 de la capacidad última» solo para cohesivos y rocas (sec. 3.2) y F.S. = 3 para roca fracturada (sec. 4.6.1); en la ec. (4.2) el F.S. no tiene valor.
6. **Factores de profundidad dc, dq, dγ.** Se nombran en (4.1) pero **no se dan sus fórmulas ni valores**.
7. **Dimensiones mínimas de zapatas** (ancho, espesor), de vigas de amarre en categorías sísmicas bajas, ni detalle estructural de zapatas o plateas (remite al Diseño por Esfuerzo Admisible y a la Unidad 5).
8. **Rellenos y compactación:** no hay % de compactación (Proctor), espesor de capas, material aceptable, ensayos de control ni frecuencia. Solo exige «recomendaciones para rellenos compactados» en el informe y 0.85 m de desplante sobre relleno.
9. **Suelos colapsables:** no se mencionan.
10. **Suelos expansivos:** no hay ensayos específicos (expansión libre, presión de hinchamiento), umbrales de Ip o de potencial expansivo, ni soluciones prescritas; solo la exigencia de estudiarlos y mitigarlos (sec. 2.6.2).
11. **Taludes:** no hay pendientes máximas de corte o relleno, alturas límite sin muro, ni empujes de tierra presuntos; para muros no hay dimensiones, drenaje, ni coeficientes de empuje.
12. **Nivel freático:** no hay profundidad mínima requerida bajo la cimentación ni criterios de drenaje/impermeabilización; solo ubicarlo, considerarlo en la capacidad portante y, en sótanos, recomendar medidas contra inundación.
13. **Lista cerrada de ensayos de laboratorio obligatorios** (granulometría, límites de Atterberg, humedad, Proctor, corte directo, triaxial, consolidación, CBR). Solo SPT (ASTM D1586) y la clasificación SUCS (D2487/D2488) son explícitamente obligatorios; los demás se infieren de las fórmulas que los usan.
14. **Intervalo de muestreo** en los sondeos: lo deja al ingeniero geotécnico (sec. 2.4).
15. **Categoría Sísmica de Diseño de una vivienda**: no la define; remite al Título 1 de la Unidad 5.
16. **Vigencia del informe**, plazo de validez o necesidad de actualización.
17. **Socavación, oleaje** (excluidos expresamente, sec. 1.1), ni inundaciones fluviales.
18. **Costos, honorarios, formato de presentación** del informe ni firma/sello (solo quién puede realizarlo, sec. 2.1).
19. **Peso unitario, ángulo de fricción o cohesión presuntos** por tipo de suelo; todos deben medirse (sec. 4.2).
20. **Asentamientos admisibles para pilotes** con valor numérico (sec. 5.1.11 es cualitativa), salvo los 19 mm de la prueba de carga (sec. 5.1.7.3).
