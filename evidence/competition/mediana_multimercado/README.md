# Mediana objetivo de 25.000 por mercado

El 18 de noviembre se evaluaron dos reglas nuevas en software en macOS. El criterio más exigente fue alcanzar una mediana de 25.000 en cada familia de mercado. El capital inicial es 10.000. La cuenta paga 5 por orden ejecutada, acepta hasta 63 acciones por orden y ejecuta al precio siguiente. La valoración final incluye las acciones restantes.

Se utilizaron 20.000 ticks por ronda, la longitud completa de las dos prácticas del curso. Los CSV contienen tick y precio. El horizonte de 52 días comunicado por Ignacio carece de marcas de sesión en esos archivos. El experimento tampoco simula noticias o pausas de un calendario bursátil. Las únicas trayectorias oficiales disponibles fueron la práctica inicial y META. Ambas se evaluaron al final. Solo la práctica inicial aportó bloques para generar rondas.

## Candidatas

El selector compara reglas de tendencia y reversión en cuatro escalas, una regla de rebote desde precios bajos y las opciones de mantener efectivo o acciones. Cada 256 ticks elige según el movimiento de precio posterior a la ejecución simulada de las reglas. Reduce los puntajes anteriores en un octavo por bloque, da prioridad al rebote de piso y empieza a liquidar cuando el patrimonio toca 32.000. La liquidación puede requerir varios ticks. Este umbral concentra muchos resultados cerca de 32.000.

La regla condicional estima el cambio de precio a 32 ticks desde la siguiente cotización ejecutable. Agrupa observaciones por movimientos anteriores y usa únicamente ejemplos cuyo resultado ya se conoce. Las dos reglas son modelos numéricos. Quedan pendientes implementación en Espino, recursos, latencia y prueba en placa si se justifica continuar.

## Diseño y reproducción

Desde la raíz de proyecto-4 ejecutar con Python, NumPy y Numba:

```sh
python3 strategy/mediana_multimercado.py
python3 strategy/mediana_condicional.py
```

Se ensayaron 36 configuraciones del selector en 104 rondas de desarrollo, con semillas a partir de 9170000. Primero se priorizó el número de familias sobre la meta y luego el cuartil inferior de sus medianas. Se congeló la configuración y se probaron 416 series a partir de 9310000. La regla condicional se desarrolló después de ver las debilidades del selector. Se probaron 18 configuraciones en 156 rondas nuevas a partir de 9470000, priorizando la menor mediana entre los dos remuestreos. En la segunda reserva se compararon las dos candidatas, Ancla y Swing30 con 416 semillas a partir de 9650000. Cada reserva contiene 32 rondas por familia. Las semillas son distintas pero los generadores son comunes al desarrollo y a la reserva.

Once familias son artificiales, incluidas tendencias, reversión, saltos y cambios de volatilidad. Dos reconstruyen rondas con bloques de la práctica inicial, una concatenando variaciones de precio y otra uniendo tramos a igual precio. La distribución no estima la frecuencia de mercados de la maestra. Las órdenes de ambas candidatas se reprodujeron con la cuenta independiente del proyecto. Se comprobó además que truncar una trayectoria en cuatro puntos conserva las decisiones ya emitidas en los dos modelos.

## Segunda reserva

| Estrategia | Mediana de las 416 | Rondas con al menos 25.000 | Rondas bajo 10.000 | Mediana en 64 remuestreos | Remuestreos con al menos 25.000 |
|---|---:|---:|---:|---:|---:|
| Selector | 31.876,5 | 281 | 51 | 13.008,5 | 7 |
| Condicional | 31.423 | 233 | 133 | 9.972 | 4 |
| Ancla | 37.166,5 | 247 | 94 | 10.551,5 | 2 |
| Swing30 | 32.150,5 | 237 | 72 | 11.161 | 3 |

El selector alcanzó una mediana de 25.000 en diez de trece familias. En las tres restantes obtuvo 8.245 (centro de precios cambiante), 12.483 (bloques de variaciones) y 16.196,5 (tramos a igual precio). En las dos prácticas originales obtuvo 7.184 y 7.321. Swing30 obtuvo 31.739 y 32.968 en esas mismas prácticas, utilizadas históricamente para ajustar Swing30. La evidencia actual favorece conservar Ancla para la maestra y medir comparaciones en una misma trayectoria cuando el laboratorio lo permita.

Los CSV incluyen semillas, hash de precios, órdenes ejecutadas de las candidatas y saldos por ronda. reserva.csv y resumen.csv corresponden a la primera reserva. reserva_condicional.csv y publicas_condicional.csv contienen la comparación final.

## Compra inicial

Desde la raíz del repositorio se reproduce con `python3 strategy/ensayo_apertura.py`. Se comparó Ancla con una compra inicial de hasta 16 acciones (presupuesto indicativo de 2.500 al precio observado), y con una compra de hasta ocho si el precio sube tres unidades antes de su primera operación en los primeros 385 ticks. Ambas conservan las salidas de Ancla. El segundo ensayo es exploratorio sobre las mismas rondas. La comisión y el precio efectivo corresponden a la ejecución en el tick siguiente.

Se usaron 416 rondas con semillas a partir de 9810000. En 219, el precio al tick 1.154 superó la apertura. En 216 de esas 219 Ancla ya había comprado. El corte corresponde aproximadamente a tres días si se distribuyen 20.000 ticks uniformemente en 52 días. No identifica por sí solo un mínimo de apertura o una tendencia sostenida. Ancla, compra inicial y compra confirmada llegaron a 25.000 en 250, 249 y 250 rondas. En los 64 remuestreos de la práctica previa las medianas fueron 11.154,5, 11.079 y 11.105. El registro por ronda incluye primera compra, patrimonio parcial y final. Ninguna de estas modificaciones se llevó a la placa.
