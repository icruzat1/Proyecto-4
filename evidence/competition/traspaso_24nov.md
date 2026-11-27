# Traspaso de contexto: conversaciones de Trader

Este apunte reúne el trabajo de las conversaciones del Proyecto 4 para
continuar en la línea de «Comparar arquitecturas FPGA». El usuario indicó que
su instrucción más reciente amplía el desarrollo a **Apple, AMD, Meta, Netflix
y Tesla, entre 2022 y 2026**, con inicio aleatorio, **52 días de mercado y
20.000 ticks**. La práctica no será el mercado de evaluación de la competencia;
es una referencia y sigue siendo útil para comprobar que el assembly y su
modelo toman las mismas decisiones. El objetivo acordado es mejorar el
patrimonio y buscar que la mayoría de las rondas supere 23.000, evaluando
también riesgo y pérdidas.

Ignacio quiere explorar una Ancla más conservadora, reducir las líneas activas
que no muestren futuro y seguir mejorando las prometedoras. Conservar los
archivos y resultados históricos necesarios para reproducción; no asumir que
una prueba favorable de la práctica decide la estrategia final. Las
instrucciones antiguas que restringen las mediciones solo a la práctica deben
leerse considerando esta ampliación posterior de activos y fechas.

## Estado de la placa

La Go Board quedó grabada y verificada con un selector: **SW1 Ancla (A), SW2
Swing v2 (S2), SW3 Swing v3 (S3)**. Ignacio confirmó los displays. Las v2.1,
v3.1 y Giro32-R son experimentales y no están en ese selector. La conexión
física con la maestra sigue pendiente. Confirmar el uso de pulsadores bajo el
reglamento y no reemplazar la imagen física sin una razón documentada.

## Aporte de la conversación que se cierra

La comparación detallada de AMD está en
`evidence/competition/amd_2022_enero/README.md`, con precios, rondas,
normalizaciones, hashes y auditorías en esa misma carpeta. El ejemplo parte
el 3 de enero de 2022 a las 09:30 de Nueva York y termina el 17 de marzo a las
11:19: 20.000 cierres de barras de un minuto y 52 sesiones. No está demostrado
que sea la ronda exacta de la maestra. Ignacio comunicó que Ancla obtuvo 10.017
en una prueba anterior; no se conocen su minuto inicial ni su escala, por lo
que no se debe ajustar una conversión para forzar esa cifra.

En el ejemplo, con dólares redondeados a bytes, Ancla cerró en 8.303, v2 y v3
en 10.053, y v2.1 y v3.1 en 10.000 sin operar. Se probaron 40 inicios muy
solapados del mismo episodio y varias conversiones; los resultados dependen
mucho de la escala y no son 40 mercados independientes ni una probabilidad de
competencia. La banda de 25 % saturó valores y no debe considerarse evidencia
fiable para elegir la versión. La escala real de la maestra sigue pendiente.
El emulador contrastó assembly y modelo en 20.000 ticks para las cinco
estrategias bajo dos escalas; no fue una prueba física ni RTL de esta serie.

El evaluador `tools/evaluar_ventanas_20000.py` selecciona exclusivamente
ventanas continuas que completan 20.000 ticks, sin envolver o rellenar. La
práctica original solo permite un inicio completo; eso no impide usar los
históricos de los cinco activos y fechas que Ignacio autorizó después.

## Documentos y pendientes

El informe acumulativo es
[Comparación de estrategias](https://chatgpt.com/library?file_id=libfile_fde3_f-720cb6652ff88191adfd72a27c8126c4_da192ca8c21881918569c8dedc38c031&account_id=personal).
La versión leída para este traspaso incluye 18 páginas, con AMD en las dos
últimas; podría ampliarse posteriormente. El CSV detallado del ejemplo AMD
está en `evidence/competition/amd_2022_enero/precios_AMD_3ene2022_20000_ticks.csv`.

La línea Giro32-R está documentada en
`evidence/competition/giro32_mejora/README.md`. Su reserva de 31 rondas
incluye activos y fechas fuera del alcance 2022–2026 de los cinco mercados y
por eso no debe tratarse como validación del universo recién definido. La
recomendación de estrategia competitiva sigue abierta. Priorizar comparaciones
pareadas y una reserva realmente separada de las fechas usadas para diseñar y
ajustar reglas. Mantener los resultados de la práctica, las simulaciones y la
maestra física claramente separados.

Al cerrar cada reporte, actualizar el mismo PDF acumulativo preservando lo que
hayan incorporado ambas líneas. Ambos chats han trabajado en el mismo
directorio, por lo que conviene comprobar las versiones actuales antes de
sobrescribir archivos. El repositorio debe permanecer privado y usar la cuenta
GitHub `icruzat1` según los acuerdos del proyecto.
