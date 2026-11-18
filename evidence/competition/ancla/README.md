# Ancla en la competencia

El objetivo de esta variante es superar a comprar y mantener y quedar bien situada ante otras estrategias en mercados desconocidos. La referencia del curso parte de 10.000. Se valora la cartera al último precio, incluso si quedan acciones. En cada ensayo se usa el mismo programa desde el arranque hasta el fin de la ronda.

## Qué decide Espino

El firmware recibe los precios por SPI. Ejecuta la orden pendiente al nuevo precio, considera la comisión de 5 y prepara la respuesta siguiente. Lleva una media entera que avanza una unidad al acumular 128 unidades de error de un mismo signo. Para las compras y ventas ordinarias usa esa media, corregida por el precio de apertura. En términos de precio, la corrección puede mover el punto de referencia hasta 12 unidades. Compra dos unidades bajo ese punto y vende 16 por encima, incluyendo ambos umbrales. Al cotizar una compra intenta reservar 3.000 de caja. El precio de ejecución puede cambiar en el tick siguiente.

A precios de 8 o menos puede usar también la reserva. Espera un rebote hasta 24 y vende en lotes de hasta 63 acciones. Una caída prolongada puede dejar una cartera expuesta a pérdidas importantes. El programa usa 123 instrucciones en 492 bytes de código y utiliza la unidad aritmética base de Espino.

## Selección y evaluación

Se exploraron 972 configuraciones en una primera etapa de 146 rondas y 1.728 en una segunda etapa de 170 rondas. La segunda incorporó resultados de la primera reserva, incluida una debilidad observada en las subidas graduales. El criterio combinó victorias contra comprar y mantener y posición frente a las estrategias de comparación, con igual peso del peor grupo y del promedio de grupos. En la segunda etapa ninguna configuración llegó a 15.000 en ambas prácticas públicas. Se aplicó el mínimo alternativo de 10.000 en ambas. Las dos prácticas formaron parte del desarrollo.

Se congelaron los parámetros de `adaptativa_seleccion.json` antes de la evaluación final. Las 1.210 series finales de 20.000 precios tienen semillas nuevas y hashes distintos de las de la primera reserva. Las familias de generadores sí se repiten y el remuestreo parte de dos prácticas del curso. Se asignó el puesto medio en caso de empate. El top 3 incluye puestos medios de hasta 3.

| Familia reservada | Rondas | Superó a comprar y mantener | Top 3 de 9 | Bajo 10.000 | Patrimonio mediano |
|---|---:|---:|---:|---:|---:|
| Bloques de variaciones históricas | 320 | 274 | 144 | 109 | 11.540,5 |
| Bloques enlazados al mismo precio | 320 | 275 | 150 | 84 | 12.374 |
| Ocho familias sintéticas | 480 | 419 | 215 | 63 | 55.982,5 |
| Tendencias graduales y cambios de nivel | 90 | 90 | 47 | 31 | 50.077 |
| Total | 1.210 | 1.058 | 556 | 287 | 14.710 |

Ancla terminó 687 veces por encima de Swing30 en los mismos mercados. Entre las nueve estrategias locales, Banda obtuvo el mejor puesto promedio (3,74), seguida de Ancla inicial (3,94) y Ancla (4,06). Swing30 promedió 4,59. Ancla registró la mayor frecuencia de victorias sobre el benchmark. El peor cierre de Ancla fue 1.197. El recorte artificial de precios entre 1 y 255 puede producir rebotes y patrimonios extremos en los generadores. La mediana de los 640 remuestreos históricos fue 12.078. Solo 32 de esos 640 llegaron a 25.000.

| Práctica pública de 20.000 precios | Ancla | Swing30 | Banda | Comprar y mantener |
|---|---:|---:|---:|---:|
| META vigente | 10.774 | 32.968 | 7.556 | 9.695 |
| Anterior | 11.917 | 31.739 | 8.798 | 6.497 |

