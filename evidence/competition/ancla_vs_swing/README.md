# Elección de estrategia según el enunciado

La candidata elegida para la primera prueba con la maestra es **Ancla**, con **Swing30 v3 como respaldo**. Esta elección utiliza la frecuencia con que cada versión superó la referencia de comprar y mantener, su resultado frente a las otras versiones en las mismas fechas, sus pérdidas y su respuesta dentro del plazo. La posición contra otros grupos solo se conocerá en la competencia. El enunciado no indica cómo se agregan matemáticamente los resultados de las tres rondas.

## Criterio del curso

El [enunciado](https://chatgpt.com/library?file_id=libfile_fde3_f-e6b073fafb108191b7d327e055e6041c_da192ca8c21881918569c8dedc38c031&account_id=personal) exige el mismo programa en tres series ocultas. El patrimonio final se evalúa frente a comprar y mantener y la posición de los grupos. Para el informe solicita también comparar con no operar, con patrimonio final, número de órdenes, comisiones y caída máxima desde un pico. La parte financiera de la competencia vale dos puntos de seis. El algoritmo y sus referencias valen uno, la implementación y sus métricas 0,8, el co-diseño 1,2 y la defensa uno.

La meta de 23.000 usada en ensayos anteriores es un objetivo de trabajo. Se conserva como métrica complementaria. Las fechas de entrega del documento original fueron modificadas a 27 de noviembre por la información entregada por Ignacio.

## Mismo archivo de práctica

Valores en la práctica original tb/practica.csv, con 20.000 ticks y capital inicial de 10.000. Las órdenes de las estrategias se ejecutan al precio siguiente. El testbench publicado calcula comprar y mantener con una compra inicial virtual, una comisión de 5 y tantas acciones como permite la caja inicial. En esta práctica, ese cálculo adquiere 66 acciones a 151. Se conserva también una comparación SPI causal por lotes, que compra como máximo 63 por orden y paga comisión por cada ejecución.

| Estrategia | Patrimonio final | Órdenes | Comisiones | Caída máxima desde un pico |
|---|---:|---:|---:|---:|
| No operar | 10.000 | 0 | 0 | 0 % |
| Comprar y mantener del testbench | 6.497 | 1 | 5 | 61,96 % |
| Comprar y mantener causal por SPI | 6.687 | 2 | 10 | 61,04 % |
| Ancla | 11.917 | 25 | 125 | 47,53 % |
| Swing30 original | 31.739 | 96 | 480 | 30,47 % |
| Swing30 v2 | 33.794 | 104 | 520 | 26,27 % |
| Swing30 v3 | 36.339 | 112 | 560 | 24,51 % |

Swing30 v3 tuvo mejor resultado en esta práctica conocida. El programa v3 se ajustó con parte de esa trayectoria. Las cuatro estrategias superaron la referencia del banco en esa muestra.

## 60 históricos por empresa

Se compararon 15 ventanas etiquetadas de Apple, AMD, Meta y Netflix. Son 20.000 precios por ronda, tomados de los insumos históricos ya guardados. Los cierres se escalan con round(128 + 508 * (precio / precio_inicial - 1)) y se limitan a 1–255. Las ventanas de cada activo no se solapan entre sí. Se aplicó la misma conversión a todas las estrategias. No se conoce la transformación de las rondas de la maestra y las fechas entre empresas pueden coincidir.

| Medida | Ancla | Swing30 v3 |
|---|---:|---:|
| Patrimonio mediano | 11.447,5 | 9.807 |
| Superan comprar y mantener del testbench | 37 / 60 | 32 / 60 |
| Rondas con cierre bajo 10.000 | 18 / 60 | 32 / 60 |
| Mediana de la caída máxima por ronda | 34,15 % | 26,72 % |
| Rondas con al menos 23.000 | 6 / 60 | 2 / 60 |

Comparando cada fecha, Ancla terminó por encima de v3 en 40 y por debajo en 20. Al excluir las dos ventanas de Meta que comparten fechas con una práctica identificada en un estudio anterior, Ancla terminó por encima en 39 de 58 y superó a la referencia del banco en 35 de 58. El cálculo para este informe no usó el archivo de práctica de Meta.

## 26 fechas reservadas del estudio previo

Las fechas reservadas contienen dos rondas de Apple, doce de AMD y doce de Meta. No hay una ventana reservada adicional de Netflix. Ninguna se solapa con las 60 ventanas del mismo activo. Ya fueron utilizadas en el estudio previo, por lo que la comparación de Ancla contra v3 es una medición adicional con datos conocidos del proyecto.

| Medida | Ancla | Swing30 v3 |
|---|---:|---:|
| Patrimonio mediano | 11.490 | 10.890,5 |
| Superan comprar y mantener del testbench | 9 / 26 | 10 / 26 |
| Rondas con cierre bajo 10.000 | 6 / 26 | 11 / 26 |
| Mediana de la caída máxima por ronda | 25,82 % | 22,65 % |

Ancla terminó por encima de v3 en 16 de estas 26 rondas. Swing v3 superó la referencia una vez más. Ambas quedaron por debajo del benchmark en la mayoría de esta muestra. La elección tiene incertidumbre y las muestras no estiman la frecuencia real de los mercados ocultos.

## Verificación y tiempos

Se cotejaron las 20.000 decisiones, la cartera y el patrimonio de Ancla entre el RTL y la referencia en la práctica y en la primera fecha histórica de cada empresa. Pasaron los cinco controles del banco en las cinco corridas. Con los primeros 288 precios de la práctica se probaron los tres períodos de la pauta, 10 ms, 1 ms y 0,1 ms. Las órdenes y carteras coincidieron. La peor latencia de Ancla en la ronda completa de práctica fue 413 ciclos, frente a 2.262 disponibles en el banco para la ronda más rápida. Son cifras de simulación, con reloj de 25 MHz.

La imagen de competencia de Ancla usa 893 LUT4, 12 BRAM y 1.070 de 1.280 celdas lógicas, con frecuencia máxima estimada de 43,98 MHz. La imagen seleccionada se generó antes de este análisis y su firmware no cambió. El 17 de noviembre se cargó y verificó en la Go Board una imagen previa de autoprueba, seguida de la imagen de competencia de Ancla. La comunicación y el patrimonio ante la maestra física siguen pendientes.

Se preparó otra autoprueba de Ancla con los ticks 4.672 a 4.959 de practica.csv. Reproduce cuatro compras, tres ventas y patrimonio 12.872 en 288 precios desde un reinicio. La simulación de pines obtuvo 288/288 respuestas coincidentes con la imagen de competencia y D2 encendido en la autoprueba. Se puede cargar en el Mac con:

    python3 tools/diagnostico_flash_mac.py --prueba-ancla-practica
    python3 tools/diagnostico_flash_mac.py --program-ancla

La primera imagen incorpora el vector para autoprueba. La segunda recibe los precios de la maestra por SPI y es la destinada a la competencia. Registrar el resultado físico, comprobar el reinicio antes de cada ronda y conservar el mismo firmware. Los archivos e instrucciones se pueden volver a generar así:

    python3 tools/comparar_ancla_swing.py --rtl
    python3 tools/build_swing_selftest.py --variant ancla --practica-ancla

La comparación financiera se ejecutó en macOS con Python, NumPy y los insumos ya guardados en el repositorio. La opción --rtl requiere OSS CAD Suite. La ejecución en Windows no fue comprobada.

## Pendientes para la entrega de co-diseño

El enunciado solicita dos alternativas de hardware comparadas con la versión solo software usando el algoritmo elegido, métricas por tick y Amdahl y roofline. Los resultados existentes de baseline, shift y window se generaron para la estrategia de reversión anterior. Deben medirse versiones equivalentes para Ancla para respaldar esa comparación específica. Su firmware actual está en sw/trade_ancla.s y se ensambla con --variant ancla; el enunciado pide identificar la implementación de entrega en trade.s. La elección de estrategia no completa automáticamente esos apartados.

## Evidencia

[Resultados por ronda](rondas.csv) · [Resumen y referencias](resumen.csv) · [Ancla frente a las tres versiones Swing](ancla_frente_a_swing.csv) · [Verificación RTL](comprobacion_ancla_rtl.csv) · [Tres períodos](periodos.csv) · [Huellas y auditoría](auditoria.json).
