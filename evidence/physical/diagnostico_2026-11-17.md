# Diagnóstico físico — 17 de noviembre de 2026

Go Board identificada por fotografía y FTDI 0403:6010 detectado por macOS. La prueba de identificación de flash desde el terminal del usuario devuelve FF FF FF FF; también se observó con velocidad reducida y con dos instalaciones de iceprog. Ver `flash_id_apio.log`. La versión de iceprog devuelve salida normal pese a la advertencia; no se debe considerar identificación válida.

La prueba de carga temporal del bitstream window terminó con CDONE bajo, por lo que la configuración no se considera exitosa. Ver `intento_sram.log`. El bitstream utilizado tiene SHA-256 5376bec3224452fd35223028a86bcc0392caf0f8ea369be89a25474a3df1e97e. No se realizó escritura de flash. No se probó conexión SPI con maestra ni funcionamiento del algoritmo en FPGA.

El Mac detecta la interfaz USB, pero el proceso del agente no logra abrir el dispositivo en su entorno de ejecución. El terminal del usuario sí accede a FTDI. No se ha determinado la causa de la lectura inválida; no permite concluir que la placa o la flash estén dañadas. La documentación y el código de programación no deben tratar estas pruebas como exitosas.

Una prueba posterior con `iceprog -R` desde el terminal del usuario obtuvo dos lecturas idénticas de 65.536 bytes a velocidades distintas. SHA-256 `7cbbcf79b94c32f9012a9b8188544cc87417c8e90aad42a61b33ab226f01cc77`. Ambas muestran la palabra de sincronización iCE40 `7e aa 99 7e`, los bytes de la flash desde el offset 32.220 hasta el fin del bloque son `FF`, y CDONE vuelve a alto. Los bytes no coinciden con los bitstreams locales del Proyecto 1 ni con la variante window. El identificador sigue dando `FF FF FF FF`. Se confirmó la lectura del contenido y queda pendiente la escritura y su verificación física.

## Carga de la variante window

La grabación desde el terminal del usuario terminó con `VERIFY OK` y `cdone: high`. La lectura posterior de 65.536 bytes coincide exactamente con el bitstream window de 32.220 bytes seguido de bytes `FF`. SHA-256 de la lectura: `f1f820bb01fa64cf24c44160258ee6a17bd7ad29687e97adf530ad5e1d2732c1`. El respaldo de la flash anterior y los registros están en esta carpeta. La consulta de identificación sigue devolviendo `FF`. La ejecución del algoritmo y la comunicación SPI todavía no se han probado físicamente.

## Prueba interna y restauración

Se cargó una imagen de prueba que genera 66 transacciones SPI internas con la variante window. El usuario observó D1 encendido en la primera ejecución, indicación de fallo. En una segunda imagen de diagnóstico observó solamente D3, patrón correspondiente a la respuesta esperada y ausencia de fallo. Al volver a cargar la primera imagen observó D2, indicación de éxito. Las observaciones de LEDs provienen del usuario. El primer fallo no se reprodujo y su causa permanece sin determinar. La prueba no utiliza los pines SPI externos.

Posteriormente se restauró la imagen de competencia window. El registro confirmó `VERIFY OK`, `cdone: high` y una lectura de 65.536 bytes igual al bitstream window seguido de bytes `FF`; su SHA-256 es `f1f820bb01fa64cf24c44160258ee6a17bd7ad29687e97adf530ad5e1d2732c1`. Pendiente comprobar comunicación SPI externa y reinicios físicos repetidos.

## Prueba de compra y venta

La imagen ampliada se cargó y verificó. El usuario observó D1 en la primera prueba de 68 transacciones. La imagen de diagnóstico posterior indicó D2 y D4, correspondientes a errores en la respuesta de compra y venta. La imagen para mostrar el byte de compra indicó todos los LEDs apagados, tanto con SW1 suelto como pulsado, según el usuario. Esto es compatible con una respuesta `00` o con que el visor no haya completado la prueba. Su circuito post-ruteo simulado muestra `50`. La causa está pendiente de confirmar. Actualmente se encuentra cargada una imagen de diagnóstico, no la versión de competencia.

## Observaciones adicionales

En la prueba de 68 transacciones el usuario observó D1, que indica fallo. La imagen de diagnóstico de compra y venta mostró D2 y D4, correspondientes a respuestas distintas de las esperadas en los ticks de compra y venta. En el visor de compra no observó LEDs con SW1 suelto ni presionado; el valor cero es compatible con no haber completado el visor. El observador de avance mostró D1 únicamente, indicando que el generador concluyó sin los tres estados esperados de esa imagen. La prueba de tráfico mostró solo D1; la prueba de arranque mostró los cuatro LEDs; y la prueba de bus también mostró los cuatro. Estas observaciones provienen del usuario y son resultados de imágenes distintas, por lo cual no prueban simultáneamente todos los estados de una misma ejecución. La causa de las diferencias sigue sin determinar.

