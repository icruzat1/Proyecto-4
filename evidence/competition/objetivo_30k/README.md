# Alcance de 30.000 de patrimonio final

Ensayo del 17 de noviembre de 2026 en macOS. Cada ronda parte con 10.000, paga 5 por orden ejecutada y ejecuta la orden al precio del tick siguiente. Se usa la práctica META vigente y se recupera la anterior desde Git en la revisión `34b2885`. Cada serie tiene 20.000 precios.

Se tomó Swing21 como referencia. El ajuste exploró primero el umbral de precio bajo, el objetivo de salida y el límite de acciones. Luego se muestrearon 49.980 configuraciones distintas (semilla 181125) y se examinaron 69.007 configuraciones en una búsqueda local (semilla 191125, con posible solapamiento con la primera). Se eligió la variante que maximizó el menor de los dos patrimonios públicos en esta última búsqueda. Ambas prácticas participaron en la selección. Se fijaron los parámetros antes de abrir la reserva. La variante usa información disponible al emitir la orden.

En mercado tranquilo arma la compra desde cinco unidades por debajo de la media de 64 ticks, espera un rebote de tres y exige un precio mayor que la apertura de referencia menos 16. Para salir por recuperación exige ocho unidades sobre la media y doce sobre la entrada. Corta la pérdida ordinaria a 20 y limita la espera con pérdida a 256 ticks en mercado tranquilo. La pausa tras liquidar es de 128 ticks. Una compra ejecutada a 76 o menos se mantiene hasta una subida de 64 desde la entrada, con la regla de precio bajo independiente del stop ordinario. Conserva el máximo de 63 unidades por orden.

| Práctica | Swing21 | Candidata | Caída máxima Swing21 | Caída máxima candidata |
|---|---:|---:|---:|---:|
| META | 22.729 | 32.968 | 2.390 | 4.804 |
| Anterior | 18.945 | 31.739 | 3.108 | 11.031 |

Dos implementaciones de software reprodujeron esos patrimonios, cantidades de órdenes y caídas máximas. Las decisiones de la candidata son experimentales.

| Reserva | Variante | Mediana final | Rondas con pérdida | Rondas ≥25.000 | Rondas ≥30.000 |
|---|---|---:|---:|---:|---:|
| 240 sintéticas, ocho familias | Swing21 | 48.373 | 34 | 165 | 158 |
| 240 sintéticas, ocho familias | Candidata | 44.808,5 | 34 | 165 | 154 |
| 60 remuestreos por bloques de ambas prácticas | Swing21 | 10.995,5 | 26 | 1 | 0 |
| 60 remuestreos por bloques de ambas prácticas | Candidata | 9.206 | 38 | 0 | 0 |

Las semillas de reserva de las rondas sintéticas parten en 1800000 y las de remuestreo en 1810000. Los bloques conservan 128 variaciones de precio consecutivas de la serie original. La proporción de cada familia obedece al diseño del ensayo. Para la primera prueba con la maestra se conserva Swing21, que superó la autoprueba física y obtuvo mejor mediana en ambos grupos de reserva. El puntaje de la maestra sigue pendiente.

Desde la raíz de proyecto-4 se reproducen las rondas con `python3 strategy/validate_targets.py`. El archivo `rondas.csv` conserva el hash de los precios, el patrimonio, el número de órdenes y la caída máxima de ambas variantes. Esta comparación se ejecutó en macOS.

## Swing30 en el circuito y la Go Board

El firmware Swing30 se ejecutó en la simulación RTL del procesador. En cada práctica coincidieron las 20.000 respuestas y los saldos por tick con la referencia. META cerró con 8 en caja y 206 acciones a 160, un patrimonio de 32.968 tras 540 de comisiones. La práctica anterior cerró con 7.043 en caja y 252 acciones a 98, un patrimonio de 31.739 tras 480 de comisiones. Los registros por tick están en [META](../../rtl/swing30/meta/) y [práctica anterior](../../rtl/swing30/anterior/).

La autoprueba usa una secuencia controlada de 288 precios. Compra cuatro lotes de 63 a 32 y los vende a 108, 120, 124 y 126. Desde 10.000, las ocho comisiones de 5 dejan 32.010 en caja y cero acciones. D2 solo indica que coincidieron las 288 respuestas SPI. La simulación de los bitstreams verificó las 288 respuestas de la imagen de competencia y el D2 de la autoprueba. [Registros de pines y vector](../../selftest/swing30/)

Desde la carpeta Arquitectura de Computadores, en macOS:

1. Ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-swing30` y observar D1 y D2. Si aparece D1 o D2 queda apagado, guardar la salida del comando y conservar la autoprueba para el diagnóstico.
2. Tras observar solo D2, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-swing30` para preparar la prueba con la maestra. Comprobar la verificación byte por byte y CDONE en alto. Para recuperar la versión previa, usar `--program-swing21`.
3. Con la maestra, registrar los precios y respuestas desde el reinicio. Para una ronda de 20.000 ticks con el CSV guardado como `captura.csv` en el directorio actual, ejecutar `python3 proyecto-4/tools/verificar_ronda.py captura.csv --ticks 20000 --variante swing30`. Comparar el patrimonio reconstruido y el informado por la maestra. Los 32.968 se esperan al reproducir la secuencia META completa con las mismas condiciones iniciales.

El 17 de noviembre, Ignacio observó D2 encendido durante la autoprueba física. A continuación cargó la imagen de competencia y el programa informó verificación byte por byte y CDONE en alto. Las lecturas finales de ambas operaciones coinciden en sus 32.220 bytes con los bitstreams de autoprueba y competencia, respectivamente. Los registros locales están en `build/flash_mac/p4_flash_v_at9az4` y `build/flash_mac/p4_flash_p2y6b3ma`. La observación del LED fue comunicada por Ignacio.

Las comprobaciones de simulación, síntesis y programación se ejecutaron en macOS. Quedan pendientes la conexión y el resultado con la maestra y la ejecución en Windows.
