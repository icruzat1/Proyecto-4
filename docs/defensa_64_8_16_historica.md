> **Archivo histórico:** defensa de la reversión 64/8/16 utilizada en la comparación inicial de hardware. No describe la estrategia Ancla de SW1. La guía para SW1 está en [defensa.md](defensa.md).

# Guía de defensa del Proyecto 4

Esta guía explica el diseño. Las cifras de rendimiento, recursos y resultados deben consultarse en la evidencia de la variante que se presente. Un resultado de simulación no demuestra que la conexión física con la FPGA maestra funcione.

## Explicación de un minuto

Espino recibe cada precio por SPI, actualiza su copia de la cartera con la orden anterior y decide si comprar, vender o mantener. Compara el precio con la media de los **64 precios anteriores**. Si está al menos 8 unidades bajo esa media, solicita completar una posición de 16 acciones; si está al menos 8 unidades sobre ella, solicita vender la posición. Durante los primeros 64 precios solo observa.

La orden calculada ahora se transmite en la próxima transacción y se ejecuta al precio de esa transacción. El programa reproduce ese retraso, la comisión y el recorte de cantidades. La referencia Python permite comparar decisiones y cartera. Las dos alternativas de hardware aceleran cálculos; Espino sigue leyendo el precio, manteniendo la contabilidad y escribiendo la decisión.

## Estrategia y contabilidad

**¿Por qué 64, 8 y 16?** La ventana 64 y el umbral 8 corresponden a la candidata elegida en una exploración de ventanas y umbrales. La posición objetivo de 16 se fijó como una exposición inicial acotada y permite bucles contables cortos. No son parámetros óptimos demostrados. La selección y sus limitaciones están en [estrategia.md](estrategia.md) y `evidence/strategy/`.

**¿Por qué no calcular una división para la media?** Para la suma previa `S`, el precio `p` y una ventana de 64, usamos `d = 64p − S`. Comprar cuando `d ≤ −512` y vender cuando `d ≥ 512` equivale a comparar con una distancia de 8 a la media, sin truncar esa media mediante división entera. Las igualdades están incluidas.

**¿Se incluye el precio actual en la media?** No. Primero se calcula la diferencia respecto de los 64 precios anteriores y después se reemplaza el precio más antiguo por el actual. Con índices desde cero, los ticks 0 a 63 son calentamiento; el tick 64 es el primero que puede emitir una orden. La variante MMIO devuelve también la diferencia respecto de la suma anterior, aunque actualiza su ventana internamente.

**¿Cómo se mantiene la suma?** Una ventana circular conserva los precios. Cuando está llena, se resta el precio antiguo y se suma el nuevo. No se recorren 64 entradas en cada tick. Durante el calentamiento se añaden precios sin restar datos todavía no válidos.

**¿Qué significa objetivo de 16 acciones?** No se compran otras 16 cada vez que aparece una señal. Si ya hay `a` acciones, la solicitud de compra es `16 − a`, cuando esa cantidad es positiva. Una señal de venta solicita vender la posición. La caja disponible puede impedir completar el objetivo.

**¿Cuál es el retraso exacto?** Al recibir `p_n`, la maestra ejecuta la decisión `D_(n−1)` transmitida durante esa transacción. Espino calcula entonces `D_n`, que se ejecutará con `p_(n+1)`. La primera decisión transmitida es mantener. La decisión calculada con el último precio queda pendiente y no debe contarse como una operación ejecutada.

**¿Cómo sabe Espino su caja si no recibe el resultado de las operaciones?** Mantiene un espejo determinista: aplica su orden anterior al precio nuevo usando las mismas reglas de la maestra. Esto presupone que no se pierdan precios y que cada orden llegue a tiempo. El protocolo no entrega una confirmación individual de ejecución; una comunicación defectuosa puede desincronizar ese espejo. Por eso se comprueban recepción, respuestas, plazos y equivalencia de decisiones.