## Lectura UART de estado

El usuario confirmó los cuatro LEDs encendidos en la imagen `--uart-estado`. Tras limpiar el búfer y extender la captura, la lectura sin reprogramar de `/dev/cu.usbserial-101` obtuvo 476 bytes `AF` consecutivos; se conserva `uart_estado_2026-11-17.json`. Este estado indica que el generador terminó y que se observaron al menos una solicitud de datos y lecturas de estado y precio SPI. No cuenta transacciones ni demuestra que la estrategia haya respondido correctamente a las 68. La captura anterior incluía 510 bytes `55` de calibración y solo dos `AF`; el límite anterior de 512 bytes explica por qué no alcanzó el umbral de identificación. La FPGA sigue con la imagen de diagnóstico y las diferencias en respuestas de compra y venta siguen abiertas.

## Primera lectura UART de compra

La imagen `uart_compra` terminó la secuencia (D1 observado). El puerto serial entregó 11.407 bytes `B4`; el lector los rechazó porque esperaba `A0`–`AF`. Un inicio de recepción desplazado puede interpretar el flujo repetido `A3` como `B4`; esta hipótesis no identifica por sí sola la respuesta física. Se reconstruyó la imagen con cuatro bits de reposo adicionales entre tramas para facilitar la sincronización. En simulación RTL la nueva imagen transmite `A3`; la síntesis y el ruteo indican 1273/1280 celdas y 44,82 MHz frente al reloj de 25 MHz. Queda pendiente comprobar la imagen corregida en la placa.

La imagen de compra con separación de tramas se grabó y verificó; el usuario observó D1, fin de secuencia. El Mac recibió 8.216 bytes `A1` y un byte `E8`, lo que indica bit 6 en cero en esa prueba; el RTL esperaba `A3`. La simulación de la red tras síntesis y ruteo también produjo `A3` (sin modelar efectos eléctricos). Sigue abierta la causa de la diferencia y no demuestra si es un problema del procesador, de la prueba interna o de las condiciones físicas. Una nueva imagen de observación del progreso del precio y la ventana está preparada, pero aún no fue probada en la placa.

En la imagen de progreso, el usuario observó D1 y la captura contiene 8.254 bytes `A1`: terminó el generador, sin indicadores de lectura de precio ni de aceptación de ventana después de iniciarse el tick 64, ni de ventana llena durante la prueba. Esta observación se limita a esa imagen instrumentada; no demuestra por sí sola la causa ni identifica cuándo dejó de avanzar el procesador.

La prueba con un intervalo de aproximadamente 2,62 ms entre precios también terminó con D1 y reportó `A1`. En esta imagen tampoco se detectaron los indicadores observados a partir del tick 64; aumentar el intervalo no resolvió la diferencia. Esto no reemplaza la prueba con maestra ni verifica los tiempos oficiales.

En la imagen de inicio, el usuario observó D1 y el registro contiene 8.214 bytes `AF`: en esta ejecución se observaron al menos una lectura de estado SPI, una lectura de precio y una aceptación de precio por la ventana. No demuestra cuántos precios se procesaron. Las imágenes de progreso e inicio son distintas y no deben considerarse señales de una misma ejecución.

La prueba `uart-conteo` devolvió `A1` y el usuario observó D1: en esa imagen el contador detectó menos de dos aceptaciones de la ventana. El resultado no distingue cero de una y no equivale a la prueba anterior, que usa otra imagen. Se preparó `uart-paso` para observar consulta de BUSY, publicación SPI y segunda lectura de precio; pendiente resultado físico.

En `uart-paso`, el usuario observó D1 y el Mac recibió 8.252 bytes `AF`: tras una aceptación de ventana se observó una consulta BUSY y una escritura de decisión SPI, además de una segunda lectura de precio. Esto corresponde a otra imagen y no invalida el resultado previo de `uart-conteo`. Se preparó una prueba de cinco reinicios y lecturas de la misma imagen, sin escritura en flash, para investigar su repetibilidad.

