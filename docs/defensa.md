# Defensa de la imagen de referencia: Ancla en SW1

Esta guía describe Ancla dentro del selector de cuatro modos cuya grabación se verificó el 25 de noviembre de 2026. El contenido actual de la placa debe comprobarse si se reprogramó desde entonces. El detalle de la estrategia anterior de reversión 64/8/16 se conserva en [la guía histórica](defensa_64_8_16_historica.md).

## Explicación de un minuto

La maestra envía por SPI precios enteros entre 1 y 255. Espino mantiene su propia caja y número de acciones, aplica contablemente la orden anterior con el precio recién recibido y decide la próxima orden. Ancla conserva el precio de apertura y una referencia lenta que se desplaza según el error acumulado. En operación normal compra cuando su señal baja de un umbral, dejando 3.000 de caja como reserva, y vende cuando alcanza el umbral superior. Si el precio cae a 8 o menos, activa una acumulación especial; al recuperarse hasta 24 empieza a liquidar esa posición.

La orden viaja en la siguiente transacción y se ejecuta al precio de ese nuevo tick. Hay comisión de 5 por orden ejecutada, según la configuración usada en nuestras pruebas. Esto hace que un salto entre ticks pueda cambiar el resultado previsto al decidir.

## Cálculo exacto de la señal

Con precio actual `p`, referencia lenta `a` y precio de apertura `p0`:

```text
ajuste = limitar(a - p0, -24, 24)
d = 2 * (p - a) + ajuste

d <= -4  : solicitar compra ordinaria
d >= 32  : solicitar venta ordinaria, si hay acciones
```

Por ejemplo, si la apertura y la referencia lenta son ambas 100, un precio de 98 da `d = -4` y activa la compra; con precio 116, `d = 32` activa la venta si hay acciones. Cuando la referencia se aleja de la apertura, el ajuste cambia esos precios de activación. Por eso los umbrales **-4 y 32 son valores de la señal calculada, no distancias fijas del precio al ancla**.

En una compra normal se solicita como máximo 63 acciones y se calcula el tamaño de modo de conservar 3.000 en caja más la comisión al precio conocido. La maestra puede recortar la cantidad si el precio cambia antes de ejecutarla. Las ventas también se solicitan en bloques de hasta 63 acciones. La condición `p ≤ 8` tiene prioridad y permite acumular sin la reserva ordinaria; una vez en acumulación se espera `p ≥ 24` para comenzar a vender. La liquidación puede requerir varias órdenes.

La referencia se inicia con el primer precio. Después de cada decisión se suma `p - a` al error residual; si llega a 128 o más, el ancla sube una unidad y se descuentan 128 del residual. Si llega a -128 o menos, baja una unidad y se suman 128. El programa actualiza como máximo una unidad por tick.

## Selector y prueba física

La imagen parte con Ancla como valor predeterminado; SW1 selecciona Ancla y el último botón válido queda fijado cuando se recibe el primer precio. Las simulaciones de pines cubrieron cambios de botón, pero Ignacio observó un bloqueo intermitente al alternarlos repetidamente en la placa. La causa sigue sin identificar. Evitar cambiar de modo durante una ronda y no presentar las simulaciones como resolución de esa incidencia.

La carga del 25 de noviembre registró `VERIFY OK`, CDONE alto y lecturas que coincidían con el bitstream. La confirmación visual de los cuatro modos permanece pendiente. El bitstream archivado tiene SHA-256:

```text
b95cec7d826eae2acf6dfda25772f11acb96b78ac0a10ac5276c993cde6a3228
```

La autoprueba D2 corresponde a otra imagen de diagnóstico; comprobar un hash en el archivo del computador tampoco verifica por sí mismo la flash de la placa. La prueba con la maestra física de Apple se comunicó con cierre 11.275, pero no se conservaron las respuestas SPI por tick y no es posible comprobar aquí toda la contabilidad de esa ronda.

## Qué se midió para SW1

En el selector, sobre los 20.000 precios de la práctica multimercado, el RTL y la referencia coincidieron en órdenes y cartera: patrimonio final 11.917, 25 órdenes ejecutadas, comisión total 125 y pérdida máxima desde un máximo 8.653. El mismo banco reportó 10.000 sin operar y 6.497 para comprar al inicio y mantener. [Log](../evidence/rtl/selector4_display/sw1_practica/simulation.log).

A 25 MHz, en esa simulación la latencia máxima precio→decisión fue **417 ciclos**, unos 16,68 µs. El presupuesto conservador del banco para la ronda más rápida fue 2.262 ciclos. El promedio de instrucciones activas fue 41,20 y el máximo 183; el CPI activo agregado fue 2,347. El archivo por tick conserva las definiciones y muestras. Estos valores son observaciones de una serie, no cotas probadas para cualquier secuencia. [Resumen](../evidence/rtl/selector4_display/sw1_practica/summary.json) · [Datos por tick](../evidence/rtl/selector4_display/sw1_practica/timing.csv).

