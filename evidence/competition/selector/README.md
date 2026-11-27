# Selección de Ancla o Swing con los pulsadores

La imagen combinada para Go Board permite elegir entre **Ancla** y **Swing30 v3** antes de que llegue el primer precio. El procesador Espino conserva las decisiones, la contabilidad y los cálculos de la estrategia elegida. La selección queda fija durante la ronda.

| Acción antes del primer precio | Estrategia | Indicador |
|---|---|---|
| Pulsar SW1 | Ancla | D1 encendido |
| Pulsar SW2 | Swing30 v3 | D2 encendido |
| Sin pulsar tras reiniciar | Ancla por defecto | D1 encendido |
| Ambos pulsados | Se conserva la última selección válida | D1 o D2 |

SW1 y SW2 son pulsadores, por lo que basta con pulsar y soltar antes del primer precio. La CPU guarda la elección y el LED se mantiene encendido. Si la maestra empieza a transmitir inmediatamente al encender la placa, mantener pulsado el botón elegido desde el encendido hasta confirmar el LED.

Después del primer precio, pulsar un botón no cambia la estrategia ni la cartera de la ronda. Para elegir de nuevo hay que reiniciar la FPGA y sincronizar el inicio con la maestra para que su cartera también parta de cero. La placa no dispone de un reset por SW1 o SW2. Mantener la misma opción para las tres rondas hasta que el profesor indique lo contrario.

**Regla del curso.** El enunciado exige el mismo programa para las series de evaluación y restringe el uso de información externa al flujo SPI. La imagen es la misma para las dos opciones, pero la selección usa los pulsadores de la placa. Confirmar con el profesor que esa configuración está permitida en la competencia. Las estrategias individuales Ancla y Swing siguen disponibles para el caso en que la selección por pulsador no esté permitida.

## Uso en la Go Board

Desde la raíz del proyecto en el Mac, con la placa conectada:

    python3 tools/diagnostico_flash_mac.py --program-selector

El comando graba la imagen y comprueba la lectura de la flash y CDONE. Tras la carga, elegir con SW1 o SW2 antes de que la maestra empiece a enviar precios. Los pulsadores y LEDs están mapeados en goboard.pcf. La nueva imagen ha sido comprobada en simulación y no se ha programado ni probado físicamente con la maestra.

## Diseño

Se ensamblan en una sola RAM de 2.048 bytes los programas existentes de Ancla y Swing30 v3. La cabecera consulta SW1 y SW2, actualiza D1 o D2 y, tras recibir la indicación del primer precio SPI, inicia la estrategia que quedó seleccionada. El precio permanece pendiente hasta que la estrategia lo lee. La CPU solo ejecuta una de las dos estrategias en cada ronda.

El código combinado tiene 400 instrucciones y ocupa 1.600 bytes. Los datos comienzan en la dirección 1.792 y llegan hasta 1.840. El generador renombra etiquetas y traslada las direcciones de datos, con comprobaciones para impedir solapamiento y direcciones inesperadas. El selector usa el periférico de media móvil de Swing y sincroniza las entradas de los dos pulsadores. La imagen para la maestra no contiene precios históricos precargados.

El bitstream sintetizado ocupa 1.248 de 1.280 celdas lógicas, 1.042 LUT4 y 13 de 16 BRAM. Su frecuencia máxima estimada es 43,89 MHz para un reloj de 25 MHz.

## Verificación

Con la misma secuencia de 20.000 precios de practica.csv, el selector reprodujo cada orden y la cartera de las versiones individuales:

| Selección | Patrimonio final | Órdenes | Comisión | Peor latencia |
|---|---:|---:|---:|---:|
| SW1 · Ancla | 11.917 | 25 | 125 | 413 ciclos |
| SW2 · Swing30 v3 | 36.339 | 112 | 560 | 426 ciclos |

La ronda más rápida del banco deja 2.262 ciclos entre precio y decisión. El emulador RV32E también contrastó las cuentas internas de las dos opciones en los 20.000 ticks. Al pulsar el otro botón en el tick 100, las decisiones y carteras permanecieron idénticas durante el resto de la ronda. Sin botones o con ambos pulsados al inicio, se verificó Ancla en cuatro estados con Icarus.

Ambos modos reprodujeron las mismas 288 decisiones y carteras en los tres períodos de la pauta, 10 ms, 1 ms y 0,1 ms. El testbench original del curso aprobó sus cuatro controles y 2.000 ticks con la selección por defecto Ancla.

Se extrajo la red lógica del bitstream definitivo y se simularon sus pines. Para cada opción, la prueba pulsó el botón al arrancar, lo soltó antes de terminar la primera transacción y activó el otro en el tick 100. Se cotejaron 288 respuestas SPI y los LEDs en ambas opciones, usando los ticks 4.672–4.959 de la práctica. Las dos pruebas aprobaron 288/288. Esto es una simulación digital y queda pendiente comprobar la placa y la maestra físicas.

## Reproducir

Desde la raíz del proyecto, con Python y OSS CAD Suite:

    python3 tools/project.py sim --variant selector --switches 1 --ticks 20000 --engine verilator --tag ancla_completa
    python3 tools/project.py sim --variant selector --switches 2 --ticks 20000 --engine verilator --tag swing_completa
    python3 tools/project.py sim --variant selector --switches 2 --switch-change-tick 100 --switch-after 1 --ticks 20000 --engine verilator --tag swing_cambio
    python3 tools/project.py build --variant selector --tag candidata --archive
    python3 tools/probar_selector_pines.py
    python3 -m unittest discover -s tools -p test_selector.py

Para cada simulación, los archivos decisiones.csv, computed.csv, timing.csv y summary.json quedan bajo build/selector/nombre_de_la_prueba. Las corridas completas comprobadas se conservan en evidence/rtl/selector y la imagen junto al assembly generado se encuentran en evidence/synthesis/selector/candidata.
