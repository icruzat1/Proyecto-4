> **Contexto histórico:** este documento describe la reversión 64/8/16 de la etapa inicial, no Ancla en SW1. La estrategia de referencia del selector está explicada en [informe del proyecto](../Proyecto_4_ARQ.pdf).

# Evaluación inicial de estrategia

## Alcance y reproducción

Ejecutar desde la raíz `python3 strategy/evaluate.py` y `python3 -m unittest discover -s strategy -p 'test_*.py' -v`. El firmware implementa ahora esta referencia en tres variantes equivalentes. La nueva referencia Python genera `evidence/strategy/reference.csv` con 20.000 decisiones, caja, acciones y patrimonio para la comparación automática con assembly y RTL.

Se mantienen caja inicial 10.000 y comisión 5 del testbench. Cada decisión calculada con el precio actual se ejecuta al recibir el precio siguiente. La decisión generada con el último precio queda sin ejecutar. La referencia mantiene su propia contabilidad utilizando solamente precios recibidos y órdenes emitidas. Las compras se limitan al efectivo y las ventas al inventario, incluyendo la condición de cubrir la comisión.

## Selección exploratoria

Se probaron 32 configuraciones, combinando momentum y reversión, ventanas de 8, 16, 32 y 64 precios, y umbrales de 2, 4, 8 y 12. La posición objetivo se fijó en 16 acciones como decisión inicial de implementación. Las configuraciones se ordenaron usando exclusivamente los primeros 10.000 ticks por patrimonio final menos la mitad de la caída máxima, con desempate por ventana, umbral y nombre.

Este criterio y la cuadrícula son elecciones exploratorias del desarrollo. La serie completa ya había sido inspeccionada durante la comparación inicial. Por eso la segunda mitad es una comprobación temporal adicional, con estado y caja reiniciados, y su resultado no constituye una evaluación independiente sobre datos desconocidos. La competencia usará otras series.

La candidata elegida tiene reversión, ventana 64 y umbral 8. Se compra hasta completar 16 acciones cuando el precio cae al menos 8 bajo la media de los 64 precios anteriores. Se vende la posición cuando supera esa media al menos en 8. Entre ambos límites se mantiene la posición. Se esperan 64 precios antes de operar.

| Prueba | Patrimonio | Órdenes | Comisiones | Caída máxima |
|---|---:|---:|---:|---:|
| Primera mitad | 11.822 | 26 | 130 | 698 |
| Segunda mitad reiniciada | 9.181 | 7 | 35 | 1.744 |
| Serie completa | 11.003 | 33 | 165 | 1.744 |
| Reversión inicial, serie completa | 10.185 | 155 | 775 | 1.112 |
| No operar, serie completa | 10.000 | 0 | 0 | 0 |
| Comprar y mantener oficial | 6.497 | 1 | 5 | 7.788 |

La reducción de operaciones baja las comisiones, mientras que la posición sostenida aumenta la caída máxima respecto a la versión inicial. La mejora de patrimonio completo es 10,03 % respecto a la caja inicial. La segunda mitad pierde 8,19 %. Estos resultados permiten usar la candidata para estudiar el coste de implementación, pero la elección final debe considerar los resultados por tramo y el comportamiento en series nuevas.

El benchmark oficial compra al primer precio con toda la caja disponible, tal como calcula el testbench, y puede superar 63 acciones. También se registra `buy_hold_spi`, que envía una compra de 63 acciones tras el primer precio y la ejecuta al segundo. La fórmula oficial se conserva para comparar el puntaje del curso.

## Pruebas y limitaciones

Se guardan comparaciones por cinco bloques de 4.000 ticks, sensibilidad de las cinco mejores configuraciones de entrenamiento en la segunda mitad, y 14 pruebas artificiales reproducibles. Incluyen precio constante, tendencias graduales, alternancia de 1 y 255, y diez caminatas aleatorias con semilla 4. En estas pruebas la caja se mantiene no negativa y la posición entre cero y 16.

La alternancia extrema termina con patrimonio 64. La orden de compra emitida después de un precio bajo se ejecuta al precio alto siguiente y la venta puede ejecutarse al bajo. El respeto del protocolo y de la caja no evita esa pérdida. Las caminatas aleatorias también incluyen pérdidas. Hace falta estudiar sensibilidad y gestión de exposición antes de recomendar una variante final.

Cinco pruebas automáticas comprueban el retraso de un tick y la última orden pendiente, el recorte por caja e inventario, las comisiones, la compatibilidad con la referencia anterior, la causalidad ante cambios futuros y la suma de la ventana previa.

## Traslado a RV32E

La ventana circular ocupa 256 bytes si cada precio usa una palabra. Mantener la suma mediante una resta y una suma evita recorrer la ventana en cada tick. La comparación usa `64 * precio - suma`, con umbral 512, evitando división para calcular la media. En software base, multiplicar por 64 requiere seis duplicaciones mediante ADD. El puntero circular se actualiza con suma, comparación y retorno al inicio.

La cartera propia debe ejecutar la orden anterior al precio nuevo antes de decidir. Para una posición máxima de 16, compras y ventas pueden resolverse mediante bucles acotados de sumas y restas. Debe reservarse memoria separada para código, ventana y estado. La latencia de trading se mide en las simulaciones RTL archivadas en evidence/rtl; el resumen se genera en docs/resultados.md. Los 18 ciclos de la preparación anterior pertenecen exclusivamente a mantener.

Se implementaron el shifter y el periférico MMIO de ventana. Para que ambos quepan se desactivó el contador heredado no utilizado, de forma común en las tres variantes. Los contratos están en docs/hardware.md y la comparación de área, timing y Amdahl en docs/resultados.md. La candidata de hardware es window; conserva exactamente la estrategia, incluida su exposición a pérdidas. La aceleración no modifica el beneficio de una serie cuando todas las variantes cumplen el deadline.
