---
nombre: instalaciones-electricas
siempre: no
cuando: instalación eléctrica, planos IE, luminarias, tomacorrientes, circuitos, panel, breakers, acometida eléctrica, medidor, puesta a tierra, bomba de cisterna, aire acondicionado, caída de tensión, cálculo de carga
---
Instalación eléctrica de vivienda en la República Dominicana según los reglamentos
del MOPC. Todo valor sale de r003-electrico-parte1.md (Parte I, lo residencial) y
r010-electrico-parte2.md (motores, aire acondicionado, alambrado); para el
artículo o la tabla exacta, léelos. El R-003 es de 2.ª edición y al PDF le faltan
tres folios: lo que no está, no se afirma. El ingeniero electricista firma.

LO QUE EXIGE EL JUEGO IE PARA LEGALIZAR (R-003 Art. 1.4 y 3.4)
Plantas por nivel con los circuitos dibujados, detalle de paneles (cuadro de
cargas), memoria de caída de voltaje y demanda máxima, diagrama unifilar, diagrama
vertical si hay 2 o más niveles, leyenda, y diagrama de alimentadores con la carga
conectada y los calibres. El juego del estudio lo hace en 4 láminas: luminarias,
tomacorrientes y TV, diagrama unifilar + paneles, alimentación de aires + leyenda
(ver juego-de-planos.md).

SISTEMA Y ACOMETIDA
Tensión: ≤ 132 V a tierra y entre conductores en ramales de alumbrado y tomas
(2.2.1, 2.2.3); toma de 3 hilos 115/230 o 120/208 (4.3.14); desbalance entre
fases ≤ 10 % (1.4).
Acometida: ≥ 60 A y 3 hilos si la vivienda tiene 6 o más ramales de 2 hilos;
≥ 100 A y 3 hilos si la carga calculada es ≥ 10 kW (5.5.2.1). Aérea: ≥ No. 8 Cu,
altura 3.00 m sobre aceras, 3.60 m sobre entradas de vehículos, 5.50 m sobre
calles, punto de fijación ≥ 3.00 m (5.3). Soterrada: ≥ No. 6 Cu con las
profundidades de la Tabla 5.1 (5.4, 5.6.6). Medidor visible y accesible para la
distribuidora (5.9.4). Desconexión principal en ≤ 6 breakers; espacio de trabajo
frente al panel 0.75 m (5.8.3); no más de 6 interruptores de desconexión (5.8.1).

CÁLCULO DE CARGA (R-003 cap. 4)
Alumbrado general 30 W/m² sobre el área construida sin terrazas abiertas ni
garaje (Tabla 4.2); factor de demanda 100 % los primeros 2 500 W y 35 % de 2 501
a 100 000 W (Tabla 4.7). 150 VA por salida general (4.1.3). Utensilios pequeños:
al menos 1 circuito de 20 A a 1 500 W para cocina, comedor y sala (4.2.1, 4.3.6).
Nevera en circuito independiente (4.2.1); lavadora en circuito propio (4.2.2);
estufa y horno en circuitos separados con conductor ≥ 1.25 × la carga (2.5.1);
cocinas Tabla 4.9 (completa; solo faltan sus notas), secadoras Tabla 4.8. Lo que
falta en el PDF son los folios 32 (texto 4.3.7–4.3.8) y 39–40 (4.3.14 y Tabla 4.12).

CIRCUITOS RAMALES Y SALIDAS
Ramales según Tabla 4.4: 15 A → No. 14; 20 A → No. 12; 30 A → No. 10; 40 A →
No. 8; 50 A → No. 6. Carga del ramal ≤ 80 % de su capacidad (2.8); protección
≤ ampacidad del conductor (2.6). Calibre mínimo No. 14 Cu (R-010).
Salidas obligatorias: ≥ 2 tomacorrientes en cocina, comedor, dormitorio y sala
(2.10.1); ≥ 1 luminaria con interruptor en cada salón habitable, pasillo,
escalera y garaje (2.11); tomas de baño y exterior de 120 V 15/20 A con tierra
(2.4.1); tomas de equipos fijos con tierra (2.3.1). Recomendado (opcional en
vivienda): ningún punto de pared a más de 2.50 m de una toma, toma de lavadora a
menos de 2.00 m (2.10.2). Sobre falla a tierra, exactamente lo que dice: la
sección 2.4 «Protección del circuito contra fallas a tierra» solo exige que las
tomas de baño y exterior sean «del tipo para aterrizar» (con tierra), y la 3.8
(folio 21) PERMITE (no obliga) proteger los alimentadores de tomas de 15/20 A con un
interruptor contra fallas a tierra, recomendando uno por ramal. No hay exigencia
de GFCI ni alturas de tomas e interruptores: eso es criterio del estudio, no norma.
Caída de tensión: 3 % en el alimentador, 3 % en el ramal, 5 % total (3.1.4); el
reglamento no da la fórmula.
Ampacidad de conductores de cobre: Tablas 4.5 y 4.6 transcritas en el extracto;
reducción por más de tres conductores en una canalización Tabla 4.1.

