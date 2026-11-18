# Ensayo para superar 21.000

El 17 de noviembre de 2026 se exploraron variaciones sobre Oscilación para aumentar el patrimonio en la práctica META. Para escoger esta variante se utilizaron las prácticas anterior y META y 72 series de desarrollo ya empleadas en investigaciones previas. Las cifras de esas prácticas están ajustadas a datos conocidos y no son una estimación de resultado futuro.

La alternativa seleccionada modifica el stop ordinario de 16 a 24, la recuperación desde la primera compra de 4 a 2, la desviación de salida de 2 a 4, el límite de permanencia con pérdida en mercado tranquilo de 512 a 768 ticks y la pausa después de liquidar de 256 a 384 ticks. La primera compra, la gestión de precios bajos y las ampliaciones se mantienen. La variante se conserva en `strategy/swing21.py` y `sw/trade_swing21.s`. Su firmware no fue cargado ni probado en la Go Board.

| Serie / medida | Oscilación | Experimental |
|---|---:|---:|
| Práctica anterior, patrimonio | 23.339 | 18.945 |
| Práctica META, patrimonio | 20.684 | 22.729 |
| Práctica META, caída máxima | 4.217 | 2.390 |
| 240 series sintéticas nuevas, patrimonio mediano | 45.834,5 | 47.239 |
| 240 series sintéticas nuevas, pérdida de capital | 34 | 28 |
| 30 remuestreos de práctica anterior, patrimonio mediano | 11.078 | 10.023,5 |
| 30 remuestreos de práctica anterior, pérdida de capital | 12 | 15 |
| 30 remuestreos de META, patrimonio mediano | 9.312 | 10.700,5 |
| 30 remuestreos de META, pérdida de capital | 20 | 12 |

Los remuestreos utilizan bloques de la serie correspondiente y no son mercados independientes del historial. Las proporciones de familias sintéticas son decisiones del ensayo y no predicen las probabilidades de competencia. Las 300 rondas de reserva utilizan semillas nuevas posteriores a la selección. Sus hashes y resultados se conservan en `rondas.csv`. La reproducción en macOS utiliza `python3 strategy/validate_21.py` desde la raíz del proyecto y Git para recuperar la práctica anterior.

La versión cargada de Oscilación conserva la prueba interna física con D2. La alternativa pasó el modelo de instrucciones en META y 14 secuencias de estrés y fue sintetizada como `evidence/synthesis/swing21/experimental/trade.bin`. La validación RTL se documenta en `evidence/rtl/swing21/`. La comunicación con la maestra física permanece pendiente para ambas variantes.

## Revisión previa a la carga física

En macOS se volvió a ensamblar y sintetizar `swing21` desde las fuentes. Tanto el HEX de 237 instrucciones como el binario de competencia coincidieron byte por byte con los archivos archivados. El binario tiene 32.220 bytes y SHA-256 `03c815f7aaa253f20f8dc0e5abc2244a766aa95c142eab8af034c877ce52e341`. El ruteo alcanzó 45,23 MHz para un reloj de 25 MHz.

| Comprobación | Resultado reproducido |
|---|---|
| Testbench original del curso, sin editar, 2.000 ticks META | 4/4 controles, patrimonio 10.730 con 14 en caja y 57 acciones a 188 |
| Testbench instrumentado, 20.000 ticks por práctica | 5/5 en cada serie. META 22.729 y anterior 18.945, ambas con cero acciones al cierre |
| Tiempo entre precio y respuesta a intervalos de 100 µs | Máximo observado de 1.177 ciclos en META y 1.173 en la anterior, frente a 2.262 disponibles |
| Vector de 288 precios a intervalos de 1 ms y 10 ms | 5/5 controles en cada ronda. Misma secuencia de ocho órdenes y 16.449 de patrimonio |
| Pines de las imágenes empaquetadas, comprobados con Icarus | Autoprueba con D2 y D1 apagado. Imagen de competencia con 288/288 respuestas, incluidas cuatro compras y cuatro ventas |
| Reglas de salida y reentrada | Assembly y referencia coincidieron en el stop de 24, los dos umbrales de recuperación, el vencimiento a 768 ticks y las señales de reentrada a 383, 384 y 385 ticks de la liquidación |
| Reserva de 300 rondas | La repetición produjo el mismo CSV completo. SHA-256 de `rondas.csv` con las dos prácticas incluidas: `7e016dc49c5194be13687e3353c43b3a3e5baa2e1831455536eb8bbec39d738f` |

Las regresiones de los límites se ejecutan desde la raíz con `python3 tools/test_swing21_isa.py`. El test de pines se reproduce con `python3 tools/build_swing_selftest.py --variant swing21`. Los registros están en [evidence/selftest/swing21](../../selftest/swing21/). Para repetir las rondas RTL a las dos cadencias lentas, usar `python3 tools/project.py sim --variant swing21 --series evidence/selftest/swing21/precios.csv --ticks 288 --period-ns 1000000 --tag control_1ms` y repetir con `--period-ns 10000000 --tag control_10ms`.

La lectura USB desde el entorno de revisión terminó antes de la programación. Las dos lecturas de iceprog devolvieron código 2 al buscar el FTDI. La observación de D2 en la Go Board y la prueba SPI con la maestra corresponden a los pasos del [procedimiento físico](../../../docs/validacion_fisica.md).
