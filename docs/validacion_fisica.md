# Validación pendiente con Go Board y FPGA maestra

Este documento conserva los procedimientos y el estado de las pruebas de noviembre. Para las observaciones posteriores de la maestra y el selector instalado, consultar [Ancla en la maestra](../evidence/competition/ancla_maestra/README.md) y el [selector de cuatro opciones](../evidence/competition/selector4_display/README.md). Las lecturas de flash archivadas y su recuperación se describen en la [guía de respaldo](estructura_y_respaldo.md).

**Estado al 17 de noviembre de 2026.** El usuario observó D2 en la prueba interna de `swing21` y después cargó la imagen de competencia. La lectura de la flash coincidió con esa imagen y CDONE quedó alto. Los registros de programación están en [evidence/physical](../evidence/physical/diagnostico_2026-11-17.md). Sigue pendiente la ronda por el conector SPI con la maestra del curso.

El reset de 63 ciclos dura aproximadamente 2,52 µs a 25 MHz. El testbench suministrado espera 4 µs antes de iniciar la primera trama. En la prueba interna de actividad la primera selección ocurre aproximadamente a los 10,24 µs. Falta comprobar el arranque con la maestra externa.

## Carga y comprobación de Swing21

Los comandos de esta sección se ejecutan en el Mac desde `Arquitectura de Computadores`, la carpeta que contiene `proyecto-4`. La prueba interna y la carga de competencia se realizaron el 17 de noviembre con D2 y flash verificada. Estos pasos permiten repetirlas.

1. Con la Go Board conectada por USB, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --prueba-swing21`. El grabador verifica el contenido de la flash y el estado final de CDONE. La autoprueba tiene una maestra interna. Esperar a que termine la carga y observar los cuatro LED de usuario.
2. **Solo D2 encendido** confirma que se recibieron las 288 respuestas esperadas. D1 indica fallo. Si aparece D1 o la placa sigue con todos los LED apagados, guardar el registro y el patrón observado y detener la prueba en ese punto.
3. Después de observar solo D2, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-swing21`. Esperar la confirmación de flash verificada byte por byte y CDONE alto. En esta imagen los LED de usuario quedan apagados y los precios llegan por SPI desde la maestra externa.
4. Para recuperar la versión de competencia anterior, ejecutar `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-oscilacion`.

**Con la maestra física.** Si permite elegir la serie, reiniciar la ronda desde el tick cero y enviar los 288 precios del [archivo de control](../evidence/selftest/swing21/precios.csv). Capturar los bytes observados en el conector con columnas `tick,precio,decision` (precio decimal y decisión MISO hexadecimal). El siguiente comando supone que la captura se guardó como `captura.csv` en `Arquitectura de Computadores`.

```sh
python3 proyecto-4/tools/verificar_ronda.py captura.csv --ticks 288 --variante swing21
```

En esa serie concreta se esperan cuatro compras y cuatro ventas de 63 acciones. En el tick 73, contando desde cero, aparece la primera diferencia. La respuesta es `00` con `swing21` y `BF` con `swing`. Los valores esperados al cierre son **16.449 en caja**, cero acciones y 40 en comisiones. Si la maestra usa otro mercado, usar su captura completa y su número de ticks. El saldo depende de los precios recibidos.

## Ronda de control con segunda compra

Con la imagen `scaled` cargada, la maestra puede enviar tras un reinicio los 288 precios de `evidence/selftest/scaled/precios.csv`. Registrar desde la primera trama un CSV con las columnas `tick,precio,decision`, precio decimal y byte MISO observado en hexadecimal. Desde la raíz del repositorio ejecutar `python3 tools/verificar_ronda.py captura.csv --ticks 288 --variante scaled`. En la referencia se esperan 288 respuestas coincidentes, 6 órdenes ejecutadas, 30 de comisión y patrimonio final 10.789. Esta referencia viene de simulación, pendiente de prueba con la maestra física.

## Simulación de pines de la imagen escalada

