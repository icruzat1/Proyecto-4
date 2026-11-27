# Torneo: tres carteras independientes

**Decisión · 26 de noviembre de 2026.** Conservar Ancla SW1 para una elección de estrategia hoy. La FPGA maestra no se utilizó y la Go Board instalada no se programó. Se midieron siete familias de políticas elegidas antes de abrir dos paneles cronológicos. Ninguna superó la meta de **+3.000 de diferencia mediana entre los totales de tres series, al menos 60 % de victorias y cuartil inferior no menor a SW1 en ambos paneles**. Esto no permite predecir el ranking contra los compañeros. La aclaración del profesor y la interpretación de Ignacio coinciden: se registran y suman los tres patrimonios finales, reiniciando caja y acciones entre rondas. Los 2 puntos son por posición en el ranking general.

Cada tanda contiene cinco ventanas disjuntas de 52 sesiones y 20.000 cierres observados por cada una de Netflix, Apple, Tesla, AMD y Meta. No se interpolaron precios. Desarrollo, G y H no comparten sesiones dentro de cada empresa; otros estudios anteriores del equipo pudieron reutilizar fechas del mismo mercado. G abarca enero de 2023 a febrero de 2024; H contiene ventanas de 2024 a 2026. Se enumeraron 2.300 ternas sin reemplazo en cada tanda, o 1.250 al exigir tres empresas distintas. Son escenarios que comparten rondas, no ensayos independientes. Los [parámetros congelados](congelado.json) y el [protocolo](../../../experiments/torneo/protocolo.md) preceden a G/H.

| Media final por ronda; banda causal ±25 % | Ancla G | Árbol G | Ancla H | Árbol H |
|---|---:|---:|---:|---:|
| Netflix | 11.060,0 | 10.627,2 | 11.623,8 | 12.088,8 |
| Apple | 11.138,6 | 11.066,6 | 12.127,4 | 9.375,6 |
| Tesla | 14.632,6 | 15.589,2 | 19.163,4 | 12.685,4 |
| AMD | 11.162,6 | 13.712,2 | 12.834,0 | 8.310,8 |
| Meta | 13.301,0 | 10.532,4 | 12.447,8 | 8.140,2 |
| **25 rondas** | **12.258,96** | **12.305,52** | **13.639,28** | **10.120,16** |

Los puntajes medios de la suma de tres patrimonios fueron **36.776,88 (G) y 40.917,84 (H)** para Ancla; las medianas fueron 35.051,5 y 38.804. Son escenarios históricos, no estimaciones del puesto de los 19 equipos.

Ancla alcanzó alguna vez 15.610 en 9/50 ventanas y acabó sobre ese nivel en 6/50. En las otras 41 ventanas su propia curva nunca alcanzó esa cifra: cambiar únicamente el instante en que se asegura el saldo no podría haberlo conseguido. La comisión de SW1 fue 30 y 55 de mediana; al volver a ejecutar todas las decisiones con comisión cero la mejora mediana fue 31 y 50. La diferencia mediana de las ternas del árbol respecto de SW1 fue −276 en G y −9.312,5 en H. Caja protegida obtuvo +3.266 y −4.907 respectivamente. [G](G_ternas.csv) · [H](H_ternas.csv) · [diferencia entre pico y cierre](atribucion_resumen.csv).

**Diagnóstico exploratorio posterior.** En la escala principal 841/1.000 de los veinte mayores cambios absolutos de cada ronda ocurrieron en la primera observación de una sesión. Una señal que solo ve precios y aprende la fase de sus movimientos captó 2.138/2.550 aperturas observadas concentrando la exposición en el 4,74 % de los ticks. La estrategia no conoce horas, mercados ni días. Captar el horario no predice la dirección: ni añadir inventario antes del salto ni elegir el signo con el modelo calibrado en el desarrollo superó a SW1 de manera consistente. [Salto por ventana](saltos_rondas.csv) · [Regla con pronóstico](puente_resumen.csv). Esta familia es exploratoria; G/H ya se conocían al plantearla y no se seleccionó para hardware.

