# Comparación con rondas de 20.000 ticks

El 24 de noviembre Ignacio indicó asumir que una ronda tiene 20.000 ticks. Es
un supuesto para esta comparación, no una duración confirmada por el
enunciado. Una ronda comienza en frío con 10.000, cero acciones, sin órdenes
pendientes y sin historial. Todas las estrategias reciben la misma secuencia;
las órdenes se ejecutan al siguiente precio y cada operación paga 5.

La entrada autorizada `tb/practica.csv` contiene exactamente 20.000 precios
consecutivos, desde el tick 0 hasta el 19.999. Así hay un solo inicio posible
que permita una ronda continua completa: el primero. No se usó el archivo
`practica_meta.csv`, no se envolvió la secuencia ni se agregaron precios.

| Estrategia | Patrimonio final | Caída máxima | Órdenes | Comisiones |
|---|---:|---:|---:|---:|
| Ancla | 11.917 | 47,53 % | 25 | 125 |
| Swing v2 | 33.794 | 26,27 % | 104 | 520 |
| Swing v2.1 | 34.690 | 29,53 % | 100 | 500 |
| Swing v3 | 36.339 | 24,51 % | 112 | 560 |
| Swing v3.1 | 37.899 | 24,21 % | 102 | 510 |
| No operar | 10.000 | 0 % | 0 | 0 |
| Comprar y mantener del banco | 6.497 | 61,96 % | 1 | 5 |

El patrimonio al cierre incluye las acciones valorizadas al último precio. La
referencia comprar y mantener usa la convención del testbench, que calcula la
compra virtual máxima inicial; no está limitada a 63 acciones por un byte SPI.

V3.1 obtiene el mejor resultado de las cinco en esta secuencia, pero esta única
ronda ya era conocida al ajustar las versiones y no permite estimar la
probabilidad de éxito ni elegir con confianza para otros puntos o mercados.
Los resultados coinciden con la comparación y las simulaciones RTL anteriores.
La conexión física con la maestra no se ha comprobado.

`tools/evaluar_ventanas_20000.py` sortea inicios solo si cada uno permite
20.000 precios reales y consecutivos. Las ventanas de una serie pueden
solaparse y, en ese caso, no son independientes. Necesitará un CSV autorizado
con más de 20.000 registros para medir inicios diferentes. No son necesarias
fechas si solo se requiere un horizonte de 20.000 ticks; sí hacen falta
identificadores si se quieren atribuir resultados a mercados concretos.

```sh
python3 tools/evaluar_ventanas_20000.py \
  --salida evidence/competition/ventanas_20000_practica
```

[Detalle de la ronda](rondas.csv) · [Resumen](resumen.csv) ·
[Cobertura y huella del archivo](metadatos.json).
