> **Contexto histórico:** las comparaciones de esta página corresponden al kernel de reversión 64/8/16. No atribuir estos resultados como aceleración medida de Ancla en SW1; ver [informe del proyecto](../Proyecto_4_ARQ.pdf).

# Resultados previos a FPGA

Generado por `python3 tools/analyze.py` a partir de evidencia RTL completa y síntesis. Hardware físico y Windows pendientes.

| Variante | LUT4 | BRAM | LC /1280 | Fmax MHz | IC medio / máx | Ciclos medio / máx | CPI agregado | µs medio | Ops/s activos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 901 | 12 | 1079 | 45.13 | 27.1630 / 150 | 61.3152 / 323 | 2.2573 | 2.4526 | 407729 |
| shift | 1067 | 12 | 1246 | 41.51 | 22.1791 / 145 | 51.3473 / 313 | 2.3151 | 2.0539 | 486881 |
| window | 1027 | 13 | 1227 | 40.34 | 18.1762 / 140 | 43.3605 / 304 | 2.3856 | 1.7344 | 576562 |

Las tres variantes reproducen los 20,000 ticks: patrimonio 11.003, 33 órdenes, 165 comisiones y caída máxima 1.744. Todas las órdenes calculadas y ejecutadas, y todos los estados de cartera oficial, coinciden con Python. El intérprete ISA comprueba además los registros de cartera internos. Última decisión pendiente incluida en comparación. Mismo algoritmo y reloj 25 MHz.

## Amdahl

La fracción de escalado es 19.5084%; la del kernel de ventana 50.5101%. Se utiliza la base medida y los costes de instrucciones para predecir; no se obtiene la predicción dividiendo dos tiempos ya medidos.

`U=min(N,64); M=N-U; W=floor(N/64); K0=31*M+12*U+2*W`.

`Cshift=C0-10*M`. Seis ADD de 2 ciclos se reemplazan por una SLLI de 2. `S=1/(1-f+f/6)`.

`Cwindow=C0-K0+13*N+W`. El bloque MMIO cuesta 12 ciclos/tick: SW2+LW3+ANDI2+BNE2+LW3. Se agregan 2 ciclos/tick de calentamiento/salto y se retiran las burbujas del puntero (N-W). En Amdahl con overhead: `s=K0/(12*N); h=(N+W)/C0; S=1/(1-f+f/s+h)`.

| Variante | Speedup predicho | Medido | Error total ciclos |
|---|---:|---:|---:|
| baseline | 1.000000 | 1.000000 | 0 |
| shift | 1.194129 | 1.194129 | 0 |
| window | 1.414082 | 1.414082 | 0 |

## Deadline

| Variante | Latencia máxima ciclos | µs | Margen frente 2.262 ciclos |
|---|---:|---:|---:|
| baseline | 335 | 13.40 | 1927 |
| shift | 325 | 13.00 | 1937 |
| window | 317 | 12.68 | 1945 |

## Roofline y tasa efectiva

Una operación de aplicación es un precio procesado y una decisión publicada. Ops/s activos excluye sondeo ocioso. Las rondas limitan a 100, 1.000 y 10.000 ticks/s. SPI 1 MHz full-duplex:2 bytes agregados/tick, 250 kB/s, intensidad 0,5 Op/B; techo 125.000 ticks/s. La transacción TB 9,5 µs limita a 105.263 ticks/s antes del período de ronda.

Para el kernel numérico se define 1 Op=actualizar suma/anillo y calcular64*p-suma_previa. No cuenta la contabilidad ni decisión. Baseline requiere 9 instrucciones aritméticas mínimas (6 ADD, 3 ADD/SUB) y shift 4; a 2 ciclos/instrucción sus techos son 25 MHz/18 y 25 MHz/8. Window acepta una actualización cada 2 ciclos, techo 25 MHz/2.

El límite de datos software es teórico: puerto B de 32 bits, una transferencia/ciclo => 100 MB/s; leer y escribir una palabra => 8 B/Op, intensidad 0,125. En el acelerador, lectura y escritura de 8 bits concurrentes => 50 MB/s agregados; 2 B/Op, intensidad 0,5. Excluye el puerto de instrucciones, actividad MMIO y burbujas. Es una cota de ancho de banda de puertos, NO una medición física. El punto medido del kernel usa únicamente ticks posteriores al calentamiento de 64 precios; incluye MMIO/control atribuido al kernel y por eso queda bajo el techo. Las comparaciones de aplicación utilizan siempre la operación completa y sus ciclos activos.

## Selección y límites

Window se recomienda para la prueba física: conserva resultado financiero, reduce ciclos y cabe a 25 MHz. No hay ventaja económica atribuible al acelerador en práctica porque todas las variantes cumplen el deadline. Baseline ofrece mayor margen de área y queda disponible como respaldo. Fmax es estático postruteo; el reloj real configurado no cambia.

La estrategia seleccionada es exploratoria. Segunda mitad reiniciada: 9.181; alternancia extrema: 64. No demuestra rentabilidad en las series ocultas. Pendientes: conexión realSPI, reinicio por ronda, maestra, resultados competitivos, Windows y defensa de todos los integrantes.
