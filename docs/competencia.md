# Preparación competitiva y elección de estrategia

## Decisión

Se mantiene **reversión, ventana 64, umbral 8, posición objetivo 16** como versión de competencia. El estudio amplió la comparación a 120 configuraciones y encontró candidatas que ganaban más en ciertos escenarios, pero la candidata seleccionada en desarrollo perdió la ventaja al cambiar las semillas y al evaluarse en práctica. La decisión conserva la implementación cuyos resultados completos de ISA, RTL y síntesis ya están registrados.

La elección está condicionada por los escenarios disponibles. El patrimonio en series ocultas y la posición frente a otros grupos siguen siendo desconocidos. El procedimiento queda cerrado y reproducible antes de la prueba física, con sus riesgos económicos documentados.

## Objetivo y protocolo

El enunciado considera patrimonio final frente a comprar y mantener y posición relativa entre grupos. Asigna 2 puntos al mejor desempeño, 0 al peor y reparte el resto linealmente. La fórmula que agrega las tres rondas no está especificada en el documento recibido.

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