Se repitió cinco veces la lectura con reinicio de la misma imagen `uart-paso`, comprobando en cada ocasión el contenido de flash y CDONE: `A1, A1, AF, A1, A1`. Hay variación en las señales observadas en la placa; no se ha identificado la causa. Se preparó una imagen de diagnóstico con POR de 255 ciclos (antes 15) y el generador retenido hasta la salida de reset. Simulación RTL y síntesis/ruteo pasan; pendiente comparar cinco reinicios en hardware. No modifica todavía la imagen de competencia.

La imagen con POR más largo y generador retenido devolvió `AF` en cinco de cinco reinicios. Es evidencia favorable de esa imagen instrumentada, pero se modificaron simultáneamente el reset y el inicio del generador, por lo que no identifica cuál cambio produjo la diferencia. Tampoco verifica la estrategia de competencia ni la maestra externa. Se preparó la imagen `trading-reset`, que evalúa 68 respuestas y compra/venta con el arranque modificado; pendiente observación física.

La prueba `trading-reset` se cargó y verificó; el usuario observó D2. En esa ejecución, la imagen comprobó las 68 respuestas esperadas, incluidas compra `50` y venta `90`, con maestro SPI interno y arranque modificado. Sin embargo, su POR de 255 ciclos termina después de los 4 µs de espera inicial del testbench oficial: podría perder la primera trama. Por ello no se adopta esa duración sin cambios. Se preparó una variante de 63 ciclos (~2,52 µs a 25 MHz); el test de 68 transacciones pasó en RTL y la síntesis. Su comportamiento físico y su arranque con maestra externa siguen pendientes.

El usuario observó D2 en la variante `trading-reset63`: pasó una ejecución física de las 68 transacciones internas, incluidas compra y venta. El test interno espera a que se libere reset antes de enviar precios y no valida las señales externas ni prueba cinco reinicios de esta imagen. La candidata de competencia con POR de 63 ciclos se sintetizó aparte, SHA-256 `fdb2ad2c2a3f785cb76a51e25724467dd0b86ad5c5f8390bd044f59b1a3a20df`; todavía no se ha programado ni probado físicamente. El test suministrado espera 4 µs antes de seleccionar la primera trama, superior a los ~2,52 µs del nuevo POR a 25 MHz; las demás condiciones de arranque con la maestra física siguen pendientes.

La candidata de competencia de 63 ciclos pasó la regresión rápida y la simulación de 20.000 precios, equivalente a la referencia (patrimonio 11.003, 33 órdenes, latencia máxima 317 ciclos). Su SHA-256 sigue siendo `fdb2ad2c2a3f785cb76a51e25724467dd0b86ad5c5f8390bd044f59b1a3a20df`; estos resultados no son una prueba con la maestra ni una validación física de esa imagen exacta.

La candidata window de 63 ciclos se programó desde el Mac con `--program-reset63`. El registro `programacion_window_reset63.log` informa `VERIFY OK` y CDONE alto; la lectura de 65.536 bytes coincidió con el bitstream `fdb2ad2c2a3f785cb76a51e25724467dd0b86ad5c5f8390bd044f59b1a3a20df` seguido de `FF`. El usuario observó los LED apagados. La versión de competencia no escribe el registro de LED, que se inicializa a cero, por lo que ese patrón es compatible con el diseño y no constituye una prueba funcional. Quedan pendientes las transacciones con la maestra externa, el arranque sincronizado y verificar el resultado en placa de esa imagen exacta.

## Prueba interna de la candidata de actividad

El usuario observó únicamente D2 tras cargar `--prueba-actividad`. En esta ejecución física el comparador interno recibió por MISO las 288 respuestas esperadas, incluidas compras y ventas. El registro `programacion_prueba_actividad.log` confirma la verificación de la flash y CDONE alto. Los primeros 65.536 bytes releídos coinciden con `evidence/selftest/activity/test.bin` y el relleno FF. El SHA-256 de la lectura fue `4c061f21f6c1a843a055c9857e8f9de00dfc41736e41b02cc9f36f0a774f6d84`.

Al aplicar las reglas de cartera a esas respuestas y precios se obtienen 3.760 en caja y 63 acciones a 100, patrimonio 10.060. Es un valor reconstruido. La placa comunica el resultado del comparador por D2. La prueba con la maestra externa sigue pendiente.

## Carga de actividad para la maestra externa

El usuario ejecutó `--program-actividad` en su Mac y observó D1–D4 apagados. El registro `programacion_actividad_externa.log` contiene `VERIFY OK` y CDONE alto. La lectura final de 65.536 bytes coincide con los 32.220 bytes de `evidence/synthesis/activity/candidata/trade.bin` seguidos de relleno FF. El SHA-256 de esa lectura es `ba0d4c3ad23be609290e6dbb00bc226541fe54267ed95437eea5a387fd3300a7`. Las dos lecturas previas coinciden con la imagen del diagnóstico interno. El firmware de competencia deja los indicadores de usuario apagados y espera los precios por SPI. Queda pendiente la ronda con la maestra externa.

