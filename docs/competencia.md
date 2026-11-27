# Preparación competitiva y elección de estrategia

## Decisión vigente · 26 de noviembre

El anuncio del profesor del 25 de noviembre precisa la clasificación: las tres series se juegan con el mismo programa, parten con 10.000 y cero acciones, se registra cada patrimonio y se suman los tres. Los 19 equipos reciben las mismas series; los turnos de conexión no son grupos de puntuación. El primer lugar obtiene 2 puntos y el último 0.

La conclusión de la comparación por sumas de tres rondas es mantener **Ancla SW1** como referencia. Siete familias congeladas no demostraron una mejora de magnitud suficiente en ambos paneles históricos. Se conserva el selector físico. El [análisis de G y H](../evidence/competition/torneo/README.md) documenta la distribución por empresa, el efecto de las comisiones, los saltos y el ensayo de reinicio de la cuenta local entre series.

## Versiones anteriores en placa

La Go Board tiene la estrategia de segunda compra (`scaled`). Cerró la primera práctica con 18.512 en RTL y pasó la prueba interna de 288 respuestas en placa. La revisión más reciente de las reglas de compra y venta se encuentra al final de este documento. Falta la prueba con la maestra física.

## Primera decisión de diseño

Se mantiene **reversión, ventana 64, umbral 8, posición objetivo 16** como versión de competencia. El estudio amplió la comparación a 120 configuraciones y encontró candidatas que ganaban más en ciertos escenarios, pero la candidata seleccionada en desarrollo perdió la ventaja al cambiar las semillas y al evaluarse en práctica. La decisión conserva la implementación cuyos resultados completos de ISA, RTL y síntesis ya están registrados.

La elección está condicionada por los escenarios disponibles. El patrimonio en series ocultas y la posición frente a otros grupos siguen siendo desconocidos. El procedimiento queda cerrado y reproducible antes de la prueba física, con sus riesgos económicos documentados.

## Objetivo y protocolo

El enunciado considera patrimonio final frente a comprar y mantener y posición relativa entre grupos. Asigna 2 puntos al mejor desempeño, 0 al peor y reparte el resto linealmente. El enunciado inicial no detallaba la agregación; el anuncio posterior confirma la suma de los tres patrimonios finales.

Se utiliza un ranking relativo de patrimonio por serie para comparar las estrategias locales. Para cada candidata se cuenta la fracción de las demás a las que supera y la mitad de las empatadas. El resultado va de 0 a 1. La media del ranking da igual peso a cada serie y a cada una de las seis familias sintéticas. Es un criterio de desarrollo elegido para este estudio. Los rivales simulados son nuestras propias configuraciones, y su ranking no representa un pronóstico del puntaje oficial.

Todas las simulaciones utilizan la referencia causal común. La orden calculada con un precio se ejecuta al precio siguiente, la comisión es 5 por orden ejecutada, la caja inicial es 10.000, las compras se recortan por caja y las ventas por inventario y capacidad de cubrir la comisión. La última orden emitida queda pendiente. El benchmark oficial conserva la compra al primer precio y también se evalúa una compra causal por SPI de 63 acciones.

## Comparación reproducible

Ejecutar desde la raíz:

```sh
python3 strategy/competition.py
```

En Windows se utiliza `py -3` en lugar de `python3`. El script usa exclusivamente la biblioteca estándar y `strategy/reference.py`. La evidencia está en `evidence/competition/`.

| Dimensión | Valores |
|---|---|
| Familia de estrategia | Reversión, momentum |
| Ventana | 16, 32, 64 |
| Umbral | 2, 4, 8, 12 |
| Posición objetivo | 8, 16, 32, 48, 63 |
| Configuraciones activas | 120 |
| Referencias adicionales | No operar, compra causal de 63 acciones |
| Desarrollo sintético | Semillas 100–105, seis familias, 36 series |
| Validación sintética | Semillas 900–905, seis familias, 36 series |
| Longitud por serie sintética | 2.048 precios |
| Práctica | Serie completa, mitades y cinco bloques cronológicos de 4.000 |

