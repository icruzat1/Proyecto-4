# Swing30 y la meta de 25.000 de patrimonio medio

La comparación final usa 1.120 rondas de reserva y repite las dos prácticas públicas. Cada ronda parte con 10.000, dura 20.000 ticks y cobra 5 por cada orden ejecutada al precio del tick siguiente. El patrimonio incluye las acciones que queden, valoradas al último precio. Las tres estrategias reciben los mismos precios. La unidad de comparación es el patrimonio final por ronda.

## Comparación con los parámetros fijados

| Mercados | Estrategia | Media final | Mediana | Final ≥25.000 | Final <10.000 | Supera comprar y mantener |
|---|---|---:|---:|---:|---:|---:|
| 2 prácticas públicas | Swing30 | 32.353,5 | 32.353,5 | 2 | 0 | 2 |
| 2 prácticas públicas | Reserva | 25.662,5 | 25.662,5 | 2 | 0 | 2 |
| 2 prácticas públicas | Banda | 8.177 | 8.177 | 0 | 2 | 1 |
| 320 remuestreos de variaciones | Swing30 | 9.397 | 9.025 | 5 | 188 | 235 |
| 320 remuestreos de variaciones | Reserva | 42.658 | 10.741 | 48 | 134 | 234 |
| 320 remuestreos de variaciones | Banda | 24.257 | 11.347 | 34 | 132 | 240 |
| 320 remuestreos dentro del rango histórico | Swing30 | 12.854 | 11.672 | 13 | 102 | 222 |
| 320 remuestreos dentro del rango histórico | Reserva | 11.828 | 11.156 | 2 | 111 | 212 |
| 320 remuestreos dentro del rango histórico | Banda | 15.739 | 13.545,5 | 32 | 58 | 266 |
| 480 sintéticas | Swing30 | 49.226 | 43.831,5 | 338 | 69 | 454 |
| 480 sintéticas | Reserva | 784.819 | 117.201 | 409 | 6 | 453 |
| 480 sintéticas | Banda | 712.523 | 78.379,5 | 353 | 67 | 403 |

Reserva aparta 3.500 para comprar en lotes de hasta 63 cuando el precio cae a 8 o menos. Desde 20 liquida la posición. En compras ordinarias calcula la cantidad disponible con el precio observado. Una variación al ejecutar puede consumir parte de la reserva. En las 249 series de variaciones que quedaron siempre sobre 8 promedió 10.567 y ninguna terminó en 25.000. En las 71 que llegaron a 8 o menos promedió 155.203. Las 48 rondas que alcanzaron la meta pertenecen a ese segundo grupo. Al excluir el 5 % de mayores patrimonios, la media de las restantes 304 bajó a 14.808. El mayor patrimonio individual alcanzó 1.302.732. Los generadores con precios recortados entre 1 y 255 pueden producir rebotes especialmente favorables para una compra cerca del límite.

Banda reserva 1.000 para la misma maniobra de precios bajos. En un mercado tranquilo compara el precio con una media móvil exponencial calculada hasta el tick anterior, con factor 1/512. Compra a partir de cuatro unidades bajo la media y vende a partir de dos sobre ella. En los mercados con más movimiento usa las señales ordinarias de Swing30. En los remuestreos que conservaron el rango aumentó la media de 13.922 a 16.198 con la práctica anterior y de 11.786 a 15.280 con META. Sus saldos en las prácticas completas fueron 7.556 y 8.798, respectivamente. Swing30 original alcanzó 31.739 y 32.968.

## Diseño del ensayo

Se probaron 27 combinaciones de caja reservada, precio de compra y margen de venta en el primer ensayo. El desarrollo usó 64 remuestreos de variaciones, 16 sintéticas y las dos prácticas. Se buscó una media de al menos 25.000 en los remuestreos y se priorizó la mediana entre las candidatas que cumplieron esa meta, con al menos 20.000 en cada práctica y 25.000 de media sintética. Una primera validación incluyó 160 rondas por método de remuestreo y 240 sintéticas. La debilidad observada dentro del rango histórico motivó el segundo ensayo.

Para Banda se probaron 36 combinaciones de reserva, velocidad de la media y umbrales de entrada y salida. El desarrollo incluyó 32 rondas por método de remuestreo y 16 sintéticas. Se maximizó la menor de las tres medias hasta el objetivo de 25.000, con desempate por mediana. Cada serie pública también se midió. Después de evaluar Banda con semillas propias de reserva, se congelaron ambas configuraciones y se hizo la comparación final con semillas distintas desde 5.500.000.

Cada método de remuestreo dedica el mismo número de rondas a ambas prácticas y a bloques de 64, 128, 256 y 512 ticks. El primero concatena variaciones y limita los precios al intervalo 1–255. El segundo concatena segmentos de cotizaciones cuyo precio de empalme coincide exactamente, de modo que mantiene el rango histórico de cada práctica. Las rondas sintéticas se reparten por igual en ocho familias. Las semillas son nuevas, pero los remuestreos reutilizan dos fuentes públicas conocidas durante el desarrollo. La composición de los tres mercados ocultos sigue abierta.

Se ejecutó la referencia en Python en macOS. Una segunda reconstrucción del saldo verificó cada tick de las dos nuevas variantes en 21.000 precios, incluyendo pasos de compra y salida a precios bajos. Las nueve pruebas unitarias existentes de estrategia pasaron. Las nuevas variantes son experimentos de software. Quedan pendientes Windows, una implementación en la FPGA si se elige una candidata, y la medición con la maestra.

## Reproducción

Desde la raíz de proyecto-4, con Python 3 y acceso al historial local de Git para recuperar la práctica anterior:

```sh
python3 strategy/validate_swing30_media.py desarrollo
python3 strategy/validate_swing30_media.py reserva
python3 strategy/validate_swing30_media.py desarrollo --banda
python3 strategy/validate_swing30_media.py reserva --banda
python3 strategy/validate_swing30_media.py comparacion
```

En Windows puede invocarse el mismo script con `py -3`. [Resultados por ronda](comparacion.csv) · [Resumen final](comparacion_resumen.csv) · [Primera selección](seleccion.json) · [Selección de Banda](banda_seleccion.json).
