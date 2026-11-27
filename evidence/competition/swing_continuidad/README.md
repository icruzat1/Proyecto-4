# Entrada de continuidad para Swing30

La candidata conserva la entrada por rebote, las ventas y el tamaño de orden de Swing30. Cuando está sin acciones y el mercado está clasificado como tranquilo, permite comprar si el precio supera en al menos dos unidades el de hace 4.096 ticks y en al menos una unidad el de hace 2.048 ticks. Conserva la pausa tras vender y la protección ante saltos. La decisión se envía en el tick actual y se ejecuta al precio del siguiente.

## Resultados en simulación

| Mercado | Ventanas móviles | Swing30 | Continuidad | Swing30 en reserva | Continuidad en reserva |
|---|---:|---:|---:|---:|---:|
| Apple | 252 | 10.736 | 12.001,5 | 13.449 | 12.297,5 |
| AMD | 113 | 13.606 | 14.907 | 20.888 | 20.849 |
| Meta | 252 | 10.429,5 | 12.028 | 13.193,5 | 13.837 |
| Netflix | 139 | 10.884 | 13.110 | 14.407,5 | 13.466,5 |

Las cifras son medianas de patrimonio final. Cada ventana tiene 20.000 ticks consecutivos y comprende 52 sesiones. El barrido incluye todas las fechas de inicio disponibles y sus ventanas se solapan. El conjunto de reserva tiene cuatro rondas de Apple, dos de AMD, cuatro de Meta y dos de Netflix, disjuntas dentro de cada serie y posteriores a su respectivo tramo de ajuste. Ya se conocían los resultados de Swing30 en esas fechas. Los históricos se convirtieron a precios de 1 a 255 con la banda experimental del 25 %. Las bandas 15 % y 50 % para la reserva se conservan en rondas.csv.

En el barrido, los cierres de al menos 18.000 pasan de 81 a 90 y los cierres bajo 10.000 de 245 a 158. En reserva, ambas alcanzan 18.000 en dos rondas. La mediana conjunta pasa de 14.617,5 a 14.706 y el peor cierre pasa de 9.855 a 8.769. En las dos prácticas del curso, utilizadas como control de selección, la candidata termina en 29.010 y 32.321 frente a 31.739 y 32.968 de Swing30.

## Método

La referencia acelerada se cotejó orden por orden con el modelo de Swing30 en las seis series de ajuste, las doce de reserva y las dos prácticas. Las variantes se comprobaron con reproducción del patrimonio a partir de las órdenes y truncamiento de sus entradas. Se respetaron la comisión de 5 por ejecución, la caja disponible y el máximo de 63 acciones por orden.

La búsqueda inicial evaluó 4.142 configuraciones, incluidas variantes de una sola regla. Para entrar en la selección se exigieron 18.000 en las dos prácticas conocidas. Cumplieron 35. Los parámetros se eligieron por resultados en los seis tramos de ajuste. La selección simple solo permitió añadir la señal de continuidad. También se ensayaron cambios de umbrales según la actividad, un lote temporal mientras la cuenta de referencia espera y dos referencias de precio por bloques. Cada conjunto tiene sus parámetros y resultados en los CSV correspondientes.

Desde la carpeta proyecto-4, ejecutar con Python de NumPy y Numba los scripts de strategy en este orden: swing_continuidad.py, swing_actividad_mediana.py, swing_espera.py, swing_dos_referencias.py y validar_swing_movil.py. Los ensayos se ejecutaron en macOS. La nueva señal se ha evaluado en software.
