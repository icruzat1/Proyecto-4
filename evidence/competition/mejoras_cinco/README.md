# Comparación y desarrollo de cinco estrategias

Se conservan Ancla, Swing v2 y Swing v3 en la imagen combinada que está en la
Go Board. Se crearon por separado Swing v2.1 y v3.1: cambian el descuento mínimo
para armar una entrada en mercado tranquilo de cinco a seis puntos respecto de
la media de 64 precios. El resto de cada estrategia permanece igual. Las .1
tienen assembly, referencia, simulaciones e imágenes independientes; no están
en SW2 o SW3 de la imagen actualmente cargada.

## Comparación principal

Solo se usó `tb/practica.csv`: 20.000 precios consecutivos, sin etiquetas de
mercado en el archivo. Todas las rondas empiezan con 10.000 y cero acciones;
la orden se ejecuta al precio siguiente y cada ejecución paga 5. El patrimonio
incluye las acciones al último precio. La caída es la mayor caída porcentual
desde un máximo previo de patrimonio.

| Estrategia | Patrimonio en ronda completa | Caída máxima | Órdenes | Comisiones | Segunda mitad reiniciada |
|---|---:|---:|---:|---:|---:|
| Ancla | 11.917 | 47,53 % | 25 | 125 | 8.101 |
| Swing v2 | 33.794 | 26,27 % | 104 | 520 | 11.863 |
| Swing v2.1 | 34.690 | 29,53 % | 100 | 500 | 11.476 |
| Swing v3 | 36.339 | 24,51 % | 112 | 560 | 11.863 |
| Swing v3.1 | 37.899 | 24,21 % | 102 | 510 | 11.476 |
| No operar | 10.000 | 0 % | 0 | 0 | 10.000 |
| Comprar y mantener del banco | 6.497 | 61,96 % | 1 | 5 | ver CSV |

La segunda mitad reiniciada usa los precios 10.000–19.999, pero empieza de
nuevo con 10.000, cero acciones y sin historial; no se suma al resultado de la
ronda completa. Las cuatro ventanas de 5.000 del CSV también se reinician y son
cortes cronológicos, no empresas ni mercados identificados.

En la ronda completa, v2.1 supera a v2 por 896, pero su caída aumenta de
26,27 % a 29,53 %. V3.1 supera a v3 por 1.560 y su caída baja ligeramente de
24,51 % a 24,21 %. Ambas .1 terminan 387 por debajo de su versión original al
reiniciar la segunda mitad. Por eso las .1 se conservan como candidatas
experimentales, sin calificarlas como mejora demostrada para las series ocultas.

La referencia del banco hace una compra virtual completa al primer precio; en
la práctica adquiere 66 acciones, aunque una orden SPI real admite 63. Se expone
porque es la referencia del banco, no como una orden ejecutable idéntica.

## Ensayos adicionales

| Ensayo | Ronda completa | Caída máxima | Segunda mitad reiniciada | Cautela |
|---|---:|---:|---:|---|
| Ancla con reserva 2.000 | 12.113 | 51,17 % | 7.879 | Mayor cierre, mayor caída y peor segunda mitad. |
| Ancla con período 160 | 12.654 | 48,53 % | 8.101 | Peor que Ancla en los cuatro cortes de desarrollo de 2.500. |
| V2.1, espera 384 | 39.497 | 26,64 % | 11.968 | Último tramo reiniciado cae 636 frente a v2.1. |
| V3.1, espera 384 | 43.743 | 24,34 % | 11.968 | Último tramo reiniciado cae 636 frente a v3.1. |

La espera 384 reemplaza la salida por falta de avance a los 256 ticks por una a
los 384; no es una quinta versión oculta ni sustituye v2.1 o v3.1. Los ensayos
384 mejoraron la ronda completa y la segunda mitad frente a sus respectivas .1,
pero en el tramo 15.000–19.999 cerraron en 11.473 frente a 12.109 de las .1.
La caída de la segunda mitad subió de 22,84 % a 25,70 %. Esto incumple dos
puertas de riesgo fijadas antes de medir: pérdida máxima de 500 por tramo y
aumento máximo de dos puntos porcentuales de caída en la segunda mitad.