Las familias sintéticas son tendencia ascendente, descendente, reversión a un centro variable, caminata aleatoria, saltos y alternancia de tendencias. Los generadores usan innovaciones gaussianas reproducibles, redondeo a enteros y límites 1–255. Sus distribuciones y pesos son elecciones de modelado. El recorte en los límites puede generar comportamiento de reversión artificial. Se conservan hashes de cada serie y de las fuentes para detectar cambios.

La práctica ya había sido examinada, por lo que sus tramos sirven como comprobación adicional. Los conjuntos sintéticos usan semillas distintas bajo los mismos generadores. La validación comprueba sensibilidad al cambiar realizaciones, y no aporta información sobre la distribución de las series del profesor.

## Regla de selección fijada antes de ejecutar

Se propone exclusivamente la primera candidata del ranking medio de desarrollo. Los empates se resuelven por patrimonio medio y luego por identificador. Para reemplazar la estrategia implementada, esa candidata debe cumplir simultáneamente:

1. Superar su ranking medio en las semillas de validación.
2. Alcanzar al menos su patrimonio en la práctica completa.
3. Alcanzar al menos su patrimonio en la segunda mitad con la cartera reiniciada.

La regla exige mejora competitiva en validación y conserva el rendimiento conocido. No busca una segunda candidata en función de los resultados de validación. El criterio es una decisión conservadora de adopción, y no constituye una demostración de optimalidad para las series ocultas.

## Resultados

La ganadora de desarrollo fue **reversión, ventana 32, umbral 12, posición 48**, con ranking medio 0,6078. Los siguientes lugares incluyeron la misma ventana/umbral con posiciones 63 y 32. El tamaño de posición explica parte de las ganancias y también amplifica las pérdidas.

| Medida | Implementada 64/8/16 | Ganadora de desarrollo 32/12/48 |
|---|---:|---:|
| Ranking medio en validación | 0,5667 | 0,5297 |
| Patrimonio medio en validación | 9.890,58 | 9.901,89 |
| Patrimonio mediano en validación | 10.060 | 10.196 |
| Patrimonio mínimo en validación | 7.790 | 3.437 |
| Series de validación rentables | 20/36 | 20/36 |
| Series superando comprar/mantener oficial | 19/36 | 24/36 |
| Mayor caída observada en validación | 2.798 | 7.326 |
| Práctica completa | 11.003 | 9.485 |
| Primera mitad, reinicio | 11.822 | 12.562 |
| Segunda mitad, reinicio | 9.181 | 6.923 |

La propuesta falla los tres requisitos de reemplazo. Su patrimonio medio sintético es ligeramente superior, mientras su ranking relativo medio, su peor resultado y sus resultados de práctica son inferiores. La comparación muestra el conflicto entre exposición y dispersión de resultados.

Un bootstrap pareado de 10.000 remuestreos dentro de las seis familias da un intervalo percentil del 95% de aproximadamente **[-0,1202; 0,0528]** para la diferencia de ranking medio propuesta menos actual. Incluye ambos signos. Este cálculo describe incertidumbre dentro de los generadores elegidos y no estima la probabilidad de ganar la competencia.

La estrategia implementada obtiene una media sintética inferior a la caja inicial. Se conserva por la ausencia de una mejora transversal en la candidata seleccionada y por sus resultados de práctica y verificación. Su pérdida en la segunda mitad y en la alternancia extrema permanecen como riesgos. Añadir un filtro de régimen sin evidencia adicional introduciría otra regla heurística y otro proceso de selección, por lo que esta revisión termina con la candidata evaluada.

## Archivos de evidencia

- `all_results.csv` contiene las 9.760 combinaciones de serie y candidata, con patrimonio, órdenes, comisiones, caída, referencia y ranking.
- `development.csv` y `validation.csv` contienen agregados ordenados.
- `family_comparison.csv` permite comparar la candidata propuesta con la implementada por familia.
- `summary.json` registra la selección, los tres requisitos de adopción y los hashes.
- `uncertainty.json` registra el bootstrap reproducible.
- `run.log` conserva la salida de la ejecución.
- `checks.json` registra las verificaciones de determinismo, separación de semillas, límites de precios, empate exacto y ranking estricto con comisión.

El siguiente paso de ejecución del diseño es probar la variante window en la Go Board y con la maestra, conservando el mismo firmware entre rondas y verificando el reinicio del estado.

## Ensayo de entrada tras un repunte (17 de noviembre)

