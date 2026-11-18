# Oscilación · candidata de competencia del 17 de noviembre

La variante busca rendimiento con capital inicial 10.000, comisión fija 5 por orden ejecutada y ejecución al precio del tick siguiente. Opera en línea con precios de 1 a 255. Las prácticas anterior y META se usaron para seleccionar las reglas. Las dos series tienen 20.000 precios. META sigue siendo la práctica del testbench.

| Serie | Escalada | Margen 4 y descuento 16 | Oscilación | Comisiones de oscilación | Caída máxima de oscilación | Posiciones cerradas con pérdida |
|---|---:|---:|---:|---:|---:|---:|
| Anterior | 18.512 | 20.755 | 23.339 | 570 | 2.562 | 2 de 25 |
| META | 8.714 | 11.354 | 20.684 | 390 | 4.217 | 4 de 28 |

Una posición abarca desde la primera compra ejecutada hasta volver a cero acciones. Los dos patrimonios finales quedaron íntegramente en caja. La caída máxima es la mayor diferencia entre un máximo previo del patrimonio y un valor posterior, incluidas las posiciones abiertas.

## Decisión y límites

- En un mercado tranquilo, arma la entrada al caer cuatro unidades bajo la media de los 64 precios previos. Espera un rebote de dos y aplica el filtro de tendencia de la variante filtrada. La salida por recuperación exige superar la media en dos y el primer precio de ejecución en cuatro.
- Tras 512 ticks en posición, liquida si cotiza bajo la primera compra en modo tranquilo. Una caída de 16 desde la entrada ordinaria activa la salida también en modo activo. Después de liquidar, espera 256 ticks para una nueva entrada tranquila ordinaria. En modo activo utiliza los giros de 24 de la variante anterior.
- Con caja suficiente y precio entre la primera ejecución y cuatro unidades más, puede ampliar a cuatro lotes de hasta 63 acciones. Liquida con una orden por tick. Los saltos de al menos 32 suspenden las compras durante cinco ticks.
- El protocolo acota el precio inferior a 1. A precio de 16 o menos permite entrar incluso durante la espera entre posiciones. Si la primera compra se ejecuta a 16 o menos, el objetivo de salida pasa a 48 unidades sobre esa ejecución.

Se probaron entradas por extremos de rango, distintos márgenes y stops, esperas, tamaño y protección después de pérdidas. La estrategia seleccionada es una opción agresiva que alcanzó 20.000 en ambas prácticas con menos órdenes que la escalada. La búsqueda utilizó las prácticas completas, 48 series sintéticas y 24 remuestreos de desarrollo. Las reglas se congelaron antes de las reservas siguientes.

## Reserva con parámetros fijos

| 20.000 ticks por ronda | Escalada, mediana | Oscilación, mediana | Pérdidas escalada | Pérdidas oscilación | Oscilación alcanza 20.000 |
|---|---:|---:|---:|---:|---:|
| Ocho familias sintéticas, 30 semillas por familia | 29.007 | 44.982,5 | 44/240 | 30/240 | 177/240 |
| Remuestreo de la práctica anterior | 13.838 | 10.171,5 | 1/30 | 13/30 | 1/30 |
| Remuestreo de META | 8.380 | 9.593 | 23/30 | 15/30 | 3/30 |

Cada remuestreo concatena bloques de 128 variaciones consecutivas de la práctica y recorta el precio al intervalo del protocolo. Estas series comparten datos con la práctica de origen. Las ocho familias sintéticas modelan tendencias alcistas y bajistas, reversión, paseo aleatorio, saltos, cambios de régimen, volatilidad variable y precios de interior. Su frecuencia en la competencia es desconocida. El peor saldo de oscilación entre las 240 series sintéticas fue 488. El resumen incluye percentil 10 y caídas. Los registros por ronda incluyen el hash de la secuencia de precios.

## Reproducción desde la raíz del proyecto

```sh
python3 strategy/validate_swing.py
python3 tools/emulate.py --variant swing --stress --output build/swing/isa.json
python3 tools/project.py sim --variant swing --tag meta --series tb/practica.csv
python3 tools/project.py build --variant swing --tag candidata --archive
python3 tools/build_swing_selftest.py
```

Para reproducir la práctica anterior, ejecutar desde la raíz del repositorio:

```sh
git show 34b2885:tb/practica.csv > build/swing/anterior.csv
python3 tools/project.py sim --variant swing --tag anterior --series build/swing/anterior.csv
```

Los archivos en `evidence/rtl/swing` corresponden al testbench del proyecto ejecutado con Verilator a 25 MHz y 100 µs por tick. Las 40.000 decisiones calculadas y las ejecutadas, caja, acciones y patrimonio concordaron con la referencia. El mayor tiempo medido fue 1.176 de los 2.262 ciclos disponibles. La compilación de competencia utiliza 1.252 de 1.280 celdas y su frecuencia máxima estimada es 45,23 MHz.

En macOS, desde la carpeta que contiene el repositorio, cargar primero `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-oscilacion`. D2 indica 288 respuestas correctas y D1 indica fallo. Con D2, cargar `--program-oscilacion` para recibir la maestra externa. La versión anterior se recupera con `--program-escalada`. Si la maestra entrega una captura completa con columnas `tick,precio,decision`, se contrasta desde la raíz con `python3 tools/verificar_ronda.py captura.csv --ticks 20000 --variante swing`. El validador reconstruye el saldo y cuenta las respuestas distintas. Para una ronda más corta se indica su número real de ticks.