Se extrajo la red lógica del bitstream de competencia scaled y se simularon sus pines de encapsulado con una maestra que envía los 288 precios de control. La primera trama comenzó a los 4 µs, el reloj SPI fue de 1 MHz y las transacciones se separaron por 100 µs. Las 288 respuestas coincidieron con la referencia, incluidas las dos compras y las dos ventas de 63 acciones. El vector, registro y hashes están en evidence/synthesis/scaled/pines_control/. Es una simulación digital, con la conexión física a la maestra pendiente.

## Práctica META para la sesión del 18 de noviembre

El usuario indicó que tendría acceso a la maestra el miércoles 18. Para esa sesión se preparó una práctica META, conservada como antecedente en `tb/practica_meta.csv`; en ese momento estaba instalada como `tb/practica.csv`. La práctica actual de `tb/practica.csv` es la multimercado original y es la autorizada para la entrega y las autopruebas. Con la serie META de aquella etapa y el firmware `scaled`, en RTL el patrimonio al completar 2.000 precios fue 10.176. Al completar los 20.000 fue 8.714, con 136 operaciones, 680 de comisión y cero acciones. El archivo de resultados `evidence/rtl/scaled/practica_meta/decisiones.csv` conserva el saldo por tick.

Desde la raíz, `python3 tools/verificar_ronda.py captura.csv --ticks 20000 --variante scaled` reconstruye el patrimonio a partir de los bytes observados. Si el laboratorio usa su propia serie, la referencia debe calcularse con los precios de esa captura.

## Prueba anterior con rebote filtrado

Para repetir esta prueba anterior, primero cargar la versión filtrada con `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-filtrada` desde la carpeta que contiene el proyecto. Iniciar la captura antes de la primera trama. Tras reiniciar la Go Board, enviar desde la maestra los 288 precios de la columna `precio_mosi` de `evidence/selftest/filtered/spi.csv`, en orden desde el tick 0. Guardar en `captura.csv` las columnas `tick,precio,decision`, con el precio MOSI en decimal y el byte MISO **observado** en hexadecimal. La orden recibida en cada trama corresponde al precio de ejecución de esa misma trama.

Desde la raíz del repositorio ejecutar `python3 tools/verificar_ronda.py captura.csv --ticks 288 --variante filtered`. Para esta serie se esperan 288 respuestas coincidentes, 9 órdenes ejecutadas, 45 en comisiones, 10.774 en caja y 63 acciones al último precio de 100. El patrimonio de referencia es 17.074. Para la serie del curso, usar su captura y cambiar `--ticks` por su longitud.

## Prueba anterior con la estrategia de actividad

Desde la carpeta que contiene el proyecto, cargar la candidata con `python3 proyecto-4/tools/diagnostico_flash_mac.py --program-actividad`. Conservar la confirmación de lectura byte por byte y CDONE alto. La imagen de competencia espera el reloj y los precios de la maestra externa.

Después de un reinicio, la maestra puede enviar los 288 precios de `evidence/physical/serie_actividad_entrada.csv`. Para cada trama registrar `tick,precio,decision` desde el tick 0, con el precio MOSI en decimal y el byte MISO observado en hexadecimal. Una orden viaja en la misma trama que el precio al que se ejecuta. La estrategia la calculó con el precio anterior.

Desde el repositorio, ejecutar `python3 tools/verificar_ronda.py captura.csv --ticks 288` sobre la captura de la maestra. El programa reconstruye la cartera con los bytes recibidos y compara cada respuesta con la referencia de actividad. Para otra serie, usar su número de precios. En la serie de control se esperan 288 coincidencias, 9 órdenes ejecutadas, 45 de comisión, 3.760 en caja y 63 acciones a 100. El patrimonio esperado es 10.060. El resultado oficial lo determina la maestra. Las instrucciones de 68 precios que siguen corresponden al firmware anterior `window`.

## Identificación de la prueba anterior con window

Registrar fecha y hora de Santiago, responsables, sistema operativo, versión de Python y OSS CAD Suite, commit y estado del árbol Git, variante elegida y archivos programados. Conservar SHA-256 del assembly, HEX y bitstream; `resources.json` incluye el hash del bitstream generado y de sus fuentes. Guardar también el log de programación.