## Carga de rebote filtrado para la maestra externa

El Mac grabó primero la prueba interna (`--prueba-filtrada`) y después la imagen externa (`--program-filtrada`). En ambas cargas iceprog registró `VERIFY OK` y CDONE alto. En cada caso los 65.536 bytes de la lectura final coincidieron con los 32.220 bytes del bitstream y el relleno FF. Las dos lecturas previas a cada grabación coincidieron también con la imagen que precedía a esa carga.

| Carga | SHA-256 del bitstream | SHA-256 de la lectura final | Registro |
|---|---|---|---|
| Prueba interna filtrada | `5ba1a63faf9819da65252e1b75d54d8f21f957f4ae58a21bd849750ad095997e` | `998cfe727bfdcb7d26c91d88aadd49d6d12dcd435433226d16edaeaab2bb218c` | `programacion_prueba_filtrada.log` |
| Competencia filtrada | `3a9551d5b2f75144b5c67b18ff22dbd27805d02a0b8cda3badb58d560304fed3` | `bac217024af85e12d4f4072b8d53bab7317aaf0b8872696b579d0351cfd12031` | `programacion_filtrada_externa.log` |

En la prueba interna, solo D2 indica las 288 respuestas correctas. La captura de terminal conserva la leyenda del diagnóstico. Queda sin registrar qué LED se observó durante esa carga. La imagen externa quedó instalada, a la espera de una ronda SPI con la maestra.

## Prueba interna de segunda compra

El usuario observó D2 tras ejecutar --prueba-escalada. La Go Board confirmó las 288 respuestas de su maestra interna, incluidas dos compras y dos ventas de 63 acciones. El registro programacion_prueba_escalada.log confirma VERIFY OK y CDONE alto. Las dos lecturas previas coincidieron con la imagen filtrada. La lectura final de 65.536 bytes coincidió con el binario de autoprueba más relleno FF y su SHA-256 fue 4d76a8c36d88c8ce277fac6567afeec0469499493d26e37920fe5e9a6eeefdab. La FPGA tiene cargada la imagen de prueba.

## Carga externa de segunda compra

El usuario ejecutó --program-escalada y observó los cuatro LED apagados. Las dos lecturas anteriores coincidieron con la autoprueba scaled. La grabación registra VERIFY OK y CDONE alto en programacion_escalada_externa.log. La lectura final de 65.536 bytes coincidió con el bitstream scaled y relleno FF. SHA-256 del bitstream c0eca9fa3ddb7dc51dfe6873b02003d044578a44f8da26e09b58f0ae19d6026f. SHA-256 de la lectura 9d932d5148721a9fe84ee9b007fe6d3d3bbde249a0e3b162d903b2208dcc20fe. Pendiente ronda SPI con la maestra externa.


El 17 de noviembre, el usuario informó D2 encendido tras cargar la prueba interna de oscilación, que comprueba 288 respuestas SPI con una maestra interna. Luego cargó la imagen de competencia `swing`. El registro `build/flash_mac/p4_flash_7k67uxxo` indica verificación byte por byte y CDONE alto, y el usuario observó los LED apagados. Queda pendiente la prueba SPI con la maestra física y la medición de una ronda externa.

## Swing21 en Go Board

El 17 de noviembre el usuario informó haber visto D2 encendido después de `--prueba-swing21`. La imagen de autoprueba enciende D2 al completar las 288 respuestas esperadas de su maestra interna. El registro `programacion_prueba_swing21.log` contiene VERIFY OK y CDONE alto. La lectura posterior de 65.536 bytes coincidió con el bitstream de prueba seguido de relleno FF. Su SHA-256 fue `466362aac31dc91937fffa625515d0c64a8686ed40646d9f9989f88ef773ad1b`.

Luego el usuario ejecutó `--program-swing21`. La lectura previa coincide con la imagen de prueba y `programacion_swing21_externa.log` contiene VERIFY OK y CDONE alto. La lectura posterior de 65.536 bytes coincidió con el bitstream de competencia seguido de relleno FF. Su SHA-256 fue `3773d9431d05d66b43e5be5abeaba9f9e4da56ffd832637da2b65da86f9b1081`. Falta comprobar el conector y una ronda con la maestra física, incluido el resultado de esa ronda.
