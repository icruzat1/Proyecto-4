# Mediana de 18.000 por mercado

Simulación local del 18 de noviembre de 2026. La meta es que una misma política alcance 18.000 de mediana en cada uno de los cuatro mercados. El patrimonio inicial es 10.000. Los libros de órdenes usan el byte de decisión, el tick siguiente para ejecutar, una comisión de 5 por ejecución y hasta 63 acciones por orden. Todo patrimonio final cuenta las acciones al último precio.

## Muestreo y selección

Cada una de las seis series históricas aportó tres intervalos sorteados de 52 sesiones disjuntas. Se eligió también un desplazamiento al interior de la primera sesión que conserva la última. Todas las rondas contienen exactamente 20.000 ticks. El primer intervalo de cada serie fue de ajuste y los dos posteriores fueron de reserva. Hay dos series de Apple y de Meta, y una de AMD y de Netflix. La reserva tiene cuatro, cuatro, dos y dos observaciones respectivamente. Las dos prácticas conocidas forman un quinto grupo de ajuste. Los parámetros se ordenaron primero por grupos con mediana de al menos 18.000, luego por menor mediana y por mediana entre grupos. Las configuraciones se fijaron dentro de cada familia antes de medirlas en reserva. Las comparaciones entre familias son exploratorias. Parte de los historiales se ha empleado en otros ensayos. Las doce fechas del PDF se incluyen como diagnóstico adicional y pueden solaparse con las del ensayo.

La banda central emplea la conversión de 25 % del proyecto. Las bandas 15 % y 50 % se aplicaron a las mismas fechas. Para las prácticas se usan los bytes originales. El ensayo de ventanas móviles mide el signo del retorno histórico sin conversión, tomando las 20.000 cotizaciones centrales por cada fecha de inicio disponible. Estas ventanas consecutivas comparten casi toda la trayectoria.

## Archivos

- resultados.csv contiene Ancla, comprar y mantener, compras en retrocesos, seguimiento de máximos con salida tras una caída y la regla que combina tendencia con distancia a una media.
- patron.csv contiene la regla que aprende durante la ronda el retorno posterior a la ejecución según el sentido del último cambio, su antigüedad y la tendencia reciente. Las observaciones entran en la tabla únicamente cuando ya se conoce el precio final del ejemplo.
- inventario.csv contiene los ajustes parciales de posición según el lugar que ocupa el precio entre un máximo y un mínimo recientes.
- reentrada.csv contiene la compra tras un rebote o una ruptura del precio de la última salida, con venta tras un retroceso.
- lote_swing.csv muestra Swing30 con distintas asignaciones iniciales y una asignación que utiliza la actividad de los primeros 512 ticks. Las órdenes de compra del lote y las órdenes de Swing30 se ejecutan en una sola cuenta. La regla conserva un número de acciones, sin rebalancear el lote pasivo.
- mixta_anterior.csv reproduce la variante mixta anterior como referencia adicional.
- swing_sensible.csv mide el efecto de amplificar las variaciones para generar la señal de Swing30. Todas las compras y ventas se liquidan al precio recibido originalmente.
- oportunidades.csv calcula el límite teórico con conocimiento del futuro, sin comisiones y con acciones fraccionarias. ventanas_moviles.csv incluye las 756 ventanas históricas disponibles para comparar el signo del movimiento.

## Reproducción

Desde proyecto-4 con NumPy, Numba, scikit-learn y threadpoolctl, ejecutar con Python los scripts de strategy llamados sesgo_mediana.py, patron_mediana.py, inventario_mediana.py, reentrada_mediana.py, lote_y_swing.py, swing_sensible.py, comparar_mixta_mediana.py y oportunidades_mediana.py. Los scripts y los archivos de parámetros identifican la configuración de cada finalista. Se verificaron en macOS la reconstrucción del patrimonio a partir de órdenes y la causalidad de las nuevas señales mediante cortes de trayectoria. La validación física de estas variantes queda pendiente.
