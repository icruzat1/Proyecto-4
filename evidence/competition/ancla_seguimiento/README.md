# Ancla, comisiones y seis señales de precio

Ensayo del 25 de noviembre de 2026. En la escala principal, las 127 rondas de Netflix, Apple, Tesla, AMD y Meta muestran una comisión mediana de 55. Repetir la simulación completa con tarifa cero aumenta el patrimonio de cierre en 42 de mediana, comparando cada ronda consigo misma. Las listas de fechas por debajo de 10.000 y por encima o iguales a 15.610 y 23.000 coinciden exactamente. Son 34, 23 y 10 fechas, respectivamente. Las comisiones incluyen compras y ventas, a 5 por ejecución. El coste concreto de la ronda física de Apple sigue sin medirse. [Datos de ambas ejecuciones](comisiones.csv)

## Decisión

Ancla de seis señales en su modalidad alcista es la candidata experimental para buscar más cierres sobre 15.610. SW1 tiene mejor protección frente a pérdidas en el corte posterior. Ambas alcanzaron 23.000 en tres de las 35 rondas. En validación, la alternativa terminó mejor en 10 fechas, igual en 8 y peor en 17. La elección depende del objetivo de competencia. El selector instalado sigue usando SW1 como referencia.

| Histórico en banda ±25 % | Ancla SW1 ≥ 15.610 | Seis alcista ≥ 15.610 | SW1 bajo 10.000 | Seis alcista bajo 10.000 |
|---|---:|---:|---:|---:|
| 92 ventanas anteriores a 2024 | 16 | 22 | 27 | 33 |
| 35 ventanas desde 2024 | 7 | 9 | 7 | 11 |
| Tres ventanas adicionales | 0 | 1 | 0 | 1 |

Los conteos dan una observación a cada ronda. Al promediar primero dentro de cada empresa y asignar a cada una un quinto, los aciertos a 15.610 en las 35 fechas fueron 30,9 % en SW1 y 35,6 % en la alcista. Las reglas se fijaron antes de medir esta familia. El criterio prioritario de 23.000 seleccionó la salida de mitad protegida y el filtro de seis señales tanto para las alzas como para las bajas. Ninguna aumentó los aciertos a 23.000 en la comparación posterior. Los resultados completos incluyen las alternativas y las tres escalas. [Protocolo](../../../experiments/ancla_seguimiento/protocolo.md) · [Corte posterior](resumen_posterior.csv) · [Por empresa](empresas_posterior.csv)

En las fechas adicionales, SW1 y el filtro alcista cerraron en 13.610 y 17.060 en Apple, 11.159 y 13.819 en Meta y 10.236 y 9.993 en Netflix. Son fechas distintas de las 127 dentro de cada empresa. El calendario de Apple y Netflix se superpone entre empresas. Tesla y AMD carecían de otras ventanas completas admitidas en las fuentes utilizadas. [Fechas y huellas](fechas_adicionales.csv)

## Hipótesis de las ventas

Con banda ±25 %, Netflix aportó 38 intervalos entre liquidar toda la posición y la siguiente compra o el fin de la ronda. En 22 el precio final del intervalo superó al de la venta. Hubo dos empates de precio. Esta es una observación posterior al evento. Conservar mecánicamente la mitad de las acciones redujo los cierres de al menos 15.610 de siete a seis en las 35 fechas posteriores. [Registro de ventas de SW1](salidas_sw1.csv)

## Verificación y reproducción

El firmware lee el precio por SPI y conserva 32 cierres de bloque en la RAM del SoC. Cada 128 precios, el procesador compara el actual con seis cierres anteriores. Requiere dos señales consecutivas de cuatro votos netos para cambiar de régimen. En alza puede entrar hasta dejar 3.000 de caja y pospone las ventas ordinarias. Las operaciones de emergencia siguen teniendo prioridad. 

La imagen individual pasó ocho series de 20.000 precios en el banco RTL, con coincidencia de órdenes y cartera en cada tick frente al emulador del procesador y al modelo. El máximo observado fue de 725 ciclos sobre 2.262. El ruteo alcanzó 47,21 MHz con objetivo de 25 MHz. Estas pruebas se ejecutaron en macOS y no requieren acceso a la placa. [Assembly](ancla_seis_alza.s) · [Imagen experimental](ancla_seis_alza_experimental.bin) · [Evidencia de hardware](hardware.json)

Desde la raíz de proyecto-4, con Python y NumPy, estos comandos repiten el análisis con los precios y sus huellas ya incluidos. En Windows puede usarse py -3.

```sh
python3 experiments/ancla_seguimiento/diagnostico.py
python3 experiments/ancla_seguimiento/evaluar.py desarrollo
python3 experiments/ancla_seguimiento/evaluar.py posterior
python3 experiments/ancla_seguimiento/evaluar.py adicional
```

Con OSS CAD Suite, el comando siguiente vuelve a ensamblar y verificar la candidata en simulación.

```sh
python3 experiments/ancla_seguimiento/firmware.py
```