La variante que se lleve a la placa debe tener síntesis y ruteo satisfactorios para la Go Board, además de pruebas de equivalencia. No usar un bitstream de otra variante con un HEX distinto. Una nueva compilación exige volver a registrar el archivo y su hash. Conservar el mismo firmware entre las series de la competencia.

| Dato | Valor de la prueba física |
|---|---|
| Fecha y hora, zona America/Santiago | Pendiente |
| Integrantes presentes | Pendiente |
| Identificación de Go Board y FPGA maestra | Go Board identificada; maestra pendiente |
| Sistema operativo y herramientas | Pendiente |
| Commit y cambios locales | Pendiente |
| Variante | window |
| SHA-256 assembly / HEX / bitstream | Assembly `ae1a111c3e2635dbc183cd01ed8ce8e4c2054b9cd9bb983a3708600b9248f14a`, HEX `d6928a289be8145eba81307ea4984ce1a7d52fb91ebecd24ea36e628befb7d3d`, bitstream `fdb2ad2c2a3f785cb76a51e25724467dd0b86ad5c5f8390bd044f59b1a3a20df` |
| Log y resultado de programación | `evidence/physical/programacion_window_reset63.log` (17 de noviembre), lectura verificada y CDONE alto |
| Serie y su identificación o hash, si está disponible | Pendiente |
| Instrumentos y configuración | Pendiente |

## Correspondencia de señales

El `goboard.pcf` del proyecto contiene esta asignación. **Los números son pines del encapsulado de la FPGA; no son números de posición del conector PMOD.** La posición física del conector debe comprobarse con el profesor y con la documentación de la placa antes de energizar el montaje.

| Señal del proyecto | Dirección respecto de Go Board | Pin FPGA en el PCF | Posición física del conector |
|---|---|---:|---|
| `i_SPI_CS_n` | Entrada desde la maestra | 65 | Por confirmar |
| `i_SPI_MOSI` | Entrada desde la maestra | 64 | Por confirmar |
| `o_SPI_MISO` | Salida hacia la maestra | 63 | Por confirmar |
| `i_SPI_SCLK` | Entrada desde la maestra | 62 | Por confirmar |

El enunciado establece señales de **3,3 V y tierra común**. Confirmar con el profesor el pinout completo, las conexiones y la alimentación del montaje antes de energizar. No deducir la conexión de alimentación ni posiciones del conector a partir de los números del PCF. Registrar la correspondencia aprobada y una fotografía legible del montaje.

## Preparación reproducible del computador

Desde la raíz del repositorio, confirmar la instalación de Python y OSS CAD Suite. Los ejemplos usan la candidata `window`. La simulación y la compilación se pueden repetir mientras la placa conserva la imagen ya verificada.

macOS:

```sh
python3 tools/project.py versions --variant window --tag fisica
python3 tools/project.py sim --variant window --ticks 100 --tag previa_fisica
python3 tools/project.py build --variant window --tag fisica --archive
```

Windows PowerShell, con la ruta de instalación propia:

```powershell
$env:OSS_CAD_SUITE = 'C:\oss-cad-suite'
py -3 tools/project.py versions --variant window --tag fisica
py -3 tools/project.py sim --variant window --ticks 100 --tag previa_fisica
py -3 tools/project.py build --variant window --tag fisica --archive
```

**La ejecución en Windows está pendiente.** Comprobar localización de ejecutables, modelos de simulación, rutas con espacios, generación de archivos y acceso USB. Registrar cualquier controlador instalado y la versión usada; no marcar la plataforma como validada solo porque el comando esté preparado.

Si el programador detecta el FTDI pero la identificación de la flash devuelve `FF FF FF FF`, en el Mac se puede comprobar la lectura de datos desde la raíz del Proyecto 4:

```sh
python3 tools/diagnostico_flash_mac.py
```

