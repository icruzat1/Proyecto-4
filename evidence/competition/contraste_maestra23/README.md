# META y la meta de 23.000

**Decisión del 23 de noviembre de 2026.** Mantener Swing30 como referencia. El cierre a 23.500 recuperó cuatro aciertos en 756 ventanas móviles conocidas, pero en la reserva con la escala central ambas versiones acabaron en 0/26. La regla de giro elegida en desarrollo, reversión Y=16, también quedó en 0/26. Las rondas son simuladas y el saldo de la maestra externa sigue pendiente.

## Qué reproduce la práctica de META

Los cuatro tramos de búsqueda, en dos fuentes, apuntan a los mismos minutos. Los 20.000 precios corresponden a cierres observados de la sesión regular entre el 23 de febrero de 2022 a las 15:20 y el 9 de mayo a las 10:39, hora de Nueva York. Con los primeros 2.000 puntos, mínimos cuadrados sobre Syncster predice 17.662 de los 18.000 restantes exactamente. El ajuste posterior que minimiza el mayor error de redondeo obtiene 17.993 exactos y siete a un punto. Ambos modelos mantienen intactos sus coeficientes en la validación. En AlgoSeek, mínimos cuadrados reproduce 17.322 enteros del tramo de validación y los demás quedan a un punto. El ajuste minimax es sensible a discrepancias puntuales de esa fuente.

Sobre Syncster, redondear 2,38788150 × cierre − 309,853108 y limitar a [1, 255] reproduce un saldo de 32.968 con Swing30. Con los mismos minutos y la escala histórica 128/508 se obtienen 28.228. Reescalar los extremos de todo el tramo a 100 y 255 da 19.998/20.000 precios exactos. Esta última comprobación utiliza todo el período y describe una hipótesis sobre cómo se preparó esta práctica. El rango observado en la primera práctica fue 72–190. La búsqueda de su origen a paso de un minuto en las fuentes examinadas quedó abierta.

En META, el precio pasó de 108 a 184 en el tick 17.200. Swing30 tenía 163 acciones antes del salto: el incremento de patrimonio atribuible al movimiento fue 12.388 de las 22.968 unidades de ganancia de la ronda. Dos de los 60 gráficos conocidos de META incluían fechas de la práctica. Si se retiran, el único acierto previo de Swing30 sigue siendo Apple, ahora sobre 58 gráficos.

## Comparación emparejada

| Regla | Práctica 1 | Práctica META | 60 conocidos, escala central | 756 móviles, escala central | Reserva, escala central |
| --- | ---: | ---: | ---: | ---: | ---: |
| Swing30 | 31.739 | 32.968 | 1/60 | 43/756 | 0/26 |
| Swing30 con cierre a 23.500 | 24.017 | 28.968 | 1/60 | 47/756 | 0/26 |
| Reversión Y=16 con cierre | 9.903 | 8.952 | 5/60 | 6/756 | 0/26 |

La reserva contiene dos gráficos de Apple, doce de AMD y doce de META, sin fechas compartidas con los conjuntos anteriores dentro del mismo activo. Los archivos disponibles de Netflix no dejan otro bloque íntegro admisible. Las 756 ventanas móviles se solapan. En la reserva central, Swing30 y su cierre tuvieron doce pérdidas y mediana 10.735. Reversión Y=16 tuvo diez pérdidas y mediana 11.588,5. La peor caída ronda el 99 % en los tres casos. Los mismos 26 tramos, reescalados a 100–255, produjeron 0, 0 y 1 aciertos, respectivamente. A 72–190 produjeron 3, 4 y 1. Los escenarios de escala comparten observaciones.

En dos rondas de AMD la reversión disparó el cierre con 2.322 y 1.474 acciones. Necesitó 37 y 24 ticks para liquidar, y pasó de 24.386 a 12.429 y de 29.101 a 20.641. El simulador respeta el límite de 63 acciones por orden y descuenta las comisiones. El salto de META plantea otra pregunta comprobable: cuánto del rendimiento se mantiene en rondas donde no se está comprado antes del mayor salto.

## Reproducir

Desde la raíz de este repositorio, en un entorno con Python, NumPy, Numba, pandas, SciPy, PyArrow y python-dateutil, ejecutar los siguientes comandos. Se probaron en macOS con Python 3.13.9, NumPy 2.3.5, Numba 0.62.1, SciPy 1.16.3 y Icarus 13.0. En Windows se puede sustituir python por py -3. La ejecución en Windows queda pendiente.

```sh
python strategy/validar_giros23.py desarrollo
python strategy/validar_giros23.py reserva
python strategy/auditar_contraste23.py
```

Para rehacer la búsqueda y la selección de fechas desde los archivos originales, preparar los [Parquet de la revisión anterior](../feedback_23k/README.md) con los nombres y hashes de sus manifiestos. Ejecutar, en este orden, antes del bloque anterior:

```sh
python strategy/identificar_practica_meta.py RUTA_A_PARQUETS
python strategy/calibrar_practicas23.py RUTA_A_PARQUETS
python strategy/mercados_contraste23.py RUTA_A_PARQUETS
```

- [Protocolo](protocolo.md) y [elección congelada](seleccion.json). La candidata se elige en los 60 antes de abrir los saldos reservados. La normalización por extremos se realiza al construir cada serie de prueba. El algoritmo solo ve los bytes ya recibidos.
- [Búsqueda temporal](identificacion_meta.csv), [calibraciones](calibracion_practicas.csv), [control positivo](control_identificacion.csv), [primera práctica](busqueda_primera.csv) y [reconstrucción del patrimonio](reconstruccion_swing.csv).
- [Desarrollo por modelo y activo](desarrollo_resumen.csv), [fechas de reserva](reserva_fechas.csv), [resumen reservado](reserva_resumen.csv) y [resultados por ronda](reserva_rondas.csv). Los archivos NPZ conservan los precios para repetir el análisis; el manifiesto de la reserva incluye el SHA-256 de cada vector.
- [Auditoría](auditoria.csv) y [tres controles para la maestra](controles_maestra.csv). Icarus ejecutó la tarea contable original del curso sobre 160.000 ticks de las reglas comparadas. Los tres vectores adicionales especifican el byte emitido y el ejecutado, la caja y las acciones esperadas. Sus patrimonios finales son 10.000, 10.010 y 8.040. Para la prueba física hacen falta los precios ejecutados y el saldo oficial desde el reinicio.