La síntesis de toda la imagen de cuatro modos reportó 1.039 LUT4, 1.240 de 1.280 celdas lógicas y 13 de 16 BRAM. nextpnr estimó Fmax de 46,19 MHz con un objetivo de 25 MHz. Esos recursos son del selector completo. Los 544 ciclos y 47,21 MHz citados para una variante experimental de dos tramos pertenecen a otra imagen y no se deben atribuir a SW1.

La reconstrucción del selector realizada en macOS el 27 de noviembre produjo el mismo SHA-256 que el archivo archivado. Los modelos Python `strategy/ancla.py` y `strategy/reference.py` cambiaron posteriormente a la medición original para permitir variar la comisión; sus versiones originales se conservan en el commit anterior al de organización. Con la comisión de 5, las pruebas recientes del selector y una simulación RTL de 100 ticks pasaron. No se leyó ni se reprogramó la placa durante esa comprobación.

## Cómo interpretar los históricos

La tabla de 127 ventanas del 25 de noviembre incluye 58 ventanas anteriores a 2022. Si se consideran solo las 69 que empiezan en 2022 o después, las medianas con la escala hipotética de banda ±25 % quedan así:

| Empresa | Ventanas | Mediana Ancla SW1 | Mediana comprar y mantener |
|---|---:|---:|---:|
| Netflix | 13 | 11.444 | 17.156 |
| Apple | 16 | 10.782 | 10.997 |
| Tesla | 4 | 15.387,5 | 9.993,5 |
| AMD | 19 | 12.474 | 9.257 |
| Meta | 17 | 11.487 | 8.571 |

El panel es exploratorio, está desequilibrado y sus escalas no prueban cómo transforma precios la maestra. Estas son medianas separadas, no el número de rondas ganadas en cada comparación emparejada. Las 69 ventanas no son la tanda de 25 definida después. [Datos por ronda](../evidence/competition/ancla_maestra/rondas_cinco.csv).

En esas mismas 69 ventanas, una variante que solicitaba una compra inicial por hasta 25 % de la caja terminó mejor que SW1 en 15, igual en 4 y peor en 50. Se formuló después de observar Netflix, por lo que es un diagnóstico retrospectivo: no demuestra que aumentar la exposición siempre mejore el resultado. [Diseño de la variante](../experiments/ancla_maestra/inicio_parcial.md).

En la tanda posterior de 25 ventanas fijada en el proyecto, con cinco por empresa y banda ±25 %, SW1 promedió 13.991,72 y comprar y mantener 12.238,96; sus medianas fueron 11.407 y 12.480, respectivamente. SW1 superó al comparador en 13 de 25, cerró bajo 10.000 en 5 y alcanzó 23.000 en 2. Son simulaciones de investigación, no resultados oficiales observados en la competencia. La media puede verse afectada por valores extremos y se debe analizar junto con las rondas individuales. [Rondas](../evidence/competition/escalera/oficial_rondas.csv) · [Protocolo](../experiments/escalera/protocolo.md).

## Co-diseño: explicar el alcance

Las variantes `baseline`, `shift` y `window` aplican a la reversión 64/8/16 de una etapa anterior. `shift` habilita SLLI y `window` calcula una diferencia con una ventana mediante MMIO; Espino sigue tomando la decisión. Es válido describirlas como trabajo y evidencia de esa etapa. **No se ha demostrado con esos resultados cuánto aceleran Ancla**, cuya fuente de SW1 no usa el cálculo de ventana de 64 precios.

El enunciado pide alternativas de hardware medidas y justificadas respecto del algoritmo y la variante final. Relacionar esas comparaciones históricas con Ancla requiere trabajo o una explicación explícita del alcance; no se debe presentar como una comparación ya medida para SW1. La decisión de evaluación corresponde al docente.

## Preguntas para ensayar

- ¿Por qué la ejecución ocurre un tick después y qué pasa si el precio salta?
- ¿Cómo se calcula exactamente `d` y por qué -4 no son cuatro puntos bajo el ancla?
- ¿Cuándo se usa la reserva de 3.000 y cuándo no?
- ¿Por qué una venta puede necesitar varias órdenes de 63 acciones?
- ¿Qué identifica el SHA del bitstream y qué comprobación física hizo falta?
- ¿Qué prueban la referencia Python, el RTL y la lectura de flash por separado?
- ¿Qué diferencia hay entre las alternativas de co-diseño 64/8/16 y la estrategia Ancla de SW1?
- ¿Qué se sabe del bloqueo al alternar pulsadores y qué sigue sin conocerse?