Se conservó el firmware de la placa y se probó en Python una entrada distinta. Cuando el precio cae al menos 8 unidades bajo la media de los 64 precios anteriores, la estrategia espera el primer aumento de precio mientras siga bajo esa media. Compra en el tick siguiente. La variante seleccionada apunta a 63 acciones y ordena la venta al recuperar la media. La caja, la ejecución diferida y las comisiones siguen las mismas reglas del curso.

`python3 strategy/rebound.py` compara 12 combinaciones de cantidad y umbral de venta en 72 series sintéticas de desarrollo. La selección prioriza victorias frente a comprar y mantener, luego frente a la estrategia instalada y luego la mediana de la diferencia con esta última. Los empates por serie valen media victoria. Se evalúa únicamente la ganadora en 120 series con semillas distintas, veinte por cada una de las seis familias. La práctica ya se conocía al diseñar este ensayo.

| Medida de simulación | Estrategia instalada | Entrada tras un repunte |
|---|---:|---:|
| Patrimonio en los 20.000 precios de práctica | 11.003 | 13.958 |
| Caída máxima en la práctica | 1.744 | 1.585 |
| Patrimonio en la segunda mitad reiniciada | 9.181 | 10.799 |
| Patrimonio medio en 120 series sintéticas de validación | 9.760,83 | 9.684,70 |

La alternativa ganó a la estrategia instalada en 60 de 120 series y a comprar y mantener en 57. La mediana de su diferencia de patrimonio respecto a la instalada fue −54. La mejora en práctica merece seguimiento, pero la validación aporta evidencia insuficiente para cambiar el firmware de la prueba con la maestra.

## Estrategia de actividad (candidata experimental)

El ensayo de repunte anterior ganó a la versión grabada en 19 de 20 series alcistas y 20 de 20 con reversión, pero solo en 2 de 20 con tendencias alternantes. En desarrollo se exploraron una salida por margen mínimo, seguimiento de extremos y una combinación de seguimiento y repunte. Se eligieron los parámetros usando 72 series sintéticas y la práctica conocida, incluida la segunda mitad. Las semillas de validación que se indican a continuación se reservaron para la candidata elegida.

El programa suma los cambios absolutos de precio en bloques sucesivos de 256 ticks, con cambio inicial cero. Si el total alcanza 320, entra en modo de alta actividad. Sin acciones, compra tras una subida de 24 desde el mínimo observado o al llegar a un precio de 16 o menos. Con acciones, vende tras una caída de 24 desde el máximo mientras el precio sea superior a 16. En el otro modo aplica el rebote bajo la media de 64 y vende al recuperarla. Al cambiar de posición, el extremo se reinicia al precio de ejecución. La orden de compra solicita 63 acciones y la cartera limita la ejecución según la caja. Espino conserva la decisión, la contabilidad y el seguimiento del modo. El periférico calcula la desviación respecto a la ventana.

| Serie | Cantidad | Patrimonio medio de actividad | Versión grabada | Repunte | Comprar y mantener | Victorias frente a la grabada |
|---|---:|---:|---:|---:|---:|---:|
| Práctica, 20.000 ticks | 1 | 13.978 | 11.003 | 13.958 | 6.497 | 1 |
| Seis familias conocidas, semillas nuevas, 2.048 ticks | 180 | 10.607 | 9.798 | 9.827 | 9.967 | 110 |
| Seis familias conocidas, otras semillas, 20.000 ticks | 60 | 17.862 | 9.379 | 15.055 | 9.437 | 38 |
| Generador adicional con volatilidad y tendencia variables, 20.000 ticks | 30 | 5.779 | 4.490 | 1.713 | 12.428 | 14 |

En las series largas de seis familias la candidata superó a comprar y mantener en 44 de 60 y al repunte en 27 de 60. Al variar la volatilidad dentro de la ronda solo superó a comprar y mantener en 5 de 30. El peor patrimonio de ese grupo fue 163. Estos resultados describen distribuciones simuladas. La estrategia sigue expuesta a pérdidas grandes y su posición en las rondas del profesor está abierta.

Para reproducir los resultados desde la raíz, ejecutar:

```sh
python3 strategy/validate_activity.py
python3 tools/emulate.py --variant activity --stress --output build/isa_activity.json
python3 tools/project.py sim --variant activity --tag comprobacion
python3 tools/project.py build --variant activity --tag comprobacion
```