**¿Cómo se cobra la comisión?** La caja inicial es 10.000, las acciones iniciales son cero y la comisión es 5 por operación efectivamente ejecutada. Una compra solicita `q`, pero se ejecuta como máximo la cantidad que permite pagar precio y comisión. Si no se compra ninguna acción, no se cobra. Una venta se limita al inventario y solo se ejecuta si caja más ingreso permiten cubrir la comisión. Tampoco se cobra una venta vacía o rechazada. No se permite caja negativa ni venta en corto.

**¿Cómo se codifica una orden?** Los bits 7:6 son la acción: `00` mantener, `01` comprar, `10` vender; `11` se interpreta como mantener. Los bits 5:0 son la cantidad, entre 0 y 63. `0x50` significa comprar 16 y `0x90` vender 16.

**¿Por qué esta estrategia puede perder?** Una desviación respecto de la media no garantiza una recuperación. Además, la compra tras un precio bajo se puede ejecutar al siguiente precio alto. La alternancia extrema de precios demuestra ese riesgo. El límite de 16 acciones limita unidades, pero no garantiza una pérdida máxima ni impide agotar casi toda la caja tras operaciones repetidas.

**¿Hay sobreajuste o información futura?** El algoritmo recibe únicamente precios presentes y pasados y las órdenes propias. No contiene la serie de práctica ni predicciones obtenidas de precios posteriores. Sin embargo, elegir parámetros después de explorar una serie sí puede producir sobreajuste: la serie completa había sido inspeccionada durante el desarrollo. La segunda mitad se usa como comprobación temporal adicional, no como prueba independiente sobre datos nunca vistos. No se puede prometer el resultado en las series de competencia.

## Assembly y memoria

**¿Qué impone RV32E?** Hay 16 registros de 32 bits, `x0` a `x15`; `x0` vale cero. El ensamblador rechaza registros fuera de ese conjunto. El firmware usa solo las instrucciones implementadas para su variante. No presupone multiplicación o división por hardware.

**¿Cómo se multiplica por 64 en la base?** Se duplica el valor seis veces mediante `ADD`. La variante `shift` sustituye esas seis instrucciones por `SLLI` de 6 posiciones. La ALU original tiene los desplazamientos deshabilitados: no se puede cargar ese firmware en la variante base y esperar que funcione igual.

**¿Cómo se calcula lo que alcanza a comprar sin DIV?** Se reserva la comisión y se resta el precio por cada acción que se puede comprar, hasta completar la cantidad solicitada o agotar el efectivo disponible. Las ventas acumulan el precio de cada acción y verifican la comisión antes de modificar definitivamente la cartera. Las solicitudes normales de esta estrategia no superan 16 unidades.

**¿Dónde caben programa y datos?** La RAM tiene 512 palabras de 32 bits: 2048 bytes. El runner exige que el código quede bajo `0x400`. Las variantes base y `shift` usan `0x400..0x4ff` para 64 precios almacenados como palabras. La variante `window` conserva la ventana dentro del periférico. No se debe confundir el tamaño del programa usado con toda la RAM física reservada.

| Registro | Uso estable al publicar una decisión |
|---|---|
| `x1` | Base de registros SPI |
| `x2`, `x3` | Caja y acciones del espejo contable |
| `x4` | Decisión que queda pendiente para la transacción siguiente |
| `x5`, `x6` | Puntero y suma en las variantes base y `shift` |
| `x7`, `x8` | Cantidad de precios de calentamiento y precio actual |
| `x13` | Decisión que se escribe en SPI |
| `x15` | Base MMIO del acelerador en la variante `window` |

## Las dos alternativas de hardware

**¿Qué hace `shift`?** Habilita el desplazamiento lógico a la izquierda en la ALU y usa `SLLI` para el escalado. Acelera una operación local. Hay que comprobar el coste del shifter en LUT y temporización; menos instrucciones no implica que un diseño quepa en la FPGA.

**¿Qué hace `window`?** Recibe un precio por MMIO, calcula `64p − S` con la suma anterior y actualiza la ventana. Espino consulta el estado, lee la diferencia y decide. El periférico no conoce caja, acciones, comisión, umbral de compra o venta ni formato de DECISION.

