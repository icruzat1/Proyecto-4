# Diagnóstico físico — 17 de noviembre de 2026

Go Board identificada por fotografía y FTDI 0403:6010 detectado por macOS. La prueba de identificación de flash desde el terminal del usuario devuelve FF FF FF FF; también se observó con velocidad reducida y con dos instalaciones de iceprog. Ver `flash_id_apio.log`. La versión de iceprog devuelve salida normal pese a la advertencia; no se debe considerar identificación válida.

La prueba de carga temporal del bitstream window terminó con CDONE bajo, por lo que la configuración no se considera exitosa. Ver `intento_sram.log`. El bitstream utilizado tiene SHA-256 5376bec3224452fd35223028a86bcc0392caf0f8ea369be89a25474a3df1e97e. No se realizó escritura de flash. No se probó conexión SPI con maestra ni funcionamiento del algoritmo en FPGA.

El Mac detecta la interfaz USB, pero el proceso del agente no logra abrir el dispositivo en su entorno de ejecución. El terminal del usuario sí accede a FTDI. No se ha determinado la causa de la lectura inválida; no permite concluir que la placa o la flash estén dañadas. La documentación y el código de programación no deben tratar estas pruebas como exitosas.

Una prueba posterior con `iceprog -R` desde el terminal del usuario obtuvo dos lecturas idénticas de 65.536 bytes a velocidades distintas. SHA-256 `7cbbcf79b94c32f9012a9b8188544cc87417c8e90aad42a61b33ab226f01cc77`. Ambas muestran la palabra de sincronización iCE40 `7e aa 99 7e`, los bytes de la flash desde el offset 32.220 hasta el fin del bloque son `FF`, y CDONE vuelve a alto. Los bytes no coinciden con los bitstreams locales del Proyecto 1 ni con la variante window. El identificador sigue dando `FF FF FF FF`. Se confirmó la lectura del contenido y queda pendiente la escritura y su verificación física.

## Carga de la variante window

La grabación desde el terminal del usuario terminó con `VERIFY OK` y `cdone: high`. La lectura posterior de 65.536 bytes coincide exactamente con el bitstream window de 32.220 bytes seguido de bytes `FF`. SHA-256 de la lectura: `f1f820bb01fa64cf24c44160258ee6a17bd7ad29687e97adf530ad5e1d2732c1`. El respaldo de la flash anterior y los registros están en esta carpeta. La consulta de identificación sigue devolviendo `FF`. La ejecución del algoritmo y la comunicación SPI todavía no se han probado físicamente.

## Prueba interna y restauración

Se cargó una imagen de prueba que genera 66 transacciones SPI internas con la variante window. El usuario observó D1 encendido en la primera ejecución, indicación de fallo. En una segunda imagen de diagnóstico observó solamente D3, patrón correspondiente a la respuesta esperada y ausencia de fallo. Al volver a cargar la primera imagen observó D2, indicación de éxito. Las observaciones de LEDs provienen del usuario. El primer fallo no se reprodujo y su causa permanece sin determinar. La prueba no utiliza los pines SPI externos.

Posteriormente se restauró la imagen de competencia window. El registro confirmó `VERIFY OK`, `cdone: high` y una lectura de 65.536 bytes igual al bitstream window seguido de bytes `FF`; su SHA-256 es `f1f820bb01fa64cf24c44160258ee6a17bd7ad29687e97adf530ad5e1d2732c1`. Pendiente comprobar comunicación SPI externa y reinicios físicos repetidos.
