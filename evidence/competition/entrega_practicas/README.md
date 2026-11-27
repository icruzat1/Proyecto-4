# Swing30 v2 para la entrega

El mismo programa RV32E se ejecutó desde el reinicio con las dos prácticas oficiales de 20.000 ticks. Se partió con 10.000 de caja y cero acciones. Cada orden del tick *t* se ejecutó al precio de *t + 1*, con un máximo de 63 acciones y comisión de 5 por ejecución con cantidad positiva. El patrimonio al cierre suma la caja y las acciones valoradas al último precio.

| Práctica | Versión | Patrimonio | Órdenes | Comisiones | Mayor caída relativa | Mayor caída en unidades |
|---|---|---:|---:|---:|---:|---:|
| Anterior | Swing30 | 31.739 | 96 | 480 | 30,47 % | 11.031 |
| Anterior | Swing30 v2 | **33.794** | 104 | 520 | **26,27 %** | 9.671 |
| META | Swing30 | 32.968 | 108 | 540 | 22,68 % | 4.804 |
| META | Swing30 v2 | **35.421** | 116 | 580 | **19,42 %** | 5.552 |

La primera práctica mejora **2.055** (+6,47 %) y META **2.453** (+7,44 %) sobre el sistema anterior. El cierre de la v2 se puede reconstruir como 9.098 + 252 × 98 y 61 + 221 × 160, respectivamente. La caída relativa usa el mayor porcentaje perdido desde un máximo previo. La caída en unidades busca la mayor distancia absoluta y ambas métricas pueden alcanzar su máximo en ticks distintos. En META crece la caída absoluta.

## Cambios en la estrategia

- **Refuerzo de una compra.** Para añadir acciones, el precio actual debe igualar o superar el del tick anterior. Sigue vigente la banda entre la primera compra y cuatro unidades por encima. En el tick 2.802 de la práctica anterior el precio pasó de 101 a 100. Swing30 pidió otras 63 acciones y la v2 esperó.
- **Salida de una posición estancada.** En el régimen tranquilo, una posición ordinaria con al menos 256 ticks desde su primera ejecución se liquida si el precio sigue por debajo del de entrada más 8. La regla anterior esperaba a que el precio cayera por debajo de la entrada. En el tick 11.186 de la primera práctica, 256 ticks después de comprar a 158, el precio era 163. La v2 envió la primera orden de venta, que se ejecutó al tick siguiente a 163. Las posiciones abiertas a 76 o menos siguen su regla específica de salida.
- **Contabilidad en assembly.** El programa reserva la comisión y procesa grupos de ocho acciones mientras lo permiten la cantidad solicitada y la caja. Completa el resto por unidad. En las ventas limita la cantidad a las acciones disponibles. Cobra una comisión por orden ejecutada. De las 220 órdenes ejecutadas en las dos prácticas, 31 compraron menos acciones de las solicitadas. Las cantidades ejecutadas cubrieron los ocho restos posibles al dividir por ocho. Para las mismas 63 acciones compradas a 149 en el tick 184, el tiempo de respuesta bajó de 1.159 a 420 ciclos. Para la venta a 162 del tick 236 bajó de 627 a 308. Las dos versiones quedaron con 10.809 en caja y cero acciones después de la venta.

| Reglas activadas en el modelo | Práctica anterior | META |
|---|---:|---:|
| Swing30 original | 31.739 | 32.968 |
| Solo refuerzo con precio estable o al alza | 32.391 | 33.032 |
| Solo salida de posición estancada | 33.240 | 35.059 |
| Las dos reglas de la v2 | **33.794** | **35.421** |

La salida por estancamiento aporta la mayor parte de la mejora observada. Las dos prácticas eran conocidas durante el desarrollo. Como comprobación de sensibilidad, también se reinició la cartera a 10.000 al principio de cada mitad, con ventana y estado vacíos.

| Tramo independiente de 10.000 ticks | Swing30 | Swing30 v2 |
|---|---:|---:|
| Anterior, primera mitad | 31.524 | 32.134 |
| Anterior, segunda mitad | 11.131 | 11.863 |
| META, primera mitad | 19.539 | 20.514 |
| META, segunda mitad | 8.884 | 9.604 |

En la segunda mitad de META, la v2 perdió 396 sobre el capital inicial. La prueba con la serie de competencia y la medición en una placa con la maestra quedan pendientes.

## Hardware y tiempos de respuesta

La latencia se cuenta desde la recepción del byte SPI hasta la escritura de la siguiente decisión. Ronda rápida de 100 µs con reloj de 25 MHz y presupuesto de 2.262 ciclos tras la transferencia.

