# Selector de cuatro estrategias

La imagen combinada mantiene el comportamiento de cada algoritmo individual, con una elección fija desde el primer precio hasta el reinicio.

| Pulsador | Estrategia | Display | LED | Patrimonio de práctica |
|---|---|---|---|---:|
| SW1 | Ancla | A | D1 | 11.917 |
| SW2 | Swing v2.1 | S2 | D2 | 34.690 |
| SW3 | Swing v3.1 | S3 | D3 | 37.899 |
| SW4 | Swing v3 original | S4 | D4 | 36.339 |

El display usa el patrón del número 5 para mostrar la S. La selección por defecto es Ancla. Un pulsador válido se recuerda al soltarlo y se fija cuando llega el primer precio. Los pulsadores simultáneos conservan la selección anterior.

La práctica del curso es una serie ya conocida de 20.000 precios. Las cuatro cifras son simulaciones del circuito con 10.000 iniciales y comisión de 5. Cada traza de la imagen combinada coincidió tick a tick con su modelo, con el cambio de pulsador en el tick 100 para verificar que la elección permanecía fija. El peor tiempo observado fue 434 ciclos, bajo el plazo de 2.262 ciclos en la ronda más rápida.

Para usar el cuarto pulsador se eligió v3 original como alternativa a v3.1, después de examinar 35 rondas históricas en banda ±25 %. Fue la mejor entre los cuatro modos en diez rondas; el análisis es retrospectivo y no estima la frecuencia real de la maestra. Las estrategias .1 cerraron por debajo de sus originales al reiniciar la segunda mitad de la práctica conocida. Para una serie desconocida, Ancla presentó menos cierres bajo 10.000 que las Swing en el panel principal.

La síntesis empleó 1.240 de 1.280 celdas lógicas, 13 de 16 BRAM y frecuencia máxima estimada de 46,19 MHz para un reloj de 25 MHz. El firmware ocupa 408 instrucciones. El bitstream tiene SHA-256 `b95cec7d826eae2acf6dfda25772f11acb96b78ac0a10ac5276c993cde6a3228`.

Se extrajo la red lógica de esa imagen y se simularon los pines físicos del SPI, los LEDs y los displays en dos tramos diferentes de la práctica. Los ocho ensayos pasaron 400/400 respuestas y conservaron la selección al pulsar otro botón. Las pruebas no reemplazan la conexión con la maestra.

## Carga en macOS

El registro del 25 de noviembre indica `VERIFY OK` y una lectura final idéntica al bitstream, con CDONE alto. Una segunda lectura posterior también coincidió. Ignacio informó un bucle al cambiar de estrategia; el diagnóstico físico sigue pendiente. El script realiza dos lecturas, verifica CDONE, respalda la flash y comprueba la imagen grabada. Con la placa conectada, ejecutar desde la raíz del proyecto:

```text
python3 tools/diagnostico_flash_mac.py --program-selector4-display
```

Para recuperar el selector de tres modos previamente grabado:

```text
python3 tools/diagnostico_flash_mac.py --program-selector3-display
```

La prueba física con la maestra y la ejecución en Windows siguen pendientes. Confirmar las condiciones del uso de pulsadores con el profesor.

Tras el aviso de Ignacio se ejecutó otra prueba sobre la red lógica extraída del bitstream. Las selecciones sucesivas antes del primer precio, los botones simultáneos y los cambios de botón después del primer precio superaron la simulación. La selección se bloquea al llegar ese primer precio y permanece fija hasta reiniciar. No se reprodujo el bucle informado, que requiere observación en la placa.

Para comparar los cuatro modos con una captura completa de la maestra, el CSV debe tener columnas `tick,precio` o `tick,price`, partir del tick 0 y contener los precios en decimal. Sustituir N por la cantidad observada:

```text
python3 tools/verificar_ronda.py captura.csv --ticks N --comparar --selector4
```

## Pruebas reproducibles

```text
python3 tools/test_selector4.py
python3 tools/project.py sim --variant selector4_display --switches 1 --switch-change-tick 100 --switch-after 8 --ticks 20000 --engine verilator --tag sw1_practica --archive
python3 tools/project.py sim --variant selector4_display --switches 2 --switch-change-tick 100 --switch-after 8 --ticks 20000 --engine verilator --tag sw2_practica --archive
python3 tools/project.py sim --variant selector4_display --switches 4 --switch-change-tick 100 --switch-after 8 --ticks 20000 --engine verilator --tag sw3_practica --archive
python3 tools/project.py sim --variant selector4_display --switches 8 --switch-change-tick 100 --switch-after 2 --ticks 20000 --engine verilator --tag sw4_practica --archive
python3 tools/project.py build --variant selector4_display --tag candidata --archive
python3 tools/probar_selector4_display_pines.py
```

Las simulaciones y la síntesis anteriores se ejecutaron en macOS. Las rutas son relativas para facilitar su reproducción en Windows.