Las cifras por serie, semillas y hashes están en `evidence/competition/activity/series.csv`. En práctica, el intérprete y el RTL concuerdan con las decisiones y las carteras en los 20.000 ticks. El RTL completo se midió con Verilator en modo temporizado. La prueba adicional con Icarus compara los pines de la red extraída del bitstream, incluidos valores desconocidos. Se midieron 36 operaciones, 180 en comisiones, caída máxima de 1.910 y hasta 1.061 ciclos de respuesta de los 2.262 disponibles. La síntesis ocupa 1.252/1.280 celdas y 13/16 BRAM y alcanza 45,23 MHz estimados para el reloj de 25 MHz. La comparación de Amdahl y las tres variantes anteriores corresponden al algoritmo de reversión original.

La candidata SPI externa está en `evidence/synthesis/activity/candidata/` y pasó las 288 respuestas del vector por los pines simulados. La prueba interna utiliza otra imagen, con el mismo HEX de Espino y una maestra interna de diagnóstico. Los precios de esa prueba están únicamente en la maestra de diagnóstico. El procedimiento físico y los archivos están en `evidence/selftest/activity/`. Se conserva la imagen window de 63 ciclos para la comparación y la recuperación.

## Estimación de ganancia por ronda para la versión cargada

El 17 de noviembre se simuló la referencia de `activity` con parámetros fijos en 270 series nuevas de 20.000 precios. Cada ronda comenzó con 10.000 y cero acciones e incluyó el retraso de un tick y la comisión de 5 por operación ejecutada. Se eligieron 30 semillas por cada una de las seis familias y 90 para el generador de volatilidad variable. El peso de dos tercios y un tercio permite reproducir esta estimación. La composición de las rondas del profesor es desconocida.

| Series | Rondas | Patrimonio mediano | Patrimonio medio | Termina sobre 10.000 | Supera comprar y mantener |
|---|---:|---:|---:|---:|---:|
| Seis familias anteriores con semillas nuevas | 180 | 16.390,5 | 19.008,3 | 126/180 | 127/180 |
| Volatilidad variable dentro de cada ronda | 90 | 2.705 | 4.777,4 | 13/90 | 13/90 |
| Muestra completa | 270 | 10.627,5 | 14.264,6 | 139/270 | 140/270 |

La mediana combinada equivale a una ganancia de 627,5 por ronda. En el 50 % central de las simulaciones el patrimonio quedó entre 3.592,5 y 23.306. El resultado de práctica de 13.978 se obtuvo en una serie conocida durante el desarrollo. La ronda diagnóstica de 288 precios comprueba la corrección de las respuestas del hardware.

`evidence/competition/activity/estimacion_rondas.csv` contiene familias, semillas y resultados. Para reproducir una fila, generar los precios con `synthetic(familia, semilla, ticks)` de `strategy/competition.py` o con `changing_volatility(semilla, ticks)` de `strategy/validate_activity.py` para la familia `variable_volatility`. Evaluar con `simulate_trader(precios, ActivityTrader())` y `course_benchmark(precios)`.

### Referencia del curso y sensibilidad al precio

La sección 2.5 del enunciado especifica tres rondas con series distintas y ocultas. El material público incluye un testbench que emula la maestra y una serie de práctica. El original `tb/original/tb_proyecto_4.sv` lee por defecto los primeros 2.000 de los 20.000 precios de `tb/practica.csv` a intervalos de 100 µs.

Se ejecutó ese banco sin modificaciones con el HEX de la candidata `activity` y el periférico `P4_WINDOW`. Pasaron sus cuatro verificaciones y las 2.000 filas de decisiones y cartera coincidieron con el comienzo de la simulación RTL completa. El registro está en `evidence/rtl/activity/practica/testbench_original_2000.log`.

| Simulación con 10.000 iniciales | Patrimonio final | Comprar y mantener | Órdenes ejecutadas |
|---|---:|---:|---:|
| Banco original, primeros 2.000 precios | 9.340 | 6.695 | 6 |
| RTL, práctica completa | 13.978 | 6.497 | 36 |
| Referencia Python, práctica completa con precios al 95 % | 13.789 | 6.545 | 36 |
| Referencia Python, práctica completa con precios al 105 % | 11.843 | 6.523 | 32 |

