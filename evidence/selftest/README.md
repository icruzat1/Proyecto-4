# Pruebas internas en Go Board

Estas imágenes de diagnóstico incorporan la variante `window` y un maestro SPI dentro de la FPGA. Envían 64 precios de 100 seguidos de dos precios de 1 y revisan que las primeras 65 respuestas sean `00` y la siguiente sea `50` (comprar 16 acciones). El reloj interno es 25 MHz; SPI utiliza un período de 32 ciclos y cada transacción se inicia cada 2048 ciclos. No comprueban el conector PMOD ni sustituyen la prueba con la maestra del curso.

En la placa, el usuario informó D1 en el primer intento de `selftest`, D3 en la imagen `diagnostic` y D2 al repetir `selftest`. Los dos últimos patrones son los esperados. El primer fallo no se reprodujo y su causa no está determinada. La versión de competencia se restauró después y la lectura de flash coincidió con el bitstream archivado.

`selftest`: D1 señala fallo; D2 señala fin sin errores. `diagnostic`: D1 indica error general; D2 una respuesta inesperada durante las primeras 65 transacciones; D3 y D4 representan, respectivamente, los bits 6 y 7 de la respuesta final. Con D3 como único LED encendido, se recibió `50` y no se detectaron errores.

Para simular desde la raíz del repositorio, con OSS CAD Suite disponible en PATH:

```sh
iverilog -g2012 -D P4_WINDOW -s tb -o build/selftest_tb.vvp "$OSS_CAD_SUITE/share/yosys/ice40/cells_sim.v" rtl/*.v rtl/espino_core/*.v evidence/selftest/selftest_top.v evidence/selftest/tb.sv
vvp build/selftest_tb.vvp
```

La fuente de la prueba usa `evidence/selftest/trade.hex`, igual al firmware window utilizado al generar las imágenes. El resultado de simulación `PASS leds=0010 ... response=50` no reemplaza la observación física. La imagen selftest se sintetizó con 1248 de 1280 celdas lógicas y nextpnr informó 43,38 MHz para un objetivo de 25 MHz. La imagen diagnostic utilizó 1259 celdas y alcanzó 44,03 MHz. Ambas son imágenes de prueba y no son la imagen de competencia.
