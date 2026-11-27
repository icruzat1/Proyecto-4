# Exploración de Ancla sólida

El 18 de noviembre se comparó una modificación de Ancla con sus parámetros congelados antes de ejecutar 60 rondas reservadas. Las rondas tienen 20.000 precios y se generan a partir de bloques y remuestreos a precio coincidente de las dos prácticas disponibles. Las semillas son 8400000–8400059. Los mercados de desarrollo tienen semillas 8300000–8300059. El archivo `reserva.csv` contiene los resultados pareados y las huellas de los precios.

Se exploraron 72 combinaciones de período, referencia, umbrales y reserva. Se eligió por patrimonio limitado a 30.000 y penalización por cierres bajo 10.000, con un incentivo por alcanzar 25.000. Se exigió además cerrar ambas prácticas conocidas con al menos 10.000. Se eligió período 128, referencia con desviación limitada a 8, compra 6 bajo el punto de referencia, venta 8 sobre el punto y reserva de caja 3.000. El criterio de selección es exploratorio y se fijó después de una primera búsqueda. La media de patrimonio puede verse dominada por valores extremos.

| Estrategia | Media | Mediana | Bajo 10.000 | Al menos 25.000 | Mínimo | Máximo | Supera comprar y mantener |
|---|---:|---:|---:|---:|---:|---:|---:|
| Candidata | 23.383 | 12.126 | 21/60 | 5/60 | 3.504 | 413.546 | 49/60 |
| Ancla | 16.404 | 11.398 | 18/60 | 6/60 | 3.565 | 126.411 | 52/60 |
| Swing30 | 11.635 | 10.844 | 28/60 | 2/60 | 1.485 | 38.347 | 42/60 |
| Banda | 17.956 | 13.026 | 16/60 | 8/60 | 1.540 | 197.858 | 45/60 |

La candidata finaliza con 11.722 en la práctica anterior y 11.846 en META. No se recomienda para placa: su peor frecuencia de pérdidas y de resultados de al menos 25.000 en esta muestra no demuestra una mejora sólida frente a Ancla. No existe evidencia de que la muestra represente las rondas reales. La variante se encuentra únicamente en el evaluador numérico y no se ha validado en RTL ni sintetizado.

Una primera búsqueda con semillas 8100000–8100059 y reserva 8200000–8200059 produjo `ensayo_exploratorio.csv`, pero su candidata cerró bajo 10.000 en ambas prácticas públicas. Esta búsqueda motivó añadir esa condición a la selección siguiente. Las 60 rondas de la segunda reserva son distintas de las de la primera, pero proceden de los mismos procedimientos de generación y las prácticas eran conocidas.

Para reproducir la segunda exploración en macOS, desde la raíz del proyecto, con NumPy y Numba disponibles:

```sh
python3 strategy/experimento_ancla_solida.py
```