Las dos últimas filas mantienen el orden temporal del CSV y redondean cada precio con división entera `(p * porcentaje + 50) // 100`. Miden la sensibilidad de las decisiones a la escala. Al recorrer por separado las dos mitades originales, reiniciando cartera y estrategia en cada una, los patrimonios del modelo fueron 13.156 y 10.799. Todos estos ensayos derivan de una sola trayectoria conocida durante el desarrollo.

## Rebote filtrado

La variante `filtered` conserva el acelerador y la clasificación de actividad de `activity`. En el mercado tranquilo, una caída de 4 unidades bajo la media de 64 arma la entrada. El programa sigue el mínimo y solicita compra tras un repunte de al menos 2, con precio mayor que el tick anterior y aún bajo la media. Descarta esa entrada si el precio ha bajado 12 unidades o más respecto de la apertura del bloque anterior de 256 ticks. El primer bloque usa la primera cotización como apertura. En el modo activo, vende también cuando el precio llega a 240 y evita abrir posición a ese nivel. En ambos modos, pide vender si el precio observado cae al menos 16 respecto del precio de compra ejecutado. La venta se ejecuta al tick siguiente, por lo que una caída brusca puede superar esas 16 unidades. El máximo por orden sigue siendo 63 acciones.

La elección utilizó la práctica pública y 54 trayectorias sintéticas de desarrollo de 8.000 ticks. Se probaron el tamaño de la orden, el descuento respecto de la media, la confirmación del rebote, la salida por pérdida y el filtro de tendencia. Para la selección final se exigió al menos 10.000 en el primer tramo de 2.000, 15.000 en práctica completa y conservar los resultados de referencia en la mitad final reiniciada y la práctica reescalada. Entre las configuraciones que pasaron, se priorizaron las victorias frente a comprar y mantener y luego frente a `activity`. Los resultados públicos incluyen el efecto de esta selección.

Se fijó la configuración antes de generar 270 series reservadas de 20.000 precios, con la misma mezcla de seis familias y volatilidad variable utilizada en el análisis anterior. Ambas estrategias recibieron los mismos precios en cada comparación. La candidata ganó a `activity` en 216 de las 270 series. En el grupo de 90 series de volatilidad variable obtuvo ganancia en 55, frente a 16 con `activity`. En el conjunto total perdió capital en 49 series y el menor patrimonio fue 434.

| Comprobación | Rebote filtrado | Actividad |
|---|---:|---:|
| Banco original del curso, 2.000 ticks | 10.089 | 9.340 |
| Práctica completa en RTL, 20.000 ticks | 15.471 | 13.978 |
| Segunda mitad con cartera reiniciada, modelo Python | 11.773 | 10.799 |
| Mediana en las 270 series reservadas | 20.499,5 | 10.728 |
| Rondas con resultado superior a comprar y mantener | 214/270 | 145/270 |

La simulación del núcleo con `filtered` coincide con la referencia en decisiones y cartera en los 20.000 ticks, con 128 órdenes, 640 en comisiones y latencia máxima de 1.077 ciclos de los 2.262 disponibles. Se comprobó el assembly con el intérprete en práctica y 14 series de estrés. La imagen externa ocupa 1.252 de 1.280 celdas y 13 de 16 BRAM. Tanto sus 288 respuestas por los pines simulados como el indicador D2 de la imagen de prueba pasaron la simulación del bitstream. La validación física externa depende de la maestra del curso.

Desde la raíz del proyecto, `python3 strategy/validate_filtered.py` reproduce la comparación y el vector diagnóstico. `python3 tools/project.py sim --variant filtered --tag practica` y `python3 tools/project.py build --variant filtered --tag candidata` reproducen el RTL y la síntesis. Las series y los registros están en `evidence/competition/filtered/`, `evidence/rtl/filtered/practica/` y `evidence/synthesis/filtered/candidata/`. Para una captura de la maestra usar `python3 tools/verificar_ronda.py captura.csv --ticks 20000 --variante filtered`, ajustando la cantidad de ticks a la ronda.

## Segunda compra para competencia (candidata para implementar)