**Margen disponible.** Con el mejor movimiento retrospectivo de un único lote de hasta 63 acciones, los patrimonios medianos eran 17.487 (G) y 17.172 (H); con hasta tres operaciones completas, 22.633 y 21.625. Si se renuncia a 390 ticks al entrar y otros 390 al salir, el resultado mediano del lote baja a 13.329 y 13.392. Son diagnósticos con conocimiento del futuro, no estrategias desplegables. [Resultados](amplitud_sin_extremos.csv). Esperar que ocho ticks confirmen una continuación después de un salto real tampoco fue estable: −1.284 y +531 por terna. [Prueba de continuación y giro](despues_del_salto_resumen.csv).

**Verificación.** Un contador independiente reprodujo el patrimonio y cada operación de las siete seleccionadas en los 14.000.000 de pasos de G y H en ambas escalas. Tras congelar se añadió una comprobación explícita para rechazar la venta si ni con su producto se cubre la comisión en la familia Seguro. La fuente inicial sigue archivada, y el archivo de selección y la tabla íntegra de ajuste quedaron idénticos byte por byte. [Auditoría](auditoria.json).

**Fotografías.** El benchmark oficial y los datos legibles dan aperturas únicas de Apple 112, Tesla 212 y Meta 165. La curva de precio se leyó en 33 puntos aproximados por foto: se buscaron ventanas en el mes indicado con los 17 pares, y se contrastó con los 16 impares. Los valores de correlación de estos últimos fueron 0,978, 0,979 y 0,987. Son puntos vecinos correlacionados; identifican una forma similar, no el minuto exacto ni la escala. La lectura de Meta concuerda con el control técnico documental; el equipo no jugó Tesla ni Meta. En la reconstrucción adicional de Apple compatible con 112 y 115, el candidato seleccionado únicamente por el corte del día 50 dio 10.034 frente a 9.772, y después 11.529 frente a 11.275. El modelo no reproduce los bytes físicos. [Contraste](contraste_fotos.csv) · [Calibración](calibracion_apple.json) · [sensibilidad de conversión](sensibilidad_escalas.csv). El preprocesado 100–255 usando extremos de la serie completa solo se usa como análisis de sensibilidad del generador, nunca como insumo de futuro del trader.

**Cuenta local.** El código de la placa usa un reset de encendido. El anuncio confirma el reinicio de la cartera externa, pero no si se corta la alimentación a la esclava. Una versión independiente de Ancla termina con orden neutra y reinicia su estado tras 20.000 precios. Valida localmente este caso sin acceder a la maestra, con un único programa y sin decidir por empresa, velocidad o serie. Si cada conexión reinicia la placa, no modifica el resultado; solo corresponde a corridas de exactamente 20.000 precios por ronda. [Código, binario y registro técnico](reinicio20k/) · [contrafactual si solo se reinicia la maestra](continuidad.json). El selector físico no se modificó. [Las tres cadencias reales en orden](reinicio20k/tres_velocidades.json) reprodujeron cada byte y cada cartera en 60.000 ticks de una sola ejecución: 11.917 + 10.605 + 14.141 = 36.663. Como incluye la práctica, es un resultado técnico. La latencia máxima por serie fue de 421, 234 y 445 ciclos; en la última había 2.262 disponibles.

**Reproducir desde la raíz de proyecto-4, en el entorno Python del proyecto** (macOS ejecutado; para Windows usar `py -3` en lugar de `python`). Las rondas y los manifiestos numéricos ya están en este repositorio. Para rehacer los diagnósticos de hora y apertura contra las fuentes originales, los programas requieren cuatro Parquet con las huellas de [procedencia](G/procedencia.json); no descargan ni ejecutan código externo.

```sh
python experiments/torneo/torneo.py G
python experiments/torneo/torneo.py H
python experiments/torneo/auditoria.py
python experiments/torneo/atribucion.py
python experiments/torneo/reinicio_hw.py
python experiments/torneo/tres_velocidades.py
```

Para reconstruir la selección desde los 25 casos de desarrollo correr, en orden, `seleccion.py`, `aprender.py`, `posicion.py`, `seguro.py` y `torneo.py congelar`, todos en `experiments/torneo/`. Se necesitan NumPy, Numba, pandas, PyArrow y scikit-learn instalados, además de la cadena de herramientas de la placa para verificar RTL. Los binarios son para simulación o revisión; ningún comando de este bloque programa el dispositivo.
