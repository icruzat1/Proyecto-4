# Selector de tres estrategias con displays

La imagen conserva el mismo firmware del selector de tres opciones y añade una
indicación de la estrategia seleccionada en los displays de siete segmentos.

| Pulsador | Estrategia | Display | LED |
|---|---|---|---|
| SW1 | Ancla | A | D1 |
| SW2 | Swing30 v2 | S2 | D2 |
| SW3 | Swing30 v3 | S3 | D3 |

La S utiliza el mismo patrón que el dígito 5 en un display de siete segmentos.
El primer display queda apagado para mostrar A aislada; para Swing el primer
display muestra la S y el segundo el 2 o el 3. Los pines se comprobaron en
simulación e Ignacio confirmó el 24 de noviembre que los tres modos se ven bien.

La selección se realiza antes del primer precio y queda fija durante la ronda.
Sin pulsar nada, la opción inicial es Ancla. Se recuerda el último pulsador
válido; pulsar varios a la vez no cambia la selección. Para elegir de nuevo,
reiniciar y sincronizar la ronda con la maestra. Confirmar con el profesor que
el uso de pulsadores cumpla el enunciado.

## Resultados y comprobaciones

El programa ensamblado es idéntico al de la imagen de tres opciones anterior.
La nueva lógica deriva los displays del registro que indica el LED. Se simularon
20.000 precios de `tb/practica.csv` por selección y se obtuvo exactamente la
misma traza de órdenes y cartera que en la imagen previa.

| Selección | Patrimonio final | Órdenes | Comisiones | Peor latencia |
|---|---:|---:|---:|---:|
| SW1 - Ancla | 11.917 | 25 | 125 | 417 ciclos |
| SW2 - Swing v2 | 33.794 | 104 | 520 | 430 ciclos |
| SW3 - Swing v3 | 36.339 | 112 | 560 | 434 ciclos |

Las simulaciones se efectuaron con 0,1 ms por precio y reloj de 25 MHz. Cada
opción aprobó los cinco controles del banco; el plazo más rápido permite 2.262
ciclos. El circuito sintetizado utiliza 1.230 de 1.280 celdas lógicas, 1.028
LUT4 y 13 de 16 BRAM, con frecuencia máxima estimada de 45,41 MHz.

Una prueba unitaria comprueba A, S2 y S3. Se extrajo además la red lógica del
bitstream definitivo y se comprobaron los 14 pines de los displays, D1-D3 y
400 respuestas SPI por modo. El tramo usado, ticks 9.056 a 9.455 de la práctica,
incluye una decisión diferente entre v2 y v3. Se pulsó otro botón en el tick
100 y se comprobó que selección, displays y respuestas permanecieran correctos.
Las tres pruebas pasaron 400/400. Estas son simulaciones, no validación física.

## Carga física

El 24 de noviembre el Mac reconoció el adaptador FTDI, pero el programador no
pudo abrirlo desde el entorno de trabajo; se canceló ese primer intento. Después
Ignacio ejecutó el comando en la terminal de VS Code: las dos lecturas previas
coincidieron, se grabó la nueva imagen con `VERIFY OK`, se leyó la flash de nuevo
y CDONE quedó alto. Ignacio confirmó visualmente A, S2 y S3. La imagen anterior
que estaba cargada era Ancla y se conserva en `evidence/synthesis/ancla/candidata/`.
También se conserva el [registro de carga](carga_fisica.json).

Desde una terminal de VS Code con acceso USB, ejecutar:

```sh
python3 tools/diagnostico_flash_mac.py --program-selector3-display
```

El comando, desde la raíz del repositorio, realiza dos lecturas, respalda la
imagen anterior cuando corresponde, graba, verifica la lectura final y comprueba
CDONE. La comunicación con la maestra sigue pendiente de prueba física.

## Reproducir

```sh
python3 tools/project.py sim --variant selector3_display --switches 1 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw1_practica --archive
python3 tools/project.py sim --variant selector3_display --switches 2 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw2_practica --archive
python3 tools/project.py sim --variant selector3_display --switches 4 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw3_practica --archive
python3 tools/project.py build --variant selector3_display --tag candidata --archive
python3 tools/probar_selector3_display_pines.py
python3 tools/auditar_selector3_display.py
```

[Resumen](resumen.csv) · [Auditoría](auditoria.json) ·
[Resultados de pines](pines.json) · [Imagen sintetizada](../../synthesis/selector3_display/candidata/trade.bin).