La imagen en la Go Board sigue siendo `filtered`. El nuevo modelo `ScaledTrader` se encuentra en `strategy/scaled.py`. Sobre los 20.000 precios públicos terminó con 18.512 en efectivo y cero acciones, partiendo de 10.000. Generó 240 operaciones y pagó 1.200 de comisión. La tarea `ejecutar` del testbench original procesó las decisiones del modelo en Icarus y coincidió en caja, acciones y patrimonio después de cada uno de los 20.000 precios. Esta comprobación cubre la contabilidad del modelo. La generación de esas decisiones por el procesador Espino queda para la implementación.

### Regla para el port a Espino

- La primera compra sigue la señal de rebote filtrado. Un salto absoluto de 32 o más bloquea las compras en ese tick y los cuatro siguientes. Otro salto reinicia el plazo. El contador empieza a operar tras el calentamiento de 64 precios. Las señales de entrada de la estrategia base se consumen también mientras dure el bloqueo.
- Con exactamente 63 acciones y sin señal de salida, pedir hasta otras 63 si el precio está entre el de la primera compra ejecutada y ese precio más 4, ambos inclusive. La caja debe cubrir 16 acciones al precio observado más 5 de comisión. La orden se ejecuta al siguiente precio y la maestra recorta la cantidad a lo que alcance. El precio de entrada para el stop sigue siendo el de la primera compra.
- Al activarse una venta, mantener la instrucción de liquidar hasta quedar sin acciones. Cada orden indica el mínimo entre la posición restante y 63. La venta tiene prioridad sobre el refuerzo. La posición máxima es 126.

### Selección y resultados

Se exploraron 111 configuraciones en la práctica conocida y 48 trayectorias de desarrollo de 12.000 precios. En `evidence/competition/scaled/desarrollo.csv`, los parámetros de cada familia de ensayos son, en orden, margen de venta, piso de conservación y techo de entrada (señal), reserva de caja, tamaño adicional y margen de venta (segundo lote), tamaño adicional, retroceso y margen de activación (salida tras retroceso), o confirmación, cantidad mínima asequible y cantidad solicitada (compra parcial). Las tres últimas columnas muestran la mediana de las diferencias respecto de `filtered` en cada grupo. En el CSV de desarrollo las medianas se truncaron a entero. La selección favoreció aumentar la práctica completa conservando el capital inicial en los primeros 2.000 precios y el resultado anterior en la segunda mitad reiniciada. La candidata de compra parcial usó los valores 0, 16 y 63. Para validarla se unificó la pausa después de un salto para ambas compras.

Con la candidata fijada se generaron 300 rondas de 20.000 ticks. Al observar pérdidas extremas se propuso una sola alternativa con protección y se compararon las tres variantes en otras 300 rondas. Cada tanda tiene 30 semillas por cada una de las seis familias previas, 90 de volatilidad variable y 30 de reversión a centros interiores que cambian por bloques. Son escenarios sintéticos con pesos elegidos para este ensayo. Separadamente se evaluaron 30 remuestreos por tanda, concatenando bloques de 128 cambios de la práctica pública.

| Medida | Filtrada en placa | Segunda compra en modelo |
|---|---:|---:|
| Práctica pública completa | 15.471 | 18.512 |
| Primeros 2.000 precios públicos | 10.089 | 10.044 |
| Segunda mitad pública desde reinicio | 11.773 | 11.857 |
| Mediana del patrimonio, 600 rondas sintéticas | 19.167 | 25.288 |
| Supera comprar y mantener | 441/600 | 459/600 |
| Termina bajo 10.000 | 149/600 | 145/600 |
| Mediana de la caída máxima desde un pico | 6.773 | 10.619,5 |
| Peor patrimonio final | 162 | 9 |

La segunda compra ganó 236 comparaciones en cada tanda, con 7 empates en total y 121 derrotas. Llevar más acciones amplifica las caídas. En la primera tanda, con volatilidad variable, la peor ronda terminó con 9. En la segunda tanda, en la familia de centros interiores, el patrimonio mediano fue 6.607 con dos compras y 7.406 con la versión en placa. En los remuestreos de la práctica, la mediana subió de 12.480 a 12.932,5 en la primera tanda y de 12.666,5 a 13.697 en la segunda. Ninguna de estas trayectorias corresponde a la competencia oficial.

