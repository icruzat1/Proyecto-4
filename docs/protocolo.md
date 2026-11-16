# Verificación del esclavo SPI y corrección de trama abortada

## Hallazgo y decisión

El esclavo SPI provenía de la base del curso. En pruebas de robustez se encontró una recepción espuria reproducible: iniciar una trama, transmitir siete bits, desactivar CS y luego generar un flanco ascendente de SCLK mientras CS permanece inactivo. El contador quedaba en siete y el detector original completaba un byte aunque el esclavo estuviera deseleccionado. Esto podía activar NEW_PRICE con un dato perteneciente a una trama abortada.

La condición original era:

```verilog
wire byte_done = sclk_r & (bit_cnt == 4'd7);
```

Se limitó la detección a una trama seleccionada y se descartó el contador anterior en el ciclo de una nueva aserción de CS:

```verilog
wire byte_done = cs_active & ~cs_assert & sclk_r & (bit_cnt == 4'd7);
```

La exclusión de `cs_assert` evita que una coincidencia del flanco de reloj sincronizado y la selección nueva use el contador de una trama parcial anterior. No se modificaron formato, frecuencia, mapa MMIO, sincronizadores, latencia normal ni política de DECISION. Esta corrección se aplica a las tres variantes, de modo que la comparación de aceleradores comparte el mismo SPI.

La reproducción previa falló exactamente en «deselected clock completed aborted 7-bit PRICE» después de aprobar las pruebas normales. Se conservan salida y hashes originales en `evidence/protocol/before_fix/`. La salida y hashes tras la corrección están en `evidence/protocol/`. El archivo de origen identificado en el manifiesto previo permite distinguir el resultado defectuoso del corregido. El testbench se amplió después del hallazgo para cubrir también las coincidencias en CS; por ello sus hashes previo y posterior son distintos.

## Reproducción

```sh
python3 tools/test_protocol.py
```

La prueba compila únicamente `rtl/pochoco_spi_slave.v` y `tb/tb_spi_protocol.sv`. No depende del firmware ni modifica `sw/trade.hex`. Usa un reloj de SoC de 25 MHz. En Windows se usa `python` y la instalación local de OSS CAD Suite; ejecución real de este registro: macOS.

## Cobertura ejecutada

| Caso | Resultado |
|---|---|
| Los 255 precios válidos, SPI modo 0 a 1 MHz, distintos desfases frente al reloj de SoC | PASS |
| SPI modo 0 a 100 kHz | PASS |
| DECISION fijada al seleccionar la trama; escritura durante la trama entra en la siguiente | PASS |
| PRICE y limpieza de NEW_PRICE mediante lectura | PASS |
| Lectura de PRICE simultánea a llegada de otro byte: la llegada mantiene NEW_PRICE activo y el dato nuevo disponible | PASS |
| Aborto después de cada longitud 1–7 bits; recuperación al seleccionar la siguiente trama completa | PASS |
| Reset durante una trama incompleta: borra recepción y DECISION pendientes; siguiente trama válida | PASS |
| Flanco SCLK con CS inactivo después de abortar siete bits | PASS con corrección; FAIL en base original |
| Coincidencia CS nuevo y SCLK después de una trama de siete bits | PASS |
| SCLK mantenido alto estando deseleccionado y retorno a una trama modo 0 | PASS |

Resultado total: 271 transferencias completas comprobadas, más abortos y casos de frontera. El caso de coincidencia CS/SCLK es una prueba de robustez de los límites de trama, no una recomendación de temporización para el maestro modo 0.

Las señales combinacionales internas se observan a mitad de ciclo en la prueba de lectura simultánea para no confundir eventos de simulación de duración delta con un pulso registrado. El resultado se compara después del flanco activo, una vez aplicadas las asignaciones no bloqueantes.

Estas pruebas deterministas no modelan metastabilidad analógica, integridad de señal, voltajes, cableado ni los tiempos eléctricos de la FPGA real. La comprobación con la placa y la FPGA maestra sigue pendiente.
