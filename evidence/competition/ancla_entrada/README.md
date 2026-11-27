# Ancla con compras por tramos y ventas por posición

Estudio del modo equilibrado del 24 de noviembre de 2026, hora de Santiago. La meta es terminar con al menos 23.000, partiendo de 10.000. El programa de referencia es Ancla con cierre confirmado. En las tres estrategias, las órdenes se ejecutan al precio siguiente, con comisión de 5, en lotes de hasta 63 acciones. La imagen experimental de esta carpeta ejecuta exclusivamente la venta a ocho puntos.

## Diseño y decisión

Se probaron 15 variantes de compra y 9 con una venta adicional en las 32 rondas de 2022–2023. Las fechas, el programa y los criterios aparecen en `experiments/ancla_entrada/protocolo.md`. `seleccion.json` identifica las dos finalistas y las huellas que se verifican antes de abrir las 35 rondas posteriores. Las 67 rondas ya se habían utilizado para medir la referencia. Las dos ventanas externas de Tesla se obtuvieron después de fijar las finalistas. No comparten sesiones de Tesla con los intervalos documentados en el proyecto.

| 35 rondas de 2024–2026, banda ±25 % | Metas | Bajo 10.000 | Mediana final | Caída mediana |
| --- | ---: | ---: | ---: | ---: |
| Cierre confirmado | 3 | 7 | 11.514 | 40,92 % |
| Compra en dos tramos | 3 | 7 | 11.960 | 33,04 % |
| Venta a ocho puntos | 4 | 7 | 11.673 | 39,00 % |

La compra en dos tramos conserva 5.000 de caja hasta una caída del 25 % desde la primera compra de la posición. Entonces libera la reserva ordinaria hasta 3.000. La venta a ocho puntos conserva las entradas originales. Cuando el precio observado alcanza al menos ocho unidades sobre la primera compra ejecutada de la posición ordinaria, vende por lotes hasta quedar sin acciones. La emergencia y el cierre confirmado global conservan su prioridad. Las dos finalistas pueden operar sin conocer activo, fecha, precios futuros ni duración de la ronda.

La venta a ocho aseguró 25.127 en AMD en julio de 2026, frente a 21.303 de la referencia. Fue el único acierto adicional y ocurrió en una ventana con 2,25 % de precios saturados. En banda ±50 % y al reescalar a 100–255, las tres estrategias quedaron en 0/35. Las escalas reutilizan las mismas rondas. El nuevo programa es candidato de laboratorio. La placa física conserva SW1 Ancla, SW2 Swing30 v2 y SW3 Swing30 v3.

## Tesla independiente

| Muestra 2022, banda ±25 % | Referencia | Dos tramos | Venta a ocho |
| --- | ---: | ---: | ---: |
| 5 de julio a 15 de septiembre | 13.190 | 12.240 | 13.070 |
| 13 de octubre a 27 de diciembre | 884 | 877 | 861 |

