# Prueba de la estrategia de actividad en la Go Board

Desde la carpeta que contiene `proyecto-4`, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-actividad`. La herramienta respalda la imagen anterior, verifica la flash y comprueba que CDONE quede alto. El indicador esperado al terminar es solo D2. D1 indica que al menos una respuesta difirió. Otro patrón requiere revisar la carga o la finalización del ensayo.

La maestra interna envía 288 precios por SPI cada 100 µs. La primera selección ocurre aproximadamente 10,24 µs después del inicio del contador. El reloj SPI es de 781,25 kHz a partir del reloj de 25 MHz. Se comprueba el byte de respuesta de cada transacción, incluidos un cambio de modo, compras, ventas y la venta de una compra limitada a 42 acciones. La primera orden emitida se ejecuta con el precio siguiente. El vector y las respuestas esperadas se generan con `python3 strategy/activity_fixture.py`.

La imagen de prueba pasó la simulación de su indicador D2 y la imagen de competencia pasó por separado la comparación de los 288 bytes en sus pines simulados. Los registros están en `sim_led.log` y `evidence/synthesis/activity/candidata/sim_pines.log`. La conexión PMOD se verifica con la maestra externa el 19 de noviembre.

Para reproducir la imagen de diagnóstico desde el directorio del proyecto y con OSS CAD Suite en el PATH:

```sh
mkdir -p build/activity/selftest
rg '^set_io (i_Clk|o_LED)' goboard.pcf > build/activity/selftest/led.pcf
yosys -p 'read_verilog -D P4_WINDOW rtl/*.v rtl/espino_core/*.v evidence/selftest/activity/selftest_top.v; synth_ice40 -top selftest_top -json build/activity/selftest/top.json'
nextpnr-ice40 --hx1k --package vq100 --freq 25 --json build/activity/selftest/top.json --pcf build/activity/selftest/led.pcf --asc build/activity/selftest/top.asc
icepack build/activity/selftest/top.asc build/activity/selftest/test.bin
```

El comando `--program-reset63` restaura la versión de competencia anterior. El comando `--program-actividad` carga la nueva candidata para recibir estímulos externos. Las tres imágenes se identifican por su hash antes de la escritura.
