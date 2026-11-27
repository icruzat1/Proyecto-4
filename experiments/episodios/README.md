# Reproducir los ensayos históricos del 26 de noviembre

El punto de comparación es el programa Ancla de SW1. En cada ronda, la cuenta comienza con $10.000 y cero acciones. Una orden se ejecuta al precio siguiente, con un máximo de 63 acciones por orden y $5 por orden ejecutada. El puntaje de una terna es la suma de sus tres patrimonios finales. Los porcentajes de victorias de este estudio miden las veces que una regla supera a SW1 en las mismas tres rondas. El ranking de la competencia depende de los otros equipos.

## Repetir las evaluaciones

Desde la carpeta `proyecto-4`, abre una terminal de VS Code con un entorno Python que tenga NumPy, Numba, pandas, pyarrow y scikit-learn. En macOS se usaron NumPy 2.3.5, Numba 0.62.1, pandas 2.3.3, pyarrow 21.0.0 y scikit-learn 1.7.2. Los comandos usan rutas relativas y se verificaron en macOS. Quedan pendientes la ejecución en Windows y la prueba física de las alternativas.

Los precios de las ventanas ya están en `evidence/competition/episodios`. Los programas comprueban sus huellas y usan los parámetros que quedaron registrados en `congelacion.json` y `asignacion_congelada.json`. Para repetir la comparación con esos parámetros se puede usar esta secuencia sin descargar archivos.

```text
python experiments/episodios/diagnostico.py
python experiments/episodios/evaluar.py N
python experiments/episodios/evaluar.py O
python experiments/episodios/efecto.py
python experiments/episodios/asignacion.py P
python experiments/episodios/asignacion.py Q
python experiments/episodios/exposicion.py
```

Para reproducir también la elección de parámetros, `python experiments/episodios/evaluar.py desarrollo` utiliza la tanda D. `python experiments/episodios/asignacion.py desarrollo` utiliza `desarrollo_movil.npz`. Ambos escriben sus resultados en la carpeta de evidencia, incluidos los parámetros elegidos. Los protocolos originales se encuentran junto a este archivo.

## Leer los resultados

| Archivo en `evidence/competition/episodios` | Qué permite comprobar |
| --- | --- |
| `{N,O}_empresas.csv` y `asignacion_{P,Q}_empresas.csv` | Patrimonio medio de las cinco rondas de cada empresa y de las 25 rondas de cada tanda |
| Archivos con sufijos `_rondas.csv` y `_ternas.csv` | Patrimonio por ventana y comparación pareada de cada estrategia con SW1 para las combinaciones de tres rondas |
| `efecto_resumen.csv` | Aporte de rebalancear frente a invertir la mitad solo al inicio |
| `fechas_referencia_resumen.csv` | Efectos de mover las fechas y de cambiar el cierre en dólares utilizado para convertir los precios a bytes |
| `solapamiento_sesiones.csv` y `sensibilidad_asignacion.csv` | Sesiones compartidas entre sorteos y sensibilidad al precio inicial y a la escala |
| `apple_reconstruida.csv` y `verificacion.json` | Reconstrucciones de Apple y comprobación funcional del simulador con la práctica entregada |
| `apple_tramos_ancla.csv`, `exposicion_rondas.csv` y `exposicion_resumen.csv` | Comisiones, tenencia y ganancia por tramo en Apple. Inventario de SW1 durante los mayores movimientos de cada ventana y antes de bloques fijos de 390 cambios |

Cada tanda contiene cinco intervalos sin solapamiento interno por empresa, de 52 sesiones y 20.000 cierres de minuto observados. Se evalúan exclusivamente Netflix, Apple, Tesla, AMD y Meta. La formación D cubre enero de 2022 a enero de 2023. Las tandas N y P comparten la época posterior hasta el 1 de febrero de 2024. O y Q comparten la época que comienza el 2 de febrero de 2024. La última fecha disponible depende de la fuente y de la empresa. La repetición con otra semilla puede volver a usar sesiones. La escala principal usa `clip(redondear(128 + 508 × (precio / cierre_previo − 1)), 1, 255)`. La segunda reemplaza 508 por 254. El cierre previo se conoce antes de arrancar la ventana. Ambas conversiones representan hipótesis sobre los bytes que emite la maestra.

## Reproducir a partir de los precios en dólares

Cada subcarpeta `N`, `O`, `P` o `Q` conserva `sorteo25.csv` con fechas y huellas por ventana, `sorteo25.npz` con las series en bytes y `procedencia.json` con el origen, tamaño, esquema y SHA-256 de los cuatro Parquet. Las semillas de N, O, P y Q son, respectivamente, `2026112661`, `2026112662`, `2026112663` y `2026112664`.

`experiments/alternativas_52/datos_reserva.py` recibe `--panel`, `--tesla`, `--amd`, `--meta`, `--desde`, `--semilla` y `--destino`. En la primera época se añade `--hasta 2024-02-01`. Para rehacer el análisis de sesiones, escalas y fechas, `desarrollo_movil.py`, `sensibilidad.py`, `cierre_sesion.py` y `fechas.py` reciben las mismas cuatro rutas de precios. `controles.py` recibe únicamente `--panel`. Los nombres de archivo de referencia son `panel.parquet`, `TSLA.parquet`, `hf_AMD.parquet` y `hf_META.parquet`.

Para repetir en Verilator la ronda reconstruida de Apple con la imagen de cuatro estrategias y Ancla en SW1, se usa `python tools/project.py sim --variant selector4_display --switches 1 --period-ns 100000 --engine verilator --ticks 20000 --series evidence/rtl/selector4_display/apple_reconstruida_100us/precios.csv --tag apple_100us`. Se necesita la instalación de OSS CAD Suite que se utiliza en el proyecto. En `evidence/rtl/selector4_display/apple_reconstruida_100us` están la serie exacta, la latencia y la cartera por tick, las órdenes y el registro del banco. El archivo de entrada durante el ensayo aislado se llamaba `tb/apple_reconstruida.csv`. Su SHA-256 en `summary.json` corresponde a `precios.csv`.

El anexo del informe se puede volver a generar con `python experiments/episodios/informe.py build/torneo/Comparacion_Ancla_Swing_Practicas_final.pdf build/episodios/Comparacion_Ancla_Swing_Practicas_final.pdf`. El programa exige la versión original de 61 páginas, añade once páginas y comprueba el contenido de todas las páginas previas. Para esta etapa requiere `pypdf` y `reportlab`.
