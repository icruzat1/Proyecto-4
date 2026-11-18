# Desafío de 100.000

Ensayo del 17 de noviembre de 2026 en macOS. La candidata experimental Canal100R parte con 10.000. Cada orden solicita hasta 63 acciones, se ejecuta al precio siguiente y paga 5 si se ejecuta alguna acción. El patrimonio final suma caja y acciones valoradas al último precio.

| Práctica de 20.000 ticks | Caja final | Acciones × precio final | Patrimonio | Comisiones | Caída máxima desde un máximo |
|---|---:|---:|---:|---:|---:|
| META | 35.771 | 504 × 160 | 116.411 | 7.430 | 17.238 |
| Anterior | 35 | 1.166 × 98 | 114.303 | 9.270 | 9.920 |

## Qué aprendió

El ajuste de la tabla exploró seis pares de indicadores, tres resoluciones y 75.060 evaluaciones con repetición. Se prefirió aumentar el menor saldo de las dos prácticas. Para elegir entre las configuraciones que llegaron a la meta también se usaron ocho remuestreos de desarrollo. Ambas prácticas influyeron en los parámetros. Durante una ronda, el procesador solo usa el precio recibido y su historial.

La tabla elegida tiene 15 filas y 16 columnas. Busca el rebote desde el mínimo del bloque de 256 precios actual y el anterior, y el cambio desde la apertura del bloque anterior de 1.024. Cada celda ordena comprar, vender o continuar con la señal previa. La maestra limita las operaciones por saldo y tenencias.

Canal100R añade una reserva. Si el patrimonio alcanza 8.000 o baja de esa cifra, intenta liquidar, espera precios de 1 o 2 para volver a comprar y empieza a vender desde 18. Se necesita más de un tick para liquidar una posición grande. La regla de precio bajo nació de 144 combinaciones en 40 remuestreos de desarrollo antes de abrir la muestra final. La prueba temporal también reajustó la tabla exclusivamente con los primeros 12.000 precios de cada práctica y reinició la cartera al evaluar los últimos 8.000. Cerró con 5.994 en la anterior y 13.339 en META. El diseño de la búsqueda ya había utilizado ambas series.

## Evaluación final en software

Cada variante recibió las mismas rondas de 20.000 ticks. Las semillas de este lote se reservaron hasta fijar la regla de reserva. Los remuestreos concatenan bloques de 128 cambios históricos y recortan el precio al intervalo 1–255. Ese límite favorece la regla especial si una serie llega a precios de 1 o 2 y luego rebota. En las prácticas originales el mínimo fue 72 en la anterior y 100 en META.

| Mercado | Variante | Final ≥100.000 | Final ≥75.000 | Final <10.000 | Mediana final |
|---|---|---:|---:|---:|---:|
| 60 remuestreos históricos | Canal100R | 9 | 9 | 45 | 8.002,5 |
| 60 remuestreos históricos | Canal100 | 2 | 2 | 47 | 6.991 |
| 60 remuestreos históricos | Swing30 | 0 | 0 | 30 | 10.173,5 |
| 240 sintéticas, ocho familias | Canal100R | 106 | 112 | 95 | 40.785,5 |
| 240 sintéticas, ocho familias | Canal100 | 76 | 78 | 97 | 15.906 |
| 240 sintéticas, ocho familias | Swing30 | 29 | 56 | 36 | 46.748,5 |

La mayor caída desde un máximo para Canal100R fue 600.847 en los remuestreos y 651.959 en las sintéticas. La caída puede superar el capital inicial cuando ocurre después de una subida grande. La comparación completa está en [reserva.csv](reserva.csv).

Se probó además una versión que liquida al tocar 75.000 o al caer a 8.000 y mantiene la caja después. En ambas prácticas conocidas cerró sobre 75.000. En su propio lote reservado llegó a esa meta en 0/60 remuestreos y 1/240 sintéticas. El precio de ejecución siguiente y la venta en lotes pueden dejar el saldo final por debajo del umbral. [Alternativa de 75.000](alternativa75.csv)

## Firmware y comprobación

En Canal100R el procesador Espino calcula la posición en la tabla y el patrimonio para activar la reserva. Los dos CSV completos coincidieron con la referencia en las órdenes y la cartera tick por tick. La mayor latencia observada en las dos prácticas fue 1.102 ciclos de los 2.262 disponibles. El testbench original aprobó sus cuatro comprobaciones. Se reprodujo además en RTL la ronda de bloques de la práctica anterior con semilla 3560005 para probar que se activa la reserva. Se eligió deliberadamente una ronda que la activa. Cerró con 363.276, con una caída máxima de 236.122. [Registros RTL](../../rtl/channel100r/) · [Síntesis](../../synthesis/channel100r/candidata/)

La autoprueba de 288 tramas recorre una compra, la caída que activa la reserva, ventas, nuevas compras a 2 y la liquidación final. El vector controlado deja 209.001 en caja y cero acciones. Para la prueba de placa, desde la carpeta Arquitectura de Computadores, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-canal100r`. Solo D2 indica coincidencia de las 288 respuestas. La imagen para la maestra se carga con `--program-canal100r`. Para recuperar Swing30 se usa `--program-swing30`. La prueba física de Canal100R y el puntaje de la maestra quedan pendientes. [Vector de control y registros de pines](../../selftest/channel100r/)

## Reproducción desde proyecto-4

- `python3 strategy/fit_channel100.py` reproduce el ajuste de la tabla con NumPy y Numba. La semilla es 198761. La validación de las estrategias congeladas usa la biblioteca estándar.
- `python3 strategy/validate_channel100.py --ensayo reserva` reproduce la comparación final. Las opciones `base`, `objetivo75` y `piso` reproducen los ensayos anteriores con sus propias semillas.
- `python3 tools/project.py sim --variant channel100r --tag meta --ticks 20000` simula el SoC con la práctica META. Para la anterior, exportar el CSV de `git show 34b2885:tb/practica.csv` y pasar su ruta relativa con `--series`.
- `python3 tools/project.py build --variant channel100r --tag candidata --archive` sintetiza la imagen. `python3 tools/build_swing_selftest.py --variant channel100r` genera la autoprueba y simula los pines a partir de ambas imágenes empaquetadas.
- `python3 tools/verificar_ronda.py evidence/rtl/channel100r/meta/decisiones.csv --ticks 20000 --variante channel100r` reconstruye el patrimonio desde el registro RTL. Para una medición física se usa el CSV capturado desde el reinicio de la maestra.

El 17 de noviembre, Ignacio informó que D2 se encendió en la autoprueba física. La lectura final en `build/flash_mac/p4_flash_womr544n` coincide con los 32.220 bytes de la imagen de autoprueba, con el espacio restante borrado y CDONE en alto. A continuación cargó la imagen de competencia. La lectura final en `build/flash_mac/p4_flash_7jc4jyot` coincide con los 32.220 bytes de esa imagen, con el espacio restante borrado y CDONE en alto. La conexión con la maestra está pendiente de comprobación física.

La simulación, la síntesis y la autoprueba física se ejecutaron en macOS. Queda pendiente la ejecución en Windows.
