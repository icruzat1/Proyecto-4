# Swing30 con protección de caja

Ensayo del 17 de noviembre de 2026 en macOS. La referencia parte con 10.000, opera al precio del tick siguiente y cobra 5 por cada orden ejecutada. La variante mantiene la lógica Swing30. Una vez que cierra una posición con caja de al menos 10.128, activa permanentemente una reserva de 10.032. Al solicitar una compra, calcula cuántas acciones puede pagar con la caja superior a la reserva, descontando la comisión y estimando el precio de ejecución como el precio actual más 8, limitado a 255. En un salto mayor al margen, la caja puede bajar de la reserva. Las ventas y la dinámica de las rondas pueden dejar el patrimonio bajo 10.000.

## Desarrollo y selección

Se probaron 57 configuraciones, incluida Swing30 sin reserva, combinando reservas y márgenes. El desarrollo combinó las dos prácticas conocidas, 60 remuestreos de bloques de 128 variaciones y 80 rondas sintéticas de ocho familias. Las semillas parten en 3.910.000 y 3.900.000, respectivamente. Se buscó minimizar las pérdidas en las 140 rondas de desarrollo. Primero se exigió al menos 15.000 en ambas prácticas, cinco rondas de bloques y 25 sintéticas desde 20.000. Ninguna configuración cumplió esas condiciones. Se bajaron los umbrales a 12.000 en ambas prácticas, una ronda de bloques y diez sintéticas desde 20.000 y se priorizó el menor número de pérdidas. La configuración elegida aparece en [desarrollo.txt](desarrollo.txt).

El barrido usa un simulador C++ acelerado. Sus resultados de patrimonio, caída máxima y cantidad de órdenes para la configuración elegida coincidieron con el modelo Python en las 142 series de desarrollo y prácticas. Se fijó una sola candidata antes de abrir la siguiente tanda de semillas.

## Comparación reservada

Las 160 series de bloques parten de las prácticas y concatenan segmentos de 64, 128, 256 o 512 variaciones. Las 240 sintéticas se reparten en ocho familias. Las semillas parten en 4.120.000 y 4.110.000, respectivamente. Esos grupos son muestras diseñadas para este ensayo. La proporción de familias y el recorte de precios entre 1 y 255 no definen las probabilidades de la competencia.

| Conjunto | Variante | Final bajo 10.000 | Mediana final | Final ≥20.000 | Supera comprar y mantener |
|---|---|---:|---:|---:|---:|
| 160 remuestreos | Swing30 | 87 | 9.583 | 6 | 126 |
| 160 remuestreos | Protegida | 30 | 10.425 | 2 | 119 |
| 240 sintéticas | Swing30 | 30 | 46.578 | 177 | 221 |
| 240 sintéticas | Protegida | 7 | 14.597,5 | 71 | 189 |

El patrimonio mínimo de la protegida fue 185 en remuestreos y 235 en sintéticas. La reserva se activa solo después de cerrar una ganancia y no garantiza el capital inicial. La reducción de pérdidas vino acompañada de menos resultados altos y menos victorias sobre comprar y mantener. [Rondas y hashes](rondas.csv)

| Práctica | Swing30 | Protegida | Caída máxima Swing30 | Caída máxima protegida |
|---|---:|---:|---:|---:|
| META | 32.968 | 16.202 | 4.804 | 793 |
| Anterior | 31.739 | 12.021 | 11.031 | 756 |

Ambas prácticas se usaron durante la selección y no son una reserva independiente. La maestra todavía no se ha probado con esta versión.

## Firmware

`sw/trade_swing30p.s` implementa la variante en Espino y mueve los datos a partir de la dirección 0x500 para dejar espacio a las 266 instrucciones. La imagen se sintetizó para la Go Board a 25 MHz. El modelo ISA comparó la práctica y 14 series deterministas. La simulación RTL recorrió las dos prácticas completas y comparó cada orden y cartera con la referencia. El testbench original aprobó 4/4 en sus primeros 2.000 ticks. Las latencias máximas RTL fueron 1.166 y 1.169 ciclos, con 2.262 disponibles.

Desde la carpeta Arquitectura de Computadores, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-swing30p`. En la autoprueba, D2 indica 288 respuestas correctas y D1 indica fallo. Después de observar D2, `--program-swing30p` carga la imagen para la maestra. Se puede recuperar Swing30 con `--program-swing30`. La placa y la maestra aún no se han probado físicamente con la versión protegida.

Desde la raíz del proyecto `python3 strategy/search_swing30_protected.py` reproduce el barrido y requiere un compilador C++17. `python3 strategy/validate_swing30_protected.py` reproduce la comparación reservada. `python3 tools/project.py build --variant swing30p --tag candidata --archive` genera la imagen. `python3 tools/build_swing_selftest.py --variant swing30p` genera la autoprueba y comprueba ambas imágenes en simulación de pines. Los ensayos se ejecutaron en macOS, mientras Windows está pendiente.