En las prácticas reconocidas hay una ventaja clara para Swing30. Ancla se recomienda para probar con una serie desconocida. Los archivos `final_rondas.csv` y `final_resumen.csv` permiten inspeccionar las semillas, las nueve alternativas y la dispersión. La guía del curso considera las tres series ocultas, la comparación con comprar y mantener y la posición del equipo. El puesto ante equipos reales se determinará en la competencia.

## Comprobaciones y reproducción

En macOS se comprobaron las decisiones y la contabilidad del modelo de instrucciones. El testbench original aprobó sus cuatro comprobaciones con sus 2.000 precios por defecto. Con el testbench instrumentado se compararon, tick por tick, las órdenes calculadas, las ejecutadas y la cartera en META, la práctica anterior y una caminata aleatoria de semilla 7120300. Fueron 60.000 ticks a 100 µs. El mayor tiempo observado entre recepción y decisión fue de 521 ciclos, frente a 2.262 disponibles. La síntesis para iCE40-HX1K alcanzó 43,98 MHz para un objetivo de 25 MHz. Las imágenes de autoprueba y de competencia se comprueban también en simulación de pines con el vector de 288 tramas. Ese vector incluye compras con reserva, compras a precio 8 y ventas en varios lotes.

Desde la raíz de `proyecto-4`, los siguientes comandos reproducen la evaluación final, el ensamblado, las verificaciones y las imágenes. La práctica anterior se obtiene de la revisión Git `34b2885`. La simulación con `project.py` requiere OSS CAD Suite. La búsqueda exploratoria opcional `strategy/fit_ancla.py` requiere NumPy y Numba.

```sh
python3 strategy/validate_ancla.py --final
python3 tools/emulate.py --variant ancla --ticks 20000 --stress --output build/ancla_isa.json
python3 tools/project.py sim --variant ancla --tag meta --ticks 20000 --archive
python3 tools/project.py build --variant ancla --tag candidata --archive
python3 tools/build_swing_selftest.py --variant ancla
python3 tools/verificar_ronda.py evidence/rtl/ancla/meta/decisiones.csv --ticks 20000 --variante ancla
```

La referencia de simulación es portable a Windows con `py -3`. Las pruebas de esta etapa se ejecutaron en macOS. La imagen de competencia está en `evidence/synthesis/ancla/candidata/trade.bin` y la de autoprueba en `evidence/selftest/ancla/test.bin`. Cada directorio tiene su manifiesto.

## Prueba en la Go Board

Desde la carpeta **Arquitectura de Computadores** en el Mac, cargar primero la autoprueba.

```sh
python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-ancla
```

Solo D2 encendido indica que la placa contestó bien las 288 tramas internas. Si se enciende D1 o queda todo apagado en esta etapa, conservar la salida del diagnóstico. Tras observar solo D2, cargar la imagen que atiende a la maestra.

```sh
python3 proyecto-4/tools/diagnostico_flash_mac.py --program-ancla
```

Se espera flash verificada y CDONE alto. Con la imagen de competencia, los LED pueden quedar apagados. Para recuperar Swing30 se usa `--program-swing30`. Durante una ronda con la maestra, registrar el saldo que muestra y, si se dispone de una captura con el formato del verificador, cotejar las respuestas y la cartera mediante `verificar_ronda.py` con `--variante ancla`. La primera ronda con la maestra externa está pendiente.

### Resultado en la Go Board, 17 de noviembre

Ignacio observó D2 con la autoprueba de Ancla, que comprueba 288 respuestas SPI internas. Después cargó la imagen de competencia. Se cotejaron los 65.536 bytes de ambas lecturas finales con los respectivos binarios y su relleno de flash. En ambos casos coincidieron todos los bytes y el registro terminó con CDONE alto.

| Carga | Hora local | Carpeta en `build/flash_mac/` | SHA-256 de los 65.536 bytes leídos |
|---|---|---|---|
| Autoprueba | 23:37 | `p4_flash_1iboj7ei` | `103042fdf278d2d2e29808f9788650a7b0bcd9777552c57c1ddcd8bae35231a6` |
| Competencia | 23:38 | `p4_flash_c5pemu06` | `7d70348ac3bb23b17f42d3af9cafd5a39b3a197e58833aa0406f71998d44a6e5` |
