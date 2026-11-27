# ¿Mejoraron Swing30 v2 y v3 en los cuatro mercados?

Se ejecutaron las tres estrategias del proyecto sin ajustar sus parámetros, en las mismas 60 ventanas etiquetadas del estudio de 23.000. Las 180 corridas usan el mismo capital inicial de 10.000, cero acciones, comisión 5 por orden ejecutada, hasta 63 acciones por orden y ejecución al precio siguiente. Al cierre se valoriza cualquier posición abierta. El conjunto comprende 15 ventanas por activo, de 20.000 observaciones en 52 sesiones. Los primeros y últimos días de sesión del conjunto fueron el 4 de enero de 2018 y el 15 de diciembre de 2025.

| Medida | Swing30 original | Swing30 v2 | Swing30 v3 |
|---|---:|---:|---:|
| Apple, patrimonio mediano | 9.937 | 9.519 | 9.519 |
| AMD, patrimonio mediano | 9.116 | 9.607 | 9.902 |
| Meta, patrimonio mediano | 10.036 | 9.810 | 9.810 |
| Netflix, patrimonio mediano | 11.050 | 9.804 | 9.804 |
| Mediana de las 60 carteras finales | 10.144 | 9.804 | 9.807 |
| Rondas con cierre de al menos 23.000 | 1 / 60 | 1 / 60 | 2 / 60 |
| Rondas con pérdida sobre los 10.000 iniciales | 29 / 60 | 33 / 60 | 32 / 60 |
| Mediana de la caída máxima de cada ronda | 32,80 % | 27,15 % | 26,72 % |
| Control separado en la práctica del curso | 31.739 | 33.794 | 36.339 |

En comparación emparejada, la v3 terminó mejor que la v2 en cuatro fechas, igual en 50 y peor en seis. La mediana de las 60 diferencias fue cero. Las medianas de los dos grupos completos difirieron en tres unidades. Al comparar v3 contra el original, hubo 31 cierres mejores, tres empates y 26 peores. El orden de los cierres individuales puede cambiar entre versiones, por eso la mediana de las diferencias responde a una pregunta distinta de la diferencia de medianas.

El acierto común a las tres versiones fue la ronda de Apple que comenzó el 9 de junio de 2022. El nuevo acierto de v3 fue la ronda de Meta que comenzó el 16 de marzo de 2022, con 30.194 frente a 22.623 de v2. Los bloques de Meta iniciados el 30 de diciembre de 2021 y el 16 de marzo de 2022 comparten parte de su calendario con la práctica de Meta identificada en el análisis anterior. Al retirar ambos, las tres versiones alcanzaron 23.000 en una de 58 rondas y conservaron sus medianas totales de 10.144, 9.804 y 9.807. Este control usa las fechas del manifiesto. Los archivos de precios utilizados fueron los 60 históricos guardados en el proyecto y, para el control separado, el `tb/practica.csv` original del curso.

## Reproducción

Desde la raíz de `proyecto-4`, en el entorno Python de los estudios históricos, se ejecutan estos comandos. Se probó en macOS. El segundo requiere OSS CAD Suite. La verificación con la FPGA maestra física sigue pendiente.

```sh
python3 tools/medir_swing_por_mercado.py
python3 tools/medir_swing_por_mercado.py --rtl
```

Cada ejecución genera los archivos de resultados en `build/swing_60_mercados/`. Las tablas de esta medición se conservan junto con este documento. Los históricos están en `evidence/competition/feedback_23k/insumos_nuevos.npz`. Su manifiesto `bloques_nuevos.csv` identifica el activo, rango de sesiones, desplazamiento y hash de los precios por ronda. Se coteja cada huella y se comprueba que las ventanas de una misma acción tengan fechas disjuntas. Varias acciones pueden compartir fechas. Se aplica la conversión central original, redondeando `128 + 508 × (precio / precio_inicial − 1)` y limitando el resultado al intervalo 1–255. El experimento no estima la escala de una serie desconocida de la maestra.

Los 60 cierres, comisiones y caídas máximas del Swing30 original coincidieron con los resultados archivados antes de la prueba. La contabilidad se reconstruyó a partir de las órdenes de cada una de las 180 corridas. Como verificación adicional se simuló el RTL en la primera ronda cronológica de cada empresa y en las dos rondas que alcanzaron la meta con alguna versión. Se cotejaron los 20.000 precios, las órdenes y la cartera de cada caso con el modelo, incluidos los dos aciertos de v3.

## Registros

- [Por empresa y versión](por_mercado.csv) contiene medianas, aciertos, pérdidas, extremos y caídas de patrimonio.
- [Una fila por ronda](rondas_comparadas.csv) muestra los tres cierres y la diferencia v3 menos v2 para las 60 fechas.
- [Comparación emparejada](comparacion_pareada.csv) cuenta las rondas mejores, iguales y peores para cada par de versiones.
- [Datos de las 180 simulaciones](rondas.csv) contiene órdenes ejecutadas, comisiones, tenencia final y huellas de precios y decisiones.
- [Sensibilidad a las fechas de Meta](sin_solapamiento_meta.csv) muestra las 58 rondas restantes. [Práctica del curso](control_practica.csv) recoge sus tres cierres aparte.
- [Cotejo del firmware](comprobacion_rtl.csv) detalla los 18 ensayos del procesador. [Huellas del ensayo](auditoria.json) identifica las fuentes, los modelos y los programas.
