# Estrategias intradía para la meta de 25.000

Ensayo local del 18 de noviembre de 2026. La unidad de evaluación es una ronda de 52 sesiones de un solo activo. Se busca una mediana de patrimonio de al menos 25.000 en tres de cuatro mercados. Se parte de 10.000 y se valora la cartera a la última cotización, incluido el efectivo. La simulación liquida cada orden al siguiente precio disponible, cobra 5 por ejecución y admite hasta 63 acciones por orden. La referencia «mantener» sigue la convención del curso de comprar al primer precio. Se usó macOS con NumPy y Numba.

## Reproducción

Desde la raíz de proyecto-4 ejecutar `python3 strategy/ensayo_literatura.py` con NumPy y Numba instalados. El comando genera ajuste.csv, periodos_ajuste.csv, reserva.csv y controles.csv. Se usó la implementación de cuenta independiente del proyecto para reproducir cada decisión de las cuatro finalistas. Al truncar cada ronda a la mitad se conservaron todas las decisiones anteriores al corte.

## Selección y datos

Las cuatro familias fueron ruptura del rango inicial, seguimiento de tendencia, reversión a una media y compra en retrocesos dentro de una tendencia. Se ensayaron 96 configuraciones por familia. El orden de selección priorizó la mediana de desarrollo, después el número de rondas sobre la meta y luego el peor patrimonio. Las diez rondas de desarrollo comprenden ocho intervalos históricos y las dos prácticas públicas con sus bytes originales. Estas dos prácticas sirvieron para ajustar la selección. Se informa su rendimiento como control.

La regla seleccionada destina 25 % del efectivo a la primera posición. En cada bloque de 390 ticks toma el máximo y mínimo de los primeros 15. Tras una ruptura superior de dos unidades de precio (incluida la igualdad) apunta al 100 % del patrimonio en acciones. Tras una ruptura inferior de dos unidades apunta a efectivo. Conserva el estado entre bloques. Emite las órdenes necesarias hasta alcanzar la posición objetivo. La placa solo recibe precios, por lo que el bloque aproxima una sesión y puede desfasarse en jornadas cortas o con minutos ausentes.

Se sortearon intervalos sin solapamiento dentro de cada activo, usando semilla 20261118. reserva.csv incluye diez intervalos y tres conversiones de cada uno. Las fechas de reserva y ajuste de este ensayo son disjuntas dentro de cada activo. Algunos días de 2026 se habían analizado con otras estrategias en el experimento ventanas_52. Apple, Meta y Netflix comparten fechas históricas. Los rendimientos de diferentes filas pueden, por tanto, estar correlacionados. Las medianas de AMD y Netflix son el punto medio de dos observaciones.

Los archivos ucsd contienen cierres intradía por fecha y minuto del archivo nasdaq100.zip de la Universidad de California, San Diego. Se tomaron cierres positivos de los minutos 1 a 390 en stock_data_GOOGLE. Se descartaron los archivos diarios con índices repetidos. Se usó FB para Meta. Para 2026 se combinaron los CSV de ventanas_52 con 37 sesiones de GetData Finance, entre el 2 de febrero y el 25 de marzo. Objetos Git originales de esas 37 sesiones en los repositorios de getdata-finance para cada símbolo: AAPL 3a4e3154136a7c7a14e51e8ec7fb7d6c18fc1cd2, AMD cf33363550a8000646d255f23c0d5b0d89c53750, META dbaa809f64951ca1c4639e035fd5b84e3ff11dc8. Se conservaron los minutos observados. [Archivo de UCSD](https://cseweb.ucsd.edu/~yaq007/NASDAQ100_stock_data.html)

La conversión experimental fija el primer cierre en 128 y asigna 127 unidades a una variación del 25 %, con redondeo y saturación en 1 y 255. Se repitió con 15 % y 50 %. Se desconoce la transformación de la maestra. El historial de 52 sesiones puede tener más de 20.000 ticks y no se truncó. Los dos controles oficiales tienen exactamente 20.000 ticks.

## Resultados de reserva

| Mercado | Rondas | Ancla | Swing30 | Comprar y mantener | Ruptura |
|---|---:|---:|---:|---:|---:|
| Apple | 3 | 10.491 | 10.867 | 16.547 | 11.402 |
| AMD | 2 | 24.181,5 | 22.657,5 | 17.366 | 34.460 |
| Meta | 3 | 11.507 | 8.434 | 12.959 | 10.595 |
| Netflix | 2 | 11.209 | 9.942,5 | 15.416 | 12.592 |

En la banda central, ruptura terminó las diez rondas sobre 10.000 y una sobre 25.000. La mediana agrupada fue 11.198. AMD terminó en 49.614 y 19.306. Su mediana cae a 14.896,5 con la banda del 50 %. En la segunda ventana AMD pasó 16.770 de 20.280 ticks en los límites con la banda central. Los resultados son sensibles al tratamiento de precios extremados. En los dos controles del curso, ruptura obtuvo 7.193 y 15.648, frente a 31.739 y 32.968 de Swing30.

La columna techo_una_operacion muestra cuánto habría obtenido una estrategia con conocimiento del futuro en una única compra seguida de una venta, sin comisiones, con acciones fraccionarias e inversión del 100 %. Para cada venta se usa el menor precio observado hasta esa fecha. En nueve rondas de diez este techo está por debajo de 25.000. Esto justifica evaluar señales capaces de reentrar varias veces y medir el aporte neto de cada tramo.

## Trabajos consultados

Zarattini, Barbon y Aziz (2024) analizan rupturas del rango inicial y el efecto de elegir acciones con actividad excepcional. Este ensayo adapta la señal a un único precio SPI. [Swiss Finance Institute](https://www.alexandria.unisg.ch/server/api/core/bitstreams/3c2989c4-688d-4d78-8a71-f02690990d51/content)

Gârleanu y Pedersen (2013) estudian el ajuste parcial hacia una posición objetivo en presencia de costes. Aquí se comparan exposiciones discretas y una comisión fija. [Journal of Finance, copia de los autores](https://w4.stern.nyu.edu/facdir/lpederse/papers/DynamicTrading.pdf)

Nagel (2012) estudia la reversión de corto plazo y su relación con las condiciones de liquidez. El ensayo contrasta una regla simple de reversión basada en precios. [Review of Financial Studies](https://academic.oup.com/rfs/article-abstract/25/7/2005/1602153)
