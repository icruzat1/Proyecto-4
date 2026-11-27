# Objetivo de 18.000 por ronda

Ensayo de software del 18 de noviembre de 2026. Se parte de 10.000 y se exige que una misma configuración termine con 18.000 o más en cada ventana de los cuatro activos. Se eligió por peor patrimonio en desarrollo. Los desempates usan número de éxitos y mediana. No se seleccionó una estrategia distinta por activo.

## Resultados

En las doce rondas de ajuste, el mejor mínimo entre 2.608 configuraciones fue 10.493. La configuración que más rondas alcanzó llegó a cuatro de doce. El ganador por mínimo fue un conjunto de árboles con horizonte de 32 ticks, exposición base del 35 %, confirmación de entrada de 1,5 unidades de precio y al menos 32 ticks entre cambios de estado. Su mínimo de confirmación fue 9.469. Como alternativa exploratoria, combinar las señales de árboles y Swing30 superó 18.000 en dos de cuatro rondas de confirmación en la escala central y en ambas prácticas originales, utilizadas en el ajuste.

| Mercado | Ancla | Swing30 | Ganador por mínimo | Mixta | Voto adaptativo | Franjas horarias |
|---|---:|---:|---:|---:|---:|---:|
| Apple | 10.310 | 10.653 | 10.295 | 10.480 | 11.739 | 11.705 |
| AMD | 13.951 | 27.600 | 12.444 | 18.652 | 4.650 | 6.894 |
| Meta | 10.871 | 9.791 | 9.469 | 9.216 | 9.498 | 9.525 |
| Netflix | 12.416 | 16.859 | 12.478 | 18.897 | 15.562 | 11.612 |

Cada valor corresponde a un intervalo de 52 sesiones por activo, en la conversión central de banda 25 %. Los distintos intervalos, las escalas de sensibilidad y las rondas de desarrollo están en los CSV. Las cuatro sesiones de inicio de confirmación fueron 23 de agosto de 2016 para Apple, Meta y Netflix, y 10 de julio de 2026 para AMD. El cierre fue el 3 de noviembre de 2016 o el 22 de septiembre de 2026, respectivamente.

## Método y límites

1. Se entrenaron predictores de variación a 4, 32 y 256 ticks en AMZN, GOOGL, MSFT, NVDA y TSLA. Las etiquetas empiezan en el tick posterior a la decisión. La entrada es causal y usa únicamente precios previos y actuales y un contador.
2. Se ajustaron umbrales y reglas en diez ventanas históricas ya conocidas y las dos prácticas oficiales, con doce observaciones por configuración. Se evaluaron 1.204 configuraciones de pivotes de reentrada, árboles, señales mixtas y exposición derivada de Swing30. Además, se ensayaron 432 configuraciones que votan entre 39 carteras virtuales después de comisiones, y 972 de franjas horarias que aprenden de bloques completados durante la ronda.
3. Cada búsqueda fijó sus parámetros según el mínimo en desarrollo antes de aplicar sus finalistas a los cuatro intervalos de confirmación. Las fechas de ajuste y confirmación son disjuntas dentro de cada mercado en este ensayo. Hay coincidencias de calendario entre distintos activos y con análisis anteriores del proyecto. La búsqueda por franjas y el voto fueron etapas exploratorias posteriores. Estas cuatro rondas constituyen una comparación local, con una sola observación central por mercado.
4. Se emplearon precios entre 1 y 255 y las reglas del curso para patrimonio, comisiones y límite de acciones por orden. Las señales se verificaron al truncar la trayectoria y se reprodujeron las decisiones con la clase Account independiente. Las bandas de sensibilidad utilizan la fórmula documentada en mediana25_historica. La maestra no ha confirmado esa conversión.
5. En las prácticas oficiales cambiaron de precio el 44,02 % y el 39,45 % de los ticks consecutivos. La mediana en las diez ventanas históricas de ajuste fue 17,78 %. Ese contraste muestra una diferencia medible entre muestras y afecta el coste relativo de entrar y salir. No identifica por sí solo la fórmula de la maestra.
6. Se incluyeron controles de precio constante y ascenso gradual de 100 a 150. En precio constante, la mejor cuenta posible conserva 10.000. Cada orden ejecutada resta 5. En el ascenso monótono, incluso quien invierte todo desde el inicio sin comisiones y acepta acciones fraccionarias llega como máximo a 15.000. Estas series prueban el límite de una garantía universal, sin atribuirlas a una ronda oficial.

## Reproducción

Desde proyecto-4 en macOS con Python, NumPy, Numba, scikit-learn y threadpoolctl, ejecutar:

```sh
python3 strategy/piso_18k.py
python3 strategy/piso_18k_adaptativo.py
python3 strategy/piso_18k_franjas.py
python3 tools/verificar_ronda.py evidence/rtl/swing30/anterior/decisiones.csv --ticks 20000 --variante swing30
python3 tools/verificar_ronda.py evidence/rtl/swing30/meta/decisiones.csv --ticks 20000 --variante swing30
```

El verificador recuperó 31.739 y 32.968 sobre las trazas RTL archivadas, con 20.000 respuestas coincidentes en cada práctica. Esas prácticas se conocían durante el desarrollo de Swing30. Los resultados físicos con otros mercados requieren la ronda correspondiente.
