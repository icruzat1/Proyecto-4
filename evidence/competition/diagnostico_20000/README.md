# Diagnóstico con ventanas de 20.000 ticks

Ensayo local el 18 de noviembre de 2026, ejecutado en macOS. Desde la raíz del proyecto, ejecutar `python3 strategy/diagnostico_20000.py` con NumPy, Numba, scikit-learn y threadpoolctl. El CSV registra las fechas, el número de minutos descartados al inicio, los ticks disponibles, la conversión y las métricas por ronda. Los nombres de las fuentes de precios y su procedencia están en ../mediana25_historica/README.md.

## Diseño

Se sortearon tres bloques disjuntos de 52 sesiones por acción, con semilla 20261119. Para Apple y Meta se usó un bloque de 2016–17 y dos de 2026. Netflix usa 2016–17 y AMD usa 2026. Dentro de cada bloque se sorteó un inicio posterior al primer minuto que permite observar 20.000 cotizaciones consecutivas y alcanzar la sesión 52. Se descartaron entre 4 y 265 minutos iniciales en estas doce rondas. Las cotizaciones se convirtieron al rango 1–255 usando la primera cotización del tramo como referencia. Las bandas 15, 25 y 50 son tres supuestos sobre las mismas fechas. Las prácticas de 20.000 bytes se pasaron enteras y conservaron el primer precio original. Parte del historial se ha usado en ensayos anteriores. Esta comparación sirve para diagnóstico.

Todos los modelos operan con caja inicial 10.000, comisión de 5 por ejecución, hasta 63 acciones por orden y ejecución al tick siguiente. Mantener intenta completar el lote inicial en tantos ticks como necesite, con las mismas restricciones. Para cada trayectoria se comprobó la identidad entre el capital inicial más el movimiento de precios multiplicado por las acciones mantenidas entre ticks menos las comisiones y el saldo final. El porcentaje de exposición promedia la fracción del patrimonio en acciones entre ticks. La caída máxima se mide respecto del máximo histórico de cada trayectoria. La mixta usa la configuración mixta elegida previamente y entrenada en otros símbolos, con el disparador de liquidación en 18.400. La pausa de 128 ticks restringe cambios de estado, no órdenes individuales.

## Comparación

Medianas de tres ventanas por mercado en banda 25. Las dos columnas finales dan el menor cierre y la cantidad de cierres de al menos 18.000 entre las doce rondas.

| Regla | Apple | AMD | Meta | Netflix | Peor | Desde 18.000 |
|---|---:|---:|---:|---:|---:|---:|
| Ancla | 10.000 | 14.052 | 13.783 | 11.172 | 9.943 | 2 |
| Ancla con lote inicial conservado | 11.817 | 15.020 | 12.539 | 12.109 | 10.172 | 2 |
| Mixta | 11.659 | 17.743 | 15.079 | 13.685 | 9.666 | 3 |
| Comprar y mantener | 16.323 | 19.896 | 12.486 | 15.606 | 8.008 | 3 |

El lote conservado usa aproximadamente un cuarto del capital inicial. En la primera ventana de Apple fueron 19 acciones. Ancla sola nunca compró. Al añadir una única compra inicial, la estrategia vendió esas 19 acciones en el tick 2.077 a 160 y terminó en 10.598. Al conservar el lote hasta el cierre a 229 alcanzó 11.914. En esa ventana mantener dio 17.868.

En AMD desde el 14 de julio, Ancla compró repetidamente durante la caída, tocó un patrimonio de 2.001 en el tick 4.304 y cerró en 36.494. La variante que conserva el lote inicial y exige un rebote de dos unidades para una única compra extra tras alcanzar ocho o menos terminó en 10.841 con una caída máxima del 67,2 %. Exigir esta confirmación redujo el peor retroceso de esa trayectoria y también su recuperación. Sobre las doce rondas centrales la variante alcanzó 18.000 una vez. Las hipótesis se exploraron en el mismo conjunto de diagnóstico.

En las prácticas anterior y META el lote conservado obtuvo 10.447 y 10.423, frente a 11.917 y 10.774 de Ancla. La banda 50 dio un peor cierre histórico de 9.383 para el lote conservado. Las conclusiones se restringen a las fuentes y supuestos de conversión descritos.
