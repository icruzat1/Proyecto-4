# Validación pendiente con Go Board y FPGA maestra

**Estado: carga de window verificada el 17 de noviembre de 2026.** Las pruebas funcionales SPI con la maestra y el montaje acordado con el curso siguen pendientes. Las pruebas de software, RTL y place-and-route deben consultarse por separado. Los registros de la carga están en `evidence/physical/`.

## Identificación antes de comenzar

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
| SHA-256 assembly / HEX / bitstream | Pendiente |
| Log y resultado de programación | `evidence/physical/programacion_window.log`; lectura verificada y CDONE alto |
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

Desde la raíz del repositorio, confirmar la instalación de Python y OSS CAD Suite. Los ejemplos siguientes usan `baseline`; sustituirla por la variante elegida para la prueba y mantener esa elección en todos los comandos.

macOS:

```sh
python3 tools/project.py versions --variant baseline --tag fisica
python3 tools/project.py sim --variant baseline --ticks 100 --tag previa_fisica
python3 tools/project.py build --variant baseline --tag fisica --archive
```

Windows PowerShell, con la ruta de instalación propia:

```powershell
$env:OSS_CAD_SUITE = 'C:\oss-cad-suite'
py -3 tools/project.py versions --variant baseline --tag fisica
py -3 tools/project.py sim --variant baseline --ticks 100 --tag previa_fisica
py -3 tools/project.py build --variant baseline --tag fisica --archive
```

**La ejecución en Windows está pendiente.** Comprobar localización de ejecutables, modelos de simulación, rutas con espacios, generación de archivos y acceso USB. Registrar cualquier controlador instalado y la versión usada; no marcar la plataforma como validada solo porque el comando esté preparado.

Cuando estén confirmados montaje y conexión de la placa, el comando `program` reconstruye el bitstream y ejecuta `iceprog`:

```sh
python3 tools/project.py program --variant baseline --tag fisica
```

En Windows, usar `py -3` en lugar de `python3`. Conservar `build/baseline/fisica/program.log`, `resources.json`, `trade.hex` y `trade.bin`. Comprobar el hash del bitstream efectivamente programado después de reconstruirlo; no atribuirle por defecto el hash de una compilación anterior.

Si el programador detecta el FTDI pero la identificación de la flash devuelve `FF FF FF FF`, en el Mac se puede comprobar la lectura de datos desde la raíz del Proyecto 4:

```sh
python3 tools/diagnostico_flash_mac.py
```

La prueba lee los primeros 64 KiB a dos velocidades y guarda los resultados y registros en la ruta que imprime. Reinicia la FPGA durante cada lectura sin escribir en la flash. Si los datos coinciden con un bitstream conocido, hay evidencia de que la lectura de contenido funciona aunque la consulta de identificación falle. Una lectura uniforme o dos lecturas que difieren no permiten confirmar el contenido de la memoria.

Para cargar `window` en el Mac tras obtener una lectura repetible con cabecera iCE40, ejecutar `python3 tools/diagnostico_flash_mac.py --program`. El comando conserva la lectura anterior en `build/flash_mac/`, comprueba que después del bitstream solo haya bytes `FF` en el bloque de borrado y verifica el hash del archivo antes de grabar. Confirma la carga al comprobar 64 KiB leídos tras la escritura y CDONE alto. Los registros quedan junto al respaldo.

## Reinicio entre rondas

El estado inicial requerido es caja 10.000, cero acciones, ventana vacía y decisión mantener. Reiniciar solo la maestra no reinicia la cartera ni la ventana del esclavo.

El diseño actual utiliza un contador de power-on reset y **no expone una entrada externa de reset**. Los switches de la placa no implementan un reinicio de la estrategia. No asumir que pulsar un botón restaura el estado.

Antes de las pruebas oficiales se debe validar, con el profesor, un procedimiento de arranque en frío o reprogramación que reinicie todo el diseño y sincronice el comienzo de la maestra. Su funcionamiento físico está pendiente de comprobar. El procedimiento aprobado debe repetirse antes de cada ronda. Si se utiliza reprogramación, conservar el mismo firmware identificado por hash; no introducir cambios de estrategia entre series.

Tras cada reinicio, comprobar que la primera orden transmitida es mantener y que no aparece una orden conservada de la ronda anterior. Durante el calentamiento de 64 precios no deben generarse órdenes de compra o venta. La primera oportunidad de emitir una orden está en el tick 64; se ejecutaría en el tick 65.

## Serie controlada para la maestra

`evidence/physical/serie_spi_entrada.csv` contiene 68 precios y `serie_spi_controlada.csv` registra las respuestas y la cartera esperadas por la referencia. Con ticks desde cero: tras 64 precios de 100, enviar 1 en los ticks 64 y 65 y 200 en los ticks 66 y 67. Las respuestas MISO esperadas son `00`, `50`, `00` y `90`, respectivamente. La orden `50` compra 16 acciones y `90` vende 16. El patrimonio final esperado es 13.174 con caja inicial 10.000 y comisión de 5.

La serie fue contrastada en simulación RTL con la referencia para los 68 ticks: 5/5 verificaciones aprobadas, latencia máxima observada de 312 ciclos con período simulado de 100 µs. Estos resultados no son una medición física. Para repetir: `python3 tools/project.py sim --variant window --ticks 68 --series evidence/physical/serie_spi_entrada.csv --tag spi_controlada`. Ver `evidence/physical/serie_spi_simulacion.log`.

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
| Programación y hash del bitstream | Pendiente | Pendiente | Pendiente |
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