La alternativa `GuardedTrader` reducía la cantidad de entrada tras pérdidas realizadas. En la segunda tanda mejoró el peor saldo de 326 a 3.782 frente a la segunda compra, pero redujo el saldo mediano de 25.288 a 13.863,5 y elevó las rondas con pérdida de 77 a 116. Para la etapa de assembly se eligió `ScaledTrader`.

### Comprobación por Terra

Desde la raíz ejecutar `python3 -m unittest discover -s strategy -p 'test_*.py'`, `python3 strategy/validate_scaled.py` y `python3 strategy/validate_scaled.py --guard`. Las rondas con semillas y hashes, los resultados y la comprobación contable están en `evidence/competition/scaled/`. Los casos de dos lotes completos y de compra parcial en `strategy/test_scaled.py` fijan los bytes y saldos que debe emitir la implementación.

Implementar la candidata como variante independiente de assembly. Contrastar sus decisiones por tick con este modelo en el intérprete y en RTL, incluida la liquidación de 106 acciones en dos órdenes de 63 y 43. Comprobar en el testbench del curso pérdidas de precios, tiempos de respuesta, y después área y frecuencia en síntesis y ruteo. La carga física corresponde a la etapa posterior a esas comprobaciones.


### Implementación en Espino

Se añadió `sw/trade_scaled.s` y se integró la variante `scaled` a los flujos de ensamblado, simulación, síntesis y verificación de rondas. El intérprete comparó la práctica de 20.000 precios y 14 series de estrés, junto a casos adicionales de 126 y 106 acciones y series aleatorias. Cada tick coincidió en orden y contabilidad con `ScaledTrader`.

El testbench RTL procesó 288 precios con dos compras y dos ventas completas. Comparó cada decisión y el estado de la cartera con el modelo y aprobó los cinco controles. La latencia máxima fue 1.152 de 2.262 ciclos disponibles para el intervalo de 100 µs. La síntesis de competencia usa 1.252 de 1.280 celdas lógicas, 13 de 16 BRAM y alcanzó 45,23 MHz estimados para un objetivo de 25 MHz.

La imagen de autoprueba `evidence/selftest/scaled/test.bin` usa 1.273 celdas y alcanzó 45,85 MHz. La simulación de la red ruteada terminó con D2 y sin D1. Su procedimiento de carga y las limitaciones de esa señal se describen en `evidence/selftest/scaled/README.md`. El usuario observó D2 durante la prueba en la Go Board. Sigue pendiente la conexión con la maestra externa.

En RTL, el caso de compra parcial y venta de 106 acciones pasó los 72 ticks y los cinco controles. Se observó una latencia máxima de 1.138 ciclos. La evidencia está en evidence/rtl/scaled/parcial/.

La simulación RTL completa de 20.000 precios produjo 18.512 y pasó los cinco controles, con latencia máxima de 1.140 ciclos. El flujo detectó que tools/project.py cambió durante la simulación, por una adición al manifiesto de la nueva estrategia, y detuvo el archivado automático. Se verificó que el HEX ejecutado coincide con el HEX sintetizado y se ejecutó por separado el verificador de equivalencia de las 20.000 decisiones y carteras antes de archivar. El registro y los resultados están en evidence/rtl/scaled/practica/.

## Revisión de las entradas y salidas de la versión escalada

Se conserva `scaled` para la prueba con la maestra. En macOS se evaluaron dos hipótesis en el modelo Python. Todas las estrategias empezaron con 10.000, recibieron los mismos precios de cada ronda y ejecutaron cada orden al precio siguiente con la comisión del curso.

**Precio de recuperación.** En mercado tranquilo se probó demorar la venta hasta recuperar el precio de la primera compra más un margen. También se probaron un límite al descuento admitido en una primera compra y un filtro de tendencia para el mercado activo. Se compararon 23 alternativas con la escalada en 48 series de desarrollo de 12.000 precios. Para pasar se exigió conservar el resultado público completo, al menos 10.000 en los primeros 2.000 precios, mejora mediana pareada positiva, décimo percentil igual o superior y como máximo tantas rondas con pérdida como la escalada. Entre las elegibles se priorizaron las victorias, con medio punto por empate, luego la mediana pareada y el décimo percentil. Se congeló una candidata con margen 4, descuento máximo 8 unidades respecto de la media de 64 y sin filtro adicional de tendencia. Conserva la salida por pérdida de 16 unidades.

