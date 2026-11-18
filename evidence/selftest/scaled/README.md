# Prueba interna de segunda compra

Desde la carpeta que contiene el proyecto ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-escalada`. Tras aproximadamente 29 ms, D2 indica que coincidieron 288 respuestas y D1 que hubo una diferencia. El usuario observó D2 en la Go Board. El script respaldó la flash anterior y verificó la grabación y CDONE.

La secuencia incluye una compra de 63, otra compra de 63 y dos ventas de 63. En el intérprete se verificó también una compra parcial hasta 106 acciones seguida de ventas de 63 y 43. `sim_led.log` es la simulación RTL y `sim_postroute.log` corresponde a la red obtenida de la imagen de prueba ruteada. Ambas son simulaciones.

Para cargar la versión de competencia después de confirmar D2, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-escalada`. Su log de verificación de lectura y la prueba de la maestra externa deben conservarse por separado.
