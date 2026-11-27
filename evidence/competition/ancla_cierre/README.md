# Ancla con cierre confirmado

Ensayo del modo equilibrado, 24 de noviembre de 2026. La implementación y los protocolos están en `experiments/ancla_cierre/`. El informe acumulativo del proyecto presenta los resultados en las páginas 19–22.

## Qué se verificó

Cada ronda tiene 20.000 cierres de un minuto observados en 52 sesiones bursátiles consecutivas. Se inicia con 10.000 de caja y cero acciones. Una orden de hasta 63 acciones emitida en un tick se ejecuta en el siguiente, con una comisión de 5 por operación efectiva. El resultado final incluye las acciones valoradas al último precio.

La candidata inicia las ventas cuando el patrimonio alcanza 23.500. Si la última venta deja la caja bajo 23.000, retoma Ancla. Si la caja llega a 23.000 y está sin acciones, deja de operar. El umbral y las reglas de reserva se fijaron antes de sortear el panel. La trayectoria AMD que dio origen a la regla se mantiene como control separado.

| Escala de precios | Rondas | Metas de Ancla | Metas con cierre confirmado | Pérdidas con cierre confirmado |
| --- | ---: | ---: | ---: | ---: |
| Banda ±25 % | 67 | 5 | 8 | 19 |
| Banda ±25 %, fechas reservadas | 5 | 2 | 2 | 0 |
| Banda ±25 %, hasta 5 % en los límites 1 o 255 | 41 | 0 | 0 | 16 |
| Banda ±50 % | 67 | 0 | 0 | 27 |
| Extremos de la ronda a 100–255 | 67 | 0 | 0 | 26 |

Las escalas reutilizan fechas. En la principal, Ancla original tocó 23.000 en ocho rondas y la candidata aseguró esas ocho en caja. En las otras 59 rondas la trayectoria original nunca llegó a la meta. El peor patrimonio final de la candidata fue 2.389 y su mayor caída desde un máximo durante una ronda llegó al 96,80 %. La estrategia mantuvo una mediana de caídas del 39,27 %. Las fechas reservadas corresponden a tres ventanas de Meta y dos de Tesla. Las 67 rondas aportan 16 de Apple, 19 de AMD, 17 de Meta, 13 de Netflix y dos de Tesla. Para evaluar la competencia sigue faltando conocer qué precios transmite la maestra.

## Cómo reproducir

Ejecutar desde la raíz del repositorio con Python 3.10 o superior, NumPy y pandas. Las rutas de estos ejemplos son relativas. Para la síntesis y el banco RTL también se necesita el entorno FPGA del proyecto con Verilator, Yosys, nextpnr-ice40 e icepack. Los comandos se comprobaron en macOS y su ejecución en Windows queda pendiente.

```text
python experiments/ancla_cierre/medir.py
python experiments/ancla_cierre/diagnosticar.py
python experiments/ancla_cierre/rebotes.py
python experiments/ancla_cierre/verificar_hw.py
```

`precios.npz` contiene los bytes para reproducir la comparación sin descargas. `fechas.csv` identifica el minuto de inicio y fin en hora de Nueva York, la referencia del día anterior, los SHA-256 y el número de precios en los límites de cada escala. `fechas_previas.csv` contiene las exclusiones históricas por empresa. `cobertura.csv` identifica los tramos y las fuentes utilizados. La semilla del sorteo es 2026112423.

Para reconstruir los precios a partir de los insumos originales se requiere también PyArrow. El primer argumento es un directorio con `panel.parquet` (SabineRiffel/Project-Trading, revisión d363f1d2e4fb3fc43880cc88609911199b142bf1) y `hf_AMD.parquet` y `hf_META.parquet` (Syncster Historical Market Data). El segundo argumento es el archivo de minutos de Tesla de GetData Finance. Las dos series adicionales de Apple están en los directorios de evidencia del proyecto. El programa comprueba los SHA-256 de los insumos antes de procesarlos.

```text
python experiments/ancla_cierre/preparar.py "directorio/de/parquets" "directorio/TSLA_1m.csv"
```

`rondas.csv` registra el patrimonio, la caja, las acciones, las comisiones, las caídas, los intentos de cierre y las huellas de órdenes. `resumen.csv` y `pares.csv` contienen los agregados y las comparaciones sobre fechas idénticas. `maximos_ancla.csv` guarda el patrimonio máximo intrarronda de Ancla original y el primer tick que alcanzó 23.000. `controles.csv` incluye la práctica oficial, la práctica histórica de Meta y el episodio de AMD. Los dos últimos sirven para investigación. Para la entrega se conserva la práctica oficial multimercado.

## Venta ordinaria en rebotes menores

Después de medir el límite de ocho rondas se ensayó una sola modificación. Reducir de 32 a 8 el umbral entero de venta ordinaria elevó de 12 a 23 la mediana de órdenes y redujo la caída mediana del 39,27 % al 31,57 %. En las 67 fechas principales las metas bajaron de ocho a siete, las pérdidas de 19 a 17 y la mediana final de 11.514 a 11.176. En siete secuencias de Amazon, Microsoft, Nvidia y PayPal, cada variante consiguió cero metas y cuatro cierres bajo 10.000. En la práctica oficial el resultado pasó de 11.917 a 9.175. La imagen experimental corresponde a la versión con el umbral original de venta.

`rebotes_rondas.csv` contiene el resultado de cada comparación y `rebotes_resumen.csv` agrupa metas, riesgo y actividad. Para volver a generar el PDF, se necesitan pypdf, ReportLab y la versión de 18 páginas del informe que termina con «40 inicios de enero».

```text
python experiments/ancla_cierre/informe.py "informe_de_18_paginas.pdf" "informe_de_22_paginas.pdf" --rebotes
```

## Firmware y placa

La imagen experimental de este directorio se sintetizó y ruteó para iCE40 HX1K. Ocupa 1.060 de 1.280 celdas. El ruteo estimó 47,21 MHz para un reloj de 25 MHz. En cada uno de los 40.000 ticks se comprobaron la orden, caja, acciones y patrimonio del simulador. El caso más lento tomó 661 de los 2.262 ciclos disponibles por decisión. El programa de 154 instrucciones y el RTL empleados se identifican por sus SHA-256 en `hardware.json`.

| Control | Patrimonio | Órdenes ejecutadas | Máximo de ciclos |
| --- | ---: | ---: | ---: |
| Práctica oficial multimercado | 11.917 | 25 | 558 |
| AMD desde el 3 de enero de 2022, banda ±25 % | 27.330 | 129 | 661 |

SHA-256 de `ancla_cierre_experimental.bin`:

```text
cc6006c0eb4bdddaf377f949f3d6131f4745022f6a4d687c6815adf6aba27e88
```

`rtl_practica.log` y `rtl_amd_25.log` contienen los dos resultados 5/5. La prueba física con la maestra está pendiente. La imagen combinada de uso en el laboratorio conserva SW1 Ancla, SW2 Swing30 v2 y SW3 Swing30 v3.