| Práctica | Máximo Swing30 | Máximo v2 | Media Swing30 | Media v2 |
|---|---:|---:|---:|---:|
| Anterior | 1.173 | 429 | 152,24 | 149,14 |
| META | 1.179 | 433 | 155,87 | 155,32 |

El peor caso de la v2 ocupó 17,32 µs y dejó 1.829 ciclos de margen. El código ocupa 254 instrucciones de 32 bits (1.016 bytes). Los datos comienzan en 0x400 y quedan dos palabras disponibles antes de ese límite. La síntesis y el enrutado de la iCE40 HX1K-VQ100 ocuparon 1.252 de 1.280 celdas lógicas, 1.050 LUT4 y 13 de 16 bloques de RAM. La frecuencia estimada tras el enrutado fue 45,23 MHz, con objetivo de 25 MHz.

## Verificación y reproducción

La comparación funcional coteja la orden ejecutada y la siguiente, caja, acciones y patrimonio en cada tick. Verilator ejecutó las cuatro rondas completas del RTL con el banco del curso instrumentado. El banco original del curso se ejecutó también sin cambios, con su configuración de 2.000 ticks, y aprobó 4/4 controles en ambas prácticas. Sus 4.000 filas coincidieron con los registros de las rondas completas. El emulador independiente RV32E comprobó también los registros internos de caja y acciones en los 40.000 ticks de la v2. Icarus repitió las dos rondas completas de la v2 en cuatro estados, aprobó 5/5 controles en cada una y comprobó la ausencia de valores indeterminados en MISO. Las trazas de órdenes, contabilidad y ciclos coincidieron byte por byte con Verilator en los 40.000 ticks. La simulación de los pines de la imagen final, desempaquetada después de la síntesis, reprodujo las 256 respuestas del comienzo de la práctica anterior y las 288 respuestas del tramo 320–607, un total de 544 bytes cotejados.

La **autoprueba de placa** es una imagen separada con el mismo programa y un maestro interno que envía ese tramo de 288 precios. Desde el reinicio compró 63 y 16 acciones, vendió 63 y 16, y terminó con 10.722 de caja. La simulación del bitstream de la autoprueba terminó con D2 encendido y D1 apagado. Su [archivo, vector y registros](../../selftest/swing30_v2/) permiten llevar la prueba a la placa.

Desde la raíz del proyecto, con Python y OSS CAD Suite instalados, se pueden repetir las pruebas en este orden.

```sh
python3 tools/comparar_practicas.py --rtl verilator
python3 tools/emulate.py --variant swing30_v2 --series build/practica_anterior.csv --output build/rv32_anterior.json
python3 tools/emulate.py --variant swing30_v2 --series tb/practica.csv --output build/rv32_meta.json
python3 tools/project.py build --variant swing30_v2 --tag candidata --archive
python3 tools/comparar_practicas.py --pines
python3 tools/build_swing_selftest.py --variant swing30_v2
```

El comando de comparación sin argumentos mide las cuatro configuraciones y las mitades con la biblioteca estándar de Python. La opción `--rtl iverilog` ejecuta la comparación en cuatro estados. En Windows el lanzador habitual es `py -3`. Se ejecutó en macOS arm64, con Python 3.9.6, Verilator 5.051 (5e4151e3e), Icarus 14.0 (64f13540a), Yosys 0.68+130 (dd83bbad2) y nextpnr-ice40 0.11.1-13 (bc1aec33). Queda pendiente ejecutar el procedimiento en Windows.

La práctica actual procede de `tb/practica.csv`. La anterior se recupera de la copia local del repositorio en `34b2885:tb/practica.csv`. El comparador también admite una copia suministrada en `tb/practica_anterior.csv`. Las huellas SHA-256 de los dos CSV figuran en la [comparación completa](comparacion.csv). La referencia y el programa son [swing30_v2.py](../../../strategy/swing30_v2.py) y [trade_swing30_v2.s](../../../sw/trade_swing30_v2.s). La evidencia incluye los [registros RTL](rtl/), el [emulador](rv32/), el [registro de pines](pines.log) y la [imagen con su manifiesto de síntesis](../../synthesis/swing30_v2/candidata/).

En el laboratorio, con la Go Board conectada al Mac y desde la raíz del repositorio, la autoprueba se carga con `python3 tools/diagnostico_flash_mac.py --prueba-swing30-v2`. Para recibir precios de la maestra se carga `python3 tools/diagnostico_flash_mac.py --program-swing30-v2`. Para reconstruir una ronda registrada por la maestra se usa `python3 tools/verificar_ronda.py captura.csv --ticks 20000 --variante swing30_v2`. El modo de programación realiza lectura de respaldo y verificación final byte por byte.

SHA-256 de la imagen de competencia de 32.220 bytes

```text
09b6347249f27a807531631a814b81283ce995df1a595f41aa5dae7ed382ec90
```