La prueba lee los primeros 64 KiB a dos velocidades y guarda los resultados y registros en la ruta que imprime. Reinicia la FPGA durante cada lectura sin escribir en la flash. Si los datos coinciden con un bitstream conocido, hay evidencia de que la lectura de contenido funciona aunque la consulta de identificación falle. Una lectura uniforme o dos lecturas que difieren no permiten confirmar el contenido de la memoria.

Para cargar `window` en el Mac tras obtener una lectura repetible con cabecera iCE40, ejecutar `python3 tools/diagnostico_flash_mac.py --program-reset63`. El comando conserva la lectura anterior en `build/flash_mac/`, comprueba que después del bitstream solo haya bytes `FF` en el bloque de borrado y verifica el hash del archivo antes de grabar. Confirma la carga al comprobar 64 KiB leídos tras la escritura y CDONE alto. Los registros quedan junto al respaldo.

## Reinicio entre rondas

El estado inicial requerido es caja 10.000, cero acciones, ventana vacía y decisión mantener. Reiniciar solo la maestra no reinicia la cartera ni la ventana del esclavo.

El diseño actual utiliza un contador de power-on reset y **no expone una entrada externa de reset**. Los switches de la placa no implementan un reinicio de la estrategia. No asumir que pulsar un botón restaura el estado.

Antes de las pruebas oficiales se debe validar, con el profesor, un procedimiento de arranque en frío o reprogramación que reinicie todo el diseño y sincronice el comienzo de la maestra. Su funcionamiento físico está pendiente de comprobar. El procedimiento aprobado debe repetirse antes de cada ronda. Si se utiliza reprogramación, conservar el mismo firmware identificado por hash; no introducir cambios de estrategia entre series.

Tras cada reinicio, comprobar que la primera orden transmitida es mantener y que no aparece una orden conservada de la ronda anterior. Durante el calentamiento de 64 precios no deben generarse órdenes de compra o venta. La primera oportunidad de emitir una orden está en el tick 64; se ejecutaría en el tick 65.

## Serie controlada para la maestra

`evidence/physical/serie_spi_entrada.csv` contiene 68 precios y `serie_spi_controlada.csv` registra las respuestas y la cartera esperadas por la referencia. Con ticks desde cero: tras 64 precios de 100, enviar 1 en los ticks 64 y 65 y 200 en los ticks 66 y 67. Las respuestas MISO esperadas son `00`, `50`, `00` y `90`, respectivamente. La orden `50` compra 16 acciones y `90` vende 16. El patrimonio final esperado es 13.174 con caja inicial 10.000 y comisión de 5.

La serie fue contrastada en simulación RTL con la referencia para los 68 ticks: 5/5 verificaciones aprobadas, latencia máxima observada de 312 ciclos con período simulado de 100 µs. Estos resultados no son una medición física. Para repetir: `python3 tools/project.py sim --variant window --ticks 68 --series evidence/physical/serie_spi_entrada.csv --tag spi_controlada`. Ver `evidence/physical/serie_spi_simulacion.log`.

### Comprobación de los pines del bitstream de competencia

El 17 de noviembre se extrajo una red lógica directamente de `evidence/synthesis/window/reset63/trade.bin`. Una maestra simulada inició la primera transacción a los 4 µs y las siguientes cada 100 µs con SCLK de 1 MHz. Las 68 respuestas recibidas por el pin MISO coincidieron con el CSV, incluidas las cuatro últimas (`00 50 00 90`). El registro está en `evidence/synthesis/window/reset63/sim_pines.log`. Esta simulación digital cubre la imagen de competencia con su RAM inicial y sus pines de encapsulado. El cableado PMOD y el reinicio de la placa entre rondas se comprueban con la maestra del curso.

Desde la raíz del proyecto en macOS, con las herramientas de OSS CAD Suite en el PATH, se puede repetir la prueba sin conectar la placa. Yosys normaliza las declaraciones Verilog emitidas por IceStorm para Icarus.

