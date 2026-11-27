# AMD: enero de 2022, 20.000 ticks por ronda

Ignacio solicitó expresamente contrastar las cinco estrategias con AMD desde
enero de 2022 y comunicó un resultado anterior de **10.017 con Ancla**. Esta
autorización es para el ensayo AMD solicitado y no altera la restricción de
usar `tb/practica.csv` para la entrega. No se conoce el minuto exacto del
inicio ni la normalización empleada por la maestra en la ronda de 10.017, de
modo que no se puede afirmar que las pruebas reconstruyan esa misma ronda o
utilizar ese saldo para elegir una escala retrospectivamente.

## Datos y construcción

La fuente es el archivo AMD de [Syncster Historical Market Data](https://huggingface.co/datasets/Garyliuwen/historical-market-data),
revisión `eff0dac55d843b3b83caec819efa213021a3e3e5`; el SHA-256 de su Parquet
es `3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60`.
Se usa el cierre de cada barra de un minuto de la sesión regular de Nueva York
(09:30–15:59); un tick simulado es una barra de un minuto, no una operación
individual. El subconjunto sin normalizar está en
`amd_2022_enero_abril.csv.gz`. Se verificaron sesiones y 390 minutos observados
por sesión del 3 de enero al 29 de abril, sin interpolar, rellenar ni envolver.

Control de fuente: el último cierre de barra del 4 de enero fue USD 144,42,
igual al cierre citado en [SEC/UBS](https://www.sec.gov/Archives/edgar/data/1114446/000111444622000068/tc7037436f_1fwp.htm).
El 3 de enero la fuente muestra USD 150,28, mientras esa referencia cita un
cierre oficial de USD 150,24. El control de dos días no valida cada minuto y
la diferencia puede depender de la convención de barra/cierre; no se ha
determinado la causa.

El ejemplo fijado comienza el 3 de enero a las 09:30 de Nueva York y termina
el 17 de marzo a las 11:19: son 20.000 barras a través de 52 sesiones, no 52
días calendario. El precio bruto va de USD 146,22 a USD 111,47. Este comienzo
se eligió para mostrar un ejemplo; no está identificado como el de la maestra.
Además se sortearon dos minutos por cada una de las 20 sesiones de enero,
dentro de los inicios que permiten abarcar exactamente 52 sesiones con 20.000
observaciones: 40 inicios. Están muy solapados y pertenecen a un único activo;
no representan 40 mercados ni 40 observaciones independientes.

Para todos los modelos se usaron caja 10.000, cero acciones y memoria vacía,
comisión 5 por orden ejecutada y ejecución al siguiente tick. El patrimonio
incluye acciones valoradas al último precio. «Banco» es la referencia virtual
de compra inicial del testbench, que no limita la compra a un byte de 63.

## La normalización cambia el resultado

No se conoce la transformación aplicada por la maestra a sus bytes 1–255. Se
fijaron estas tres hipótesis antes de simular, sin intentar reproducir 10.017:

1. **Dólar redondeado:** `round(precio_usd)`, acotado a 1–255.
2. **Inicio 128, banda 50:** `round(128 + 254*(p/p_inicial - 1))`, acotado.
3. **Inicio 128, banda 25:** `round(128 + 508*(p/p_inicial - 1))`, acotado.

Las bandas 25 y 50 fijan artificialmente el primer byte en 128; no se supone
que la maestra lo haga. En el ejemplo, dólar redondeado y banda 50 no necesitan
recorte. Banda 25 recorta 3.713 de 20.000 precios; en 24 de los 40 inicios
sorteados hubo algún recorte. Sus resultados son una prueba de sensibilidad a
la saturación, no una base fiable para elegir la estrategia oficial.

| Estrategia | Dólar redondeado | Caída máxima | Órdenes | Banda 50 | Caída máxima | Órdenes |
|---|---:|---:|---:|---:|---:|---:|
| Ancla | 8.303 | 22,61 % | 1 | 6.647 | 44,87 % | 1 |
| Swing v2 | 10.053 | 2,51 % | 2 | 9.336 | 51,31 % | 14 |
| Swing v2.1 | 10.000 | 0 % | 0 | 9.568 | 50,47 % | 14 |
| Swing v3 | 10.053 | 2,51 % | 2 | 9.336 | 51,31 % | 14 |
| Swing v3.1 | 10.000 | 0 % | 0 | 9.568 | 50,47 % | 14 |
| No operar | 10.000 | 0 % | 0 | 10.000 | 0 % | 0 |
| Comprar y mantener del banco | 7.615 | — | 1 | 5.315 | — | 1 |

Los 10.017 comunicados de Ancla corresponden a una prueba anterior; las
celdas de arriba son simulaciones nuevas con supuestos de inicio y escala
distintos y no son directamente comparables con aquella observación.

## Cuarenta inicios sorteados de enero

| Estrategia | Mediana dólar | Bajo 10.000 | Mediana banda 50 | Bajo 10.000 |
|---|---:|---:|---:|---:|
| Ancla | 9.192,5 | 36/40 | 8.320,5 | 30/40 |
| Swing v2 | 10.000 | 0/40 | 10.584,5 | 19/40 |
| Swing v2.1 | 10.000 | 0/40 | 10.098,5 | 20/40 |
| Swing v3 | 10.000 | 0/40 | 10.584,5 | 18/40 |
| Swing v3.1 | 10.000 | 0/40 | 10.098,5 | 20/40 |

Con dólar redondeado v2 y v3 no operaron en 30 de los 40 casos; v2.1 y v3.1
no operaron en ninguno. No perder en ese ensayo no equivale a haber detectado
ganancias. Ninguna de las cinco alcanzó 23.000 en ninguno de los 40 inicios
bajo dólar redondeado o banda 50. Son resultados de un solo episodio histórico
con solapamiento; no se extrapolan como probabilidades de la competencia.

En el ejemplo completo las cinco implementaciones assembly coincidieron por
tick con sus referencias de decisión, caja y acciones en las escalas dólar y
banda 50: 10 recorridos de 20.000 ticks ejecutados en el emulador RV32E. Esto
no es simulación RTL sobre AMD ni validación física con la maestra.

## Reproducción

```sh
python3 tools/comparar_amd_enero_2022.py \
  --fuente evidence/competition/amd_2022_enero/amd_2022_enero_abril.csv.gz \
  --salida evidence/competition/amd_2022_enero
python3 tools/auditar_amd_emulador.py
```

Requiere pandas, NumPy y pyarrow. Se guardaron los 40 inicios y 615 resultados
(41 inicios × 3 escalas × 5 estrategias), el detalle del ejemplo con los
precios USD y los tres bytes, el origen, la semilla y los hashes. Los archivos
son [rondas](rondas.csv), [resumen](resumen.csv),
[precios del ejemplo](precios_AMD_3ene2022_20000_ticks.csv),
[metadatos](metadatos.json) y [emulador](emulador.json).
