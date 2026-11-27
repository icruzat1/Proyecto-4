# Ensayo P32 · reglas fijadas antes de ejecutar la comparación

Tres operaciones simultáneas sobre cada nuevo precio: la dirección neta del último
bloque cerrado de 32, su rango máximo-mínimo y el giro desde los extremos recientes.
Se exige un rango de 8 puntos y un cambio neto de al menos la mitad del rango para
declarar un bloque alcista o bajista. La primera clasificación se usa en el precio 33.
Los giros exigen 3 puntos desde el extremo del bloque anterior o de la parte ya
recibida del actual, más un movimiento del tick presente en el sentido del giro.
Todas las constantes son enteras. No hay aprendizaje durante la prueba, precio futuro,
empresa, índice de la práctica ni datos cargados en firmware.

* Complemento: permitir todas las ventas; vetar una compra propuesta por la estrategia
  base si el bloque fue bajista y aún no hay rebote en ese tick. La siguiente decisión
  se toma sobre la misma cartera que ve la maestra. Aplicar exactamente el mismo
  criterio a Ancla y a Swing v2, v2.1, v3 y v3.1, incluidos sus refuerzos.
* Independiente (Giro32): comprar como máximo un lote de 63 cuando el bloque bajista
  muestra rebote; vender cuando un bloque alcista muestra retroceso, o si el precio
  cae 16 puntos desde la ejecución de la compra. Sin refuerzos. Un único decisor por
  tick. No hay un conjunto de cinco carteras ni voto retrospectivo.
* Referencias: las cinco versiones sin tocar, no operar y comprar/mantener según el
  banco. Capital 10.000, comisión 5 por ejecución, siguiente precio, una orden de
  hasta 63 por tick. El benchmark del banco compra virtualmente en el precio inicial.
* Muestras: práctica oficial de 20.000, segunda mitad reiniciada, panel de 60 y
  réplica de 26 períodos de los históricos ya usados por el proyecto (no datos
  inéditos). Mismo período y transformación para cada comparación. Los dos grupos
  históricos se informan por separado; no usar el fichero de práctica META.
* Criterio para considerar un complemento de competencia: más victorias que derrotas
  contra su propia base **y** diferencia mediana pareada positiva en ambos paneles,
  sin aumento del número de rondas bajo 10.000 en ninguno. Para Giro32, comparar
  además con Ancla, comprar/mantener y no operar. Medir meta 23.000, caídas, órdenes
  y comisiones. No ajustar las constantes tras ver los resultados de estas pruebas.
* Diagnóstico, separado de decisiones: observar una sola vez por bloque (offset 16)
  si el precio 32 ticks después sube, empata o baja. Los intervalos de resultado no
  se superponen dentro de una serie. Las fechas de distintos activos pueden coincidir.
* FPGA: verificar bits de señal frente al modelo y evaluar si caben con Espino a
  25 MHz. Medir el SoC completo si se informa área o latencia de una estrategia.
  Estas pruebas no programan la placa ni equivalen a un ensayo con la maestra.

## Condición de Ignacio: un punto al azar y 52 sesiones

Ampliación fijada antes de mirar resultados en el sorteo: 40 entradas en cuatro
empresas distintas del panel previo (AMZN, MSFT, NVDA y PYPL), seis por empresa
en 2022-23 y cuatro por empresa en 2024-25. Un inicio se elige uniformemente entre
los minutos admisibles restantes, sin que se solapen sesiones del mismo activo.
Son 20.000 minutos observados, en orden, que tocan exactamente 52 sesiones.
Se reinician cartera, órdenes, contadores, medias y extremos con cada entrada.
Se informa la distribución de aperturas y las rondas que tocan el tope de 8 bits.
La práctica original no permite 20.000 ticks adicionales desde su interior; no
se rellena ni se une el fin con el principio. Los 60/26 conocidos son secundarios.

Sorteo PCG64 con semilla 520032 más el índice de activo y etapa (ver sortear.py).
La escala principal compara cada cotización con el primer precio observado 20
sesiones antes del inicio sorteado. Mantiene ese divisor fijo y el trader solo
ve el byte actual. Se repite la misma ronda cambiando únicamente el divisor al
primer precio de la ronda (apertura 128), como sensibilidad, no como 40 rondas más.
Se aplican también los criterios de victorias, mediana pareada y pérdidas a los
dos subconjuntos nuevos, A y B. El grado de saturación puede cambiar las conclusiones.

Independiente adicional, Brújula, fijada antes de ejecutar los 40 sorteos:
en cada cierre de 32 ticks compara con 2, 8 y 32 bloques atrás (64, 256 y
1.024 ticks). Umbral = máximo de 3 y la mitad entera del rango del bloque actual.
Dos horizontes en alza permiten abrir un lote de hasta 63; dos en baja cierran
el lote; otras combinaciones mantienen. Sin refuerzos. No opera antes de disponer
de los tres horizontes; su primer cierre elegible es el tick 1.056 (contando desde 1).
Contrasta seguir una tendencia con intentar capturar giros. Se diseñó después de
la exploración de P32 en la práctica y los archivos históricos del proyecto.

## Lectura adicional: 52 días calendario

El informe vigente del proyecto distinguió 52 días calendario de 52 fechas de
sesión con datos. Se añade una segunda lectura del horizonte sin alterar ninguna
regla, activo, fecha inicial, precio recibido o parámetro. Se corta en el minuto
anterior a la fecha inicial más 52 días civiles a la misma hora de Nueva York
(si la bolsa está cerrada, se valora al último precio disponible). Se verifican
los 20.000 precios del tramo largo con la huella del parquet y se recorta la serie.
No se exige ni se supone que los días calendario contengan 20.000 minutos.
Este control usa los mismos inicios, no 40 fechas nuevas. La referencia y
los resultados del curso permanecen separados del estudio histórico.