```sh
mkdir -p build/spi_maestra_reset63
dir=build/spi_maestra_reset63
iceunpack evidence/synthesis/window/reset63/trade.bin "$dir/imagen.asc"
icebox_vlog -s -l -d vq100 "$dir/imagen.asc" > "$dir/imagen.v"
yosys -Q -q -p "read_verilog $dir/imagen.v; proc; write_verilog -noattr $dir/imagen_sim.v"
iverilog -g2012 -s tb_competencia_pines -o "$dir/sim.vvp" "$(yosys-config --datdir)/ice40/cells_sim.v" "$dir/imagen_sim.v" tb/tb_competencia_pines.sv
vvp -n "$dir/sim.vvp"
```

## Secuencia de pruebas con la maestra

1. Confirmar pinout, niveles, tierra, montaje y procedimiento de reinicio con el profesor; registrar la configuración aprobada.
2. Programar la variante seleccionada y conservar identificación y log del archivo programado.
3. Verificar SPI modo 0, MSB primero, transacciones de 8 bits y SCLK dentro del máximo de 1 MHz del enunciado. Si se usa un instrumento, documentar su configuración y guardar la captura original.
4. Ejecutar una serie breve conocida y comprobar el primer mantener, el calentamiento y el retraso de un tick. Comparar los bytes transmitidos con la referencia cuando exista una captura o log de la maestra. No afirmar equivalencia completa sin esos datos.
5. Ejecutar las tres rondas con los períodos de la tabla, restaurando y verificando el estado inicial antes de cada una. Mantener el mismo firmware.
6. Registrar ticks recibidos, órdenes, caja, acciones y patrimonio que reporte la maestra. Si entrega una traza, contrastarla con la referencia para esa misma serie. Cuando no haya acceso a una magnitud, marcarla como no medida.
7. Revisar respuesta antes del siguiente tick, ausencia de precios perdidos y concordancia de decisiones mediante los datos disponibles. La equivalencia RTL no reemplaza esta comprobación del montaje.
8. Repetir una serie conocida después de un reinicio aprobado. Comparar comienzo y resultado para detectar estado persistente entre rondas. Conservar ambos registros.

| Ronda | Período entre precios | Ritmo de entrada | Reinicio verificado | Registro de maestra | Resultado |
|---|---:|---:|---|---|---|
| 1 | 10 ms | 100 precios/s | Pendiente | Pendiente | Pendiente |
| 2 | 1 ms | 1000 precios/s | Pendiente | Pendiente | Pendiente |
| 3 | 0,1 ms | 10.000 precios/s | Pendiente | Pendiente | Pendiente |

La frecuencia del núcleo es 25 MHz. En la ronda rápida hay 2500 ciclos por período completo. El testbench usa un presupuesto conservador de 2262 ciclos tras descontar su transacción SPI de 9,5 µs. Esta referencia de simulación no debe presentarse como una medición física de la latencia.

## Registro de resultados pendientes

| Comprobación | Resultado observado | Archivo o captura | Responsable y fecha |
|---|---|---|---|
| Pinout físico aprobado | Pendiente | Pendiente | Pendiente |
| Programación y hash del bitstream | Verificada la imagen window de 63 ciclos | `evidence/physical/programacion_window_reset63.log` y manifiesto de síntesis | 17 de noviembre de 2026 |
| SPI real: modo, frecuencia, bits y orden | Pendiente | Pendiente | Pendiente |
| Estado inicial tras arranque | Pendiente | Pendiente | Pendiente |
| Retraso de un tick y calentamiento | Pendiente | Pendiente | Pendiente |
| Comparación de serie conocida con referencia | Pendiente | Pendiente | Pendiente |
| Ronda 1 | Pendiente | Pendiente | Pendiente |
| Ronda 2 | Pendiente | Pendiente | Pendiente |
| Ronda 3 | Pendiente | Pendiente | Pendiente |
| Repetición después de reinicio | Pendiente | Pendiente | Pendiente |
| Flujo completo ejecutado en Windows | Pendiente | Pendiente | Pendiente |

Todos los integrantes deben conocer el archivo programado, las conexiones aprobadas, el procedimiento de reinicio y la lectura de los resultados. La prueba física se considera documentada cuando estos registros se completan con evidencia real, indicando también errores, reintentos y magnitudes no observadas.