La Ancla de período 160 cerró 737 por encima de Ancla en la ronda completa,
pero la elección basada en la primera mitad la descartó por perder en los cuatro
cortes de 2.500. El ensayo de reserva 2.000 tampoco pasó las puertas iniciales.
Se generaron y verificaron versiones aisladas para estudiar esos intercambios;
ninguna se cargó en la placa.

## Alcance y conclusión de trabajo

Los parámetros se exploraron en tres rondas sucesivas sobre la misma práctica.
La segunda mitad ya era conocida de trabajos anteriores, y las pruebas nuevas
se ajustaron después de observar resultados previos. Por ello ni los cortes ni
la segunda mitad son una validación independiente o representativa de las tres
series ocultas. No se usaron cotizaciones de otros archivos para estos ensayos.

De las cinco versiones, v3.1 tiene el mayor cierre y la menor caída en esta
práctica completa. V3 es la mejor de las cinco que ya está seleccionable en la
placa y se conserva como candidata preparada para la maestra. V2 conserva una
alternativa distinta; Ancla sigue disponible como alternativa adicional. Los
ensayos 384 son prometedores para seguir midiendo, pero su caída y pérdida en el
último corte impiden recomendarlos como cambio automático de la imagen actual.
La selección final depende de probar con la maestra y del reglamento de uso de
los pulsadores.

## Compatibilidad técnica y estado físico

El selector cargado, con A/S2/S3 confirmados visualmente, comparte el mismo
esclavo SPI entre sus tres estrategias. Las versiones .1 y espera 384 se
implementaron como imágenes individuales con el mismo periférico. Las rondas
completas y las segundas mitades coincidieron tick a tick con sus modelos. Las
cuatro imágenes Swing experimentales pasaron 400/400 respuestas SPI en una
simulación de pines extraída de cada bitstream, usando tramos de la práctica que
sí diferencian cada ensayo de su base.

La prueba de transporte usó los 118 precios distintos que aparecen en
`practica.csv`, con cuatro fases a 1 MHz y comprobaciones a 100 kHz. También
probó decisión estable por trama, lectura y llegada simultáneas, tramas
interrumpidas y reinicio. Son pruebas digitales; no prueban la comunicación con
la maestra física. La peor latencia en las rondas completas de las cinco
versiones quedó bajo el límite de 2.262 ciclos del banco a 25 MHz.

Si falla la comunicación con todas las opciones, cambiar de estrategia puede no
resolver un problema del SPI compartido. Si la comunicación funciona y una
versión falla, comparar sus respuestas y tiempos ante los mismos precios. El
resultado observado en la maestra debe registrarse por separado de la simulación.

## Reproducción

```sh
python3 tools/optimizar_tres_practica.py
python3 tools/optimizar_regimen_tres.py
python3 tools/optimizar_cinco.py
python3 tools/generar_ancla_p160.py
python3 tools/generar_swing_v2_1_v3_1.py
python3 tools/generar_swing_espera384.py
python3 tools/resumir_cinco_practica.py
python3 tools/probar_swing_nuevas_pines.py
python3 tools/auditar_mejoras_cinco.py
```

Para ensayos RTL se emplea `tools/proyecto_swing_v2_1_v3_1.py` o
`tools/proyecto_swing_espera384.py` con `sim --variant ... --series ...` y la
opción `--archive`. Para recuperar la imagen física actual se mantiene
`python3 tools/diagnostico_flash_mac.py --program-selector3-display`. Los
comandos `--program-swing30-v2-1` y `--program-swing30-v3-1` graban imágenes
individuales experimentales y por tanto sustituyen temporalmente el selector;
no se ejecutaron durante este análisis.

[Comparación por cortes](comparacion_cinco.csv) · [Métricas y huellas](comparacion_cinco.json) ·
[Selección y puertas](resultado.json) · [Auditoría](auditoria.json) · [Pruebas de pines](pines/resumen.json) ·
[Protocolo SPI](../mejoras_tres_practica/protocolo_spi.log).