PUESTA A TIERRA (R-003 cap. 7)
Electrodo: estructura metálica, tubería metálica de agua o electrodo con
depósito de cobre (7.2.4); pararrayos con electrodo exclusivo. Conductor al
electrodo por Tabla 7.1 (acometida hasta No. 2 Cu → No. 8 Cu). Tierra de equipos
por Tabla 7.2: 15 A → No. 14; 20 A → No. 12; 30–60 A → No. 10; 100 A → No. 8;
200 A → No. 6. Ningún dispositivo de protección en el neutro (cap. 6).

BOMBA DE CISTERNA, AIRES Y NEVERA (R-010)
Bomba: conductor ≥ 125 % de la corriente a plena carga (Tabla 3 de corrientes),
protección por Tabla 7, desconexión ≥ 115 %, armazón a tierra en lugar mojado;
ejemplo numérico de bomba de 1/2 CF a 230 V en el extracto. Aires de habitación
(9.7): monofásicos ≤ 250 V con cordón, ≤ 50 % del ramal, cordón ≤ 10 pies a
120 V y ≤ 6 pies a 208–240 V. Neveras y congeladores domésticos con cordón: el
enchufe vale como desconexión (9.2.2), con los controles del equipo a ≤ 1.80 m.
El capítulo 9 del R-010 aplica a cualquier aire acondicionado con motor (9.1.2);
solo la 9.7 es específica de unidades de habitación.

CANALIZACIONES Y CAJAS (R-010 cap. 10)
Profundidad de enterramiento (Tabla 10): cable directo 60 cm; tubería metálica
rígida 15 cm; PVC 45 cm; ramales residenciales ≤ 300 V y ≤ 30 A a 30 cm; una losa
de 5 cm de hormigón reduce 15 cm; bajo tráfico pesado 60 cm. Caja en cada
empalme y salida, 6 pulgadas de conductor libre, sin empalmes dentro de la
canalización; conductores para lugares húmedos RHW/TW/THW/XHHW; equipos
exteriores «a prueba de lluvia». Protecciones con 7 mm de aire en lugares
húmedos, montaje vertical, valores normalizados 15…6 000 A (R-003 cap. 6).

LO QUE LA NORMA NO TRATA (criterio del estudio, marcarlo como tal)
GFCI obligatorio, alturas de tomas e interruptores, fórmula de caída de tensión,
ocupación máxima de tuberías, dimensiones de la varilla de tierra, simbología,
telefonía/TV/datos, transformadores, plantas de emergencia (eso último en el
R-025). Cuando el estudio los fije, dice «criterio del estudio», no «norma».

LISTA DE REVISIÓN ANTES DE LEGALIZAR (eléctrica)
- [ ] Cuadro de cargas con 30 W/m², 1 500 W por circuito de utensilios, nevera y
      lavadora en circuitos propios, factores de demanda de la Tabla 4.7.
- [ ] Acometida ≥ 60 A (≥ 100 A si ≥ 10 kW) y calibre de la Tabla 4.4 en cada ramal.
- [ ] ≥ 2 tomas por estancia principal y 1 luz con interruptor por espacio.
- [ ] Memoria de caída de voltaje (3 + 3 ≤ 5 %) y de demanda máxima.
- [ ] Unifilar, detalle de paneles, diagrama vertical si hay 2 niveles, leyenda.
- [ ] Conductor de tierra por Tablas 7.1 y 7.2; electrodo indicado.
- [ ] Profundidades de enterramiento de la Tabla 10 en el plano de conjunto.
- [ ] Firma del ingeniero electricista.