Se usó el cierre ajustado para corregir la división de acciones del 25 de agosto. El sorteo eligió un inicio por trimestre entre los minutos admisibles, con semilla 2026112424, sesión regular y 20.000 observaciones en 52 sesiones consecutivas. El último precio de la sesión anterior sirvió para transformar los precios. En la segunda ventana, la candidata terminó con 1 de caja y 860 acciones valoradas a 1. Se publican las fechas, huellas, resultados y agregados de la muestra. El archivo de origen se distribuye por su proveedor. [HistoricalData.net, muestra gratuita de 2022](https://historicaldata.net/stocks.html?direct=1)

## Simulación de la imagen experimental

| Serie de 20.000 ticks | Patrimonio | Órdenes | Máx. ciclos |
| --- | ---: | ---: | ---: |
| Práctica oficial multimercado | 11.685 | 48 | 577 |
| AMD desde el 3 de enero de 2022 | 27.330 | 129 | 676 |
| AMD desde el 17 de julio de 2026 | 25.127 | 78 | 676 |
| Tesla desde el 13 de octubre de 2022 | 861 | 53 | 599 |

Se contrastaron los bytes observados por SPI, el libro del banco de pruebas, el modelo de estrategia y los registros de caja y acciones del emulador en 80.000 ticks. La síntesis y el ruteo para iCE40 HX1K produjeron un programa de 170 instrucciones, 1.060 de 1.280 celdas lógicas y 47,21 MHz para el reloj de 25 MHz. El plazo medido por el banco fue de 2.262 ciclos por decisión. La SHA-256 de `ancla_venta_ocho_experimental.bin` es `10db4e8d344385422fb4507370e3c9092c68a1c9a0695eff1994bbe58cebd8c4`. Los registros completos y los identificadores del RTL están en `hardware.json` y en los cuatro archivos `rtl_*.log`.

## Reproducción

Desde la raíz del repositorio, con Python 3.10 o posterior. El estudio principal requiere NumPy. Los diagnósticos y el calendario de la muestra externa utilizan el entorno de análisis del proyecto con pandas, PyArrow, Numba y python-dateutil. Para la simulación y el ruteo se requiere la cadena OSS CAD Suite del proyecto con Verilator, Yosys, nextpnr-ice40, icepack y un compilador C++. Se ejecutó en macOS. Las rutas son relativas y la ejecución en Windows queda pendiente.

```text
python experiments/ancla_entrada/estudiar.py disenar
python experiments/ancla_entrada/estudiar.py validar
python experiments/ancla_entrada/oportunidad.py
python experiments/ancla_entrada/tesla.py "ruta/stocks_sample_2022H2.zip"
python experiments/ancla_entrada/atribucion.py
python experiments/ancla_entrada/placa.py "ruta/stocks_sample_2022H2.zip"
```

`diseno.csv`, `evaluacion.csv` y `externa_resultados.csv` registran cada ejecución. Los resúmenes y los archivos de pares dan la comparación por empresa y escala. `oportunidad_diseno.csv` y `oportunidad_evaluacion.csv` separan la cota de un solo ciclo de las operaciones con conocimiento del futuro. Esas dos mediciones se hacen fuera de la estrategia. `controles.csv` conserva las dos prácticas identificadas por separado. Solo la práctica multimercado original forma parte de la entrega del curso.

El PDF acumulativo presenta este ensayo en las páginas 23–25. Para regenerarlo a partir de su edición de 22 páginas se requieren ReportLab y pypdf.

```text
python experiments/ancla_entrada/reportar.py "informe_22_paginas.pdf" "informe_25_paginas.pdf"
```

La página 26 cruza los tres modos cargados, comprar y mantener y Giro32-R en las mismas 35 rondas históricas de evaluación. `selector_maestra.csv` contiene los resultados por ronda en banda ±25 %. El cruce y el anexo se pueden regenerar desde la raíz del proyecto.

```text
python experiments/ancla_entrada/selector_maestra.py "informe_25_paginas.pdf" "informe_26_paginas.pdf"
```

Para el laboratorio, una captura completa desde el reinicio debe comenzar en el tick 0 y contener `tick,precio` (o `tick,price`), con precios decimales. Si se registró el byte devuelto por la placa, agregar `decision` en hexadecimal. Sustituya N por la cantidad efectiva de ticks. El segundo comando también verifica cada respuesta del modo SW3.

```text
python tools/verificar_ronda.py captura.csv --ticks N --comparar
python tools/verificar_ronda.py captura.csv --ticks N --comparar --variante swing30_v3
```

En macOS, los tres archivos de la simulación RTL de la imagen cargada coincidieron en 20.000 de 20.000 respuestas con su modelo. La práctica oficial cerró en 11.917, 33.794 y 36.339 para SW1, SW2 y SW3. Comprar y mantener cerró en 6.497. Quedan pendientes la prueba con la maestra física y la ejecución en Windows.
