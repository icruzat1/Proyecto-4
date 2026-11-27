# Swing30 v2 en la práctica multimercado

La entrada de todos los ensayos es el `practica.csv` original suministrado para el proyecto. Los 20.000 precios, en su orden original, coinciden fila por fila con el archivo entregado. El CSV contiene `tick` y `price`, con ticks consecutivos desde 0 hasta 19.999. La corrida principal parte con 10.000 de caja y cero acciones. Cada orden se ejecuta en el tick siguiente, con un máximo de 63 acciones y una comisión de 5 por ejecución efectiva. El cierre valora las acciones al último precio.

| Ronda completa | Swing30 | Swing30 v2 |
|---|---:|---:|
| Patrimonio final | 31.739 | **33.794** |
| Caja final | 7.043 | 9.098 |
| Acciones al cierre, a 98 por acción | 252 | 252 |
| Órdenes ejecutadas | 96 | 104 |
| Comisiones pagadas | 480 | 520 |
| Caída máxima en unidades | 11.031 | 9.671 |
| Caída máxima relativa desde un pico | 30,47 % | 26,27 % |
| Latencia máxima de llegada del precio a publicación de la orden | 1.173 ciclos | 429 ciclos |

La diferencia neta es 2.055, equivalente al 6,47 % del cierre de Swing30. Ambas versiones terminaron con las mismas 252 acciones. Toda la diferencia final está en la caja. El programa v2 se evaluó con los parámetros ya implementados.

## Cierre con cartera continua y con reinicios

El archivo agregado carece de etiquetas de empresa o límites de mercado. La tabla utiliza cuatro cortes cronológicos iguales, contiguos y exhaustivos. Las columnas continuas conservan caja, acciones, órdenes pendientes e historial desde el primer tick. Las columnas con reinicio empiezan cada tramo en 10.000, con inventario y memoria de precios vacíos.

| Ticks inclusivos | Cierre continuo Swing30 | Cierre continuo v2 | Cierre con reinicio Swing30 | Cierre con reinicio v2 |
|---|---:|---:|---:|---:|
| 0–4.999 | 18.921 | 19.337 | 18.921 | 19.337 |
| 5.000–9.999 | 31.524 | 32.134 | 15.264 | 15.264 |
| 10.000–14.999 | 28.725 | 30.691 | 9.368 | 9.798 |
| 15.000–19.999 | 31.739 | 33.794 | 11.961 | 12.109 |

Entre los ticks 10.000 y 14.999, Swing30 perdió 2.799 en la cuenta continua y la v2 perdió 1.443. La v2 conservó 1.356 unidades adicionales en ese intervalo. En los ensayos con reinicio mejoró en tres tramos y empató en uno. La tercera corrida independiente acabó 202 por debajo del capital inicial.

## Reglas y verificación

La v2 exige un precio estable o al alza para añadir acciones dentro de la banda de refuerzo. En modo tranquilo, a partir de 256 ticks desde la primera ejecución de una posición ordinaria, la liquida si el precio avanza menos de 8 unidades sobre la entrada. Activar solo el refuerzo lleva el patrimonio a 32.391. Activar solo la salida lo lleva a 33.240. Las dos reglas juntas dan 33.794. La contabilidad en RV32E agrupa las acciones de ocho en ocho y completa el resto por unidad.

Se compararon el modelo y el RTL de ambas versiones, tanto para la serie completa como para cada ensayo independiente. Se cotejaron el byte ejecutado, la siguiente decisión, caja, acciones y patrimonio en cada tick. En la ronda completa, un segundo emulador de RV32E verificó también la caja y el inventario internos. A 25 MHz, el máximo de la v2 fue 17,16 µs de un presupuesto de 2.262 ciclos en la ronda de 100 µs. La conexión física de esta versión a la maestra queda pendiente.

- [Resultados del modelo, entradas y cierres por intervalo](comparacion.csv).
- [Carteras y órdenes ejecutadas de ambas versiones en los 20.000 ticks](comparacion_por_tick.csv).
- [Resultados del RTL de las dos rondas completas y los ocho ensayos con reinicio](resumen_rtl.csv).
- [Registros de los simuladores y el emulador](registros/).
- [Programa RV32E](../../../sw/trade_swing30_v2.s) y [referencia de la estrategia](../../../strategy/swing30_v2.py).

## Repetición

Desde la raíz del proyecto o del ZIP, Python 3.9 o posterior ejecuta la comparación de referencia con su biblioteca estándar.

```sh
python3 tools/comparar_practicas.py
```

Con OSS CAD Suite instalado, estos comandos reproducen la prueba RTL y comprueban la imagen de competencia con los primeros 256 precios. La autoprueba emplea los 288 precios de los ticks 320–607 del mismo archivo. La imagen de competencia se carga por separado para recibir precios de la maestra.

```sh
python3 tools/comparar_practicas.py --rtl verilator
python3 tools/project.py build --variant swing30_v2 --tag candidata --archive
python3 tools/comparar_practicas.py --pines
python3 tools/build_swing_selftest.py --variant swing30_v2
```

Se ejecutó en macOS arm64 con Verilator 5.051, Icarus 14.0, Yosys 0.68+130 y nextpnr-ice40 0.11.1-13. Los parámetros se fijaron antes de estas corridas. La serie ya era conocida durante el desarrollo.

Huellas SHA-256

```text
practica.csv         9db90594ce790c7d046f4045a0affcefdb04012a7f2e2ab989ba45d15794ec7f
precios como bytes   1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113
trade.bin            09b6347249f27a807531631a814b81283ce995df1a595f41aa5dae7ed382ec90
```