**¿Por qué el acelerador no reemplaza a Espino?** No genera órdenes de compra o venta. La contabilidad, los umbrales, la cantidad objetivo y la escritura de DECISION permanecen en assembly. El hardware acelera un kernel numérico reutilizable.

**¿Por qué hay que consultar BUSY?** El periférico tiene una actualización secuencial. El software espera que termine antes de consumir el resultado. El modelo ISA la representa atómicamente para verificar lógica; solo el RTL permite medir su latencia e interacción con el bus.

## Cómo defender las mediciones

| Evidencia | Qué demuestra | Qué no demuestra |
|---|---|---|
| Referencia Python | Reglas de estrategia y contabilidad causal | Ejecución de instrucciones ni temporización del SoC |
| Modelo ISA | Resultado del programa ensamblado, instrucciones y estados | Ciclos exactos, sincronizadores o funcionamiento eléctrico |
| Simulación RTL | Comportamiento del circuito simulado y ciclos a 25 MHz | Funcionamiento de los cables, USB y placa real |
| Síntesis y place-and-route | Recursos y temporización estimada para el dispositivo | Resultado físico medido ni comunicación con la maestra |
| Prueba física | Funcionamiento del montaje concreto documentado | Rendimiento en todas las series futuras |

**¿Qué se cuenta como instrucción?** Una instrucción retirada por el núcleo, no cada ciclo de espera ni cada palabra especulativa descartada por un salto. El intervalo activo del testbench incluye la ejecución completa de la carga de PRICE y termina al retirar la escritura de DECISION. El sondeo ocioso anterior se excluye.

**¿Latencia y CPI son lo mismo?** No. La latencia precio→decisión parte de la recepción del byte y puede incluir esperar al siguiente sondeo de STATUS. El CPI activo es ciclos activos divididos por instrucciones retiradas dentro del mismo intervalo. Se deben presentar media y peor caso y explicar las fronteras de medición.

**¿Por qué una mejora local de 6 veces no acelera todo 6 veces?** Solo se reemplazan seis ADD por un desplazamiento. La contabilidad, los saltos, las cargas, la actualización de estado y la publicación continúan. Amdahl pondera la fracción del tiempo original que pertenece al kernel. La predicción debe calcularse desde el programa base y el coste esperado del reemplazo, no reconstruirse usando el speedup final medido.

**¿Qué es una operación útil?** Un precio procesado hasta publicar su decisión. La capacidad de cómputo calculada sin espera no es el ritmo real de la competencia. Las rondas entregan precios cada 10 ms, 1 ms o 0,1 ms: como máximo 100, 1000 o 10.000 operaciones útiles por segundo. Al explicar roofline se debe declarar si el ancho de banda corresponde a SPI o a RAM y mantener consistentes las unidades.

**¿Cuál es la respuesta correcta si una variante no cabe o no cumple tiempo?** Presentar su resultado y limitación reales. Una alternativa descartada puede demostrar el intercambio entre coste y velocidad; no debe describirse como una solución programable validada.

## Ensayo de todo el equipo

Cada integrante debe poder, sin depender de otra persona:

- Recorrer a mano una compra, su ejecución un tick después, la comisión y una venta.
- Explicar el calentamiento y un caso exactamente en los umbrales de compra y venta.
- Seguir los registros del assembly y distinguir código, ventana y MMIO.
- Dibujar el recorrido PRICE → Espino → kernel opcional → Espino → DECISION.
- Reproducir una prueba, encontrar su log y distinguir datos medidos de estimados.
- Explicar una pérdida de la estrategia y una limitación de la evaluación.
- Identificar el bitstream usado en la prueba física por variante, commit y SHA-256.

Las respuestas que dependan de cifras finales deben actualizarse desde la evidencia, sin sustituir mediciones pendientes por valores de otra variante o del antiguo firmware mantener.

**¿Por qué sube el CPI y aun así baja el tiempo?** Window reduce el IC medio de 27,16 a 18,18. Los accesos a memoria tienen mayor peso relativo, por eso el CPI agregado sube de 2,257 a 2,386, pero IC×CPI baja de 61,32 a 43,36 ciclos por tick. La rapidez depende de ciclos y frecuencia, no del CPI aislado.
