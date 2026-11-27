# Contraste de la revisión externa · 23 noviembre 2026

Ensayo en software en macOS. Python 3.13, NumPy, Numba, pandas, pyarrow y python-dateutil. No se cambió firmware. Los SHA de las políticas H1 y R1/R2 son anteriores a su evaluación en nuevos gráficos. La referencia con sus dos interruptores opcionales reproduce los saldos y las órdenes originales. El fichero de entrada comprimido contiene solo los 60 tramos usados, no los archivos externos completos.

Desde proyecto-4, con los insumos guardados, ejecutar:

    python strategy/evaluar_feedback23.py
    python strategy/contraste_feedback23.py
    python strategy/testigo_retrospectivo23.py

Si se reconstruyen los insumos, descargar en una carpeta temporal los Parquet de las URL https://raw.githubusercontent.com/{repo}/{revision}/{ruta} de fuentes.json (cada fila: repositorio, commit, ruta, tamaño, SHA de blob, nombre local). Para el suplemento usar https://huggingface.co/datasets/{repo}/resolve/{revision}/{path}, guardar como hf_AMD.parquet y hf_META.parquet; hashes en fuentes_suplemento.json. Ejecutar antes de las tres órdenes anteriores:

    python strategy/fuentes_feedback23.py RUTA_A_PARQUETS
    python strategy/suplemento_feedback23.py RUTA_A_PARQUETS

Las cotizaciones se filtran a sesión regular de Nueva York, incluidos cierres abreviados; días faltantes interrumpen segmentos y minutos faltantes no se interpolan. Se retiraron 0 o cotizaciones sin operaciones de los archivos que lo requerían. La política de muestreo solo depende del calendario y la cobertura. La segunda fuente añade 5 AMD y 12 META a las primeras 43 fechas, sin sustituirlas ni solaparlas dentro de cada acción. Su mediana de cociente con la fuente alternativa en minutos en común fue 1 en los dos activos (verificacion_fuentes.csv). El calendario cubre el duelo nacional de diciembre de 2018 y enero de 2025.

Se truncan las entradas y se contrastan las cuentas de referencia para comprobar causalidad y contabilidad. Las pruebas conocidas se conservan separadas de las fechas nuevas y de los remuestreos. El testigo retrospectivo mira precios futuros de forma deliberada y se verifica con la contabilidad del curso para demostrar existencia, no predictibilidad. Un intervalo de Wilson agrupado supone independencia que pueden romper las fechas compartidas entre acciones. No hay medición FPGA física de H1 ni de R1/R2.