| Comprobación | Escalada | Candidata con margen 4 |
|---|---:|---:|
| Patrimonio en los 20.000 precios públicos | 18.512 | 19.705 |
| Caída máxima desde un pico en la práctica | 2.705 | 5.638 |
| Patrimonio en la segunda mitad pública con reinicio | 11.857 | 9.945 |
| Patrimonio mediano en 240 rondas sintéticas reservadas | 32.351 | 32.875,5 |
| Rondas sintéticas que terminaron bajo 10.000 | 29/240 | 27/240 |
| Peor saldo en la reserva sintética | 588 | 508 |
| Patrimonio mediano en 30 remuestreos de la práctica | 14.538 | 12.766,5 |
| Remuestreos que terminaron bajo 10.000 | 0/30 | 11/30 |

La reserva asignó 30 semillas nuevas a cada una de ocho familias, con 20.000 precios por ronda. La candidata obtuvo 136 victorias, 30 empates y 74 derrotas, con una diferencia pareada mediana de +223,5. Los remuestreos concatenaron bloques de 128 variaciones de la práctica. En ellos la candidata ganó 8 de 30 comparaciones y la diferencia pareada mediana fue −3.103. Los remuestreos comparten datos de origen con la práctica. Junto con la caída observada en la segunda mitad, justifican mantener la versión instalada. Se comprobó en Icarus que la tarea `ejecutar` del testbench del curso reprodujo caja, acciones y patrimonio en los 20.000 ticks de órdenes generadas por el modelo de la candidata. Este control cubre la contabilidad.

**Refuerzo y momento de venta.** Un segundo experimento evaluó 27 alternativas que aplazan la venta mientras el precio siga subiendo o reducen el segundo lote si el precio ha caído desde la apertura del bloque anterior. Usó otras 48 trayectorias de desarrollo y diez remuestreos. Se añadió el requisito de conservar la segunda mitad pública y de mantener una diferencia mediana no negativa en los remuestreos. Ninguna alternativa pasó la selección. El mejor patrimonio público de esta familia igualó los 18.512 de la versión instalada.

Desde la raíz del proyecto se reproducen ambas comparaciones con los siguientes comandos. En Windows se sustituye `python3` por `py -3`. La ejecución de esta revisión se realizó en macOS.

```sh
python3 strategy/validate_recovery.py --study recovery
python3 strategy/validate_recovery.py --study rebote
```

Los CSV conservan las semillas, los hashes de los precios y los resultados por estrategia. [Primera comparación](../evidence/competition/recovery/) · [Segunda comparación](../evidence/competition/rebote/)

## Práctica META del 17 de noviembre

La práctica activa es `tb/practica.csv`, copia de `practica_meta.csv` con 20.000 precios. La primera práctica se puede recuperar desde `34b2885:tb/practica.csv`. Los resultados históricos anteriores a este apartado corresponden a esa primera serie. Los hashes y la comparación de las reglas ya fijadas figuran en [comparacion.csv](../evidence/competition/practica_meta/comparacion.csv).

La imagen `scaled` alcanzó 8.714 en META frente a 9.695 de comprar y mantener desde 10.000 iniciales. Verilator ejecutó el testbench del proyecto a 25 MHz con transacciones cada 100 µs y el mismo HEX que se usó para sintetizar la imagen instalada. Las 20.000 órdenes y carteras coincidieron con el modelo y los cinco controles pasaron. La latencia máxima fue de 1.140 ciclos de los 2.262 disponibles. [Registro RTL](../evidence/rtl/scaled/practica_meta/simulation.log)

Con parámetros fijados antes de recibir META, las dos candidatas de margen 4 del ensayo de 20.000 de patrimonio terminaron en 11.354. En la primera práctica habían logrado 20.511 y 20.755. En META ambas ejecutaron 102 órdenes y pagaron 510 de comisión. Para la variante con descuento máximo de 16 se comprobó en Icarus la cartera de cada tick usando la tarea de contabilidad del testbench del curso sobre las órdenes emitidas por Python. Su ejecución física sigue pendiente. [Comprobación de cartera](../evidence/competition/practica_meta/cartera_margen4_desc16.log)
