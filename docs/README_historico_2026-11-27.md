> **Archivo histórico:** estado del README antes de la revisión del 27 de noviembre de 2026. Para la imagen de referencia y las instrucciones vigentes, ver [README principal](../README.md).

# Proyecto 4 · Pochoco Trader

Arquitectura de Computadores, Universidad de los Andes, semestre 2026-2.
Entrega: **27 de noviembre de 2026, 10:00**. Competencia y defensa: **10:30**, Santiago. El usuario podrá acceder a la maestra el miércoles 18 de noviembre. La prueba indicada en el enunciado figura para el 19. Estas fechas sustituyen el 24 impreso en el [enunciado](https://chatgpt.com/library?file_id=libfile_fde3_f-e6b073fafb108191b7d327e055e6041c_da192ca8c21881918569c8dedc38c031&account_id=personal).

## Cómo encontrar los archivos

| Ruta | Contenido |
|---|---|
| `rtl/`, `sw/` y `goboard.pcf` | Hardware, programas de las estrategias y asignación de pines. |
| `tb/` | Bancos de prueba y prácticas; `tb/original/` conserva el banco recibido del curso. |
| `strategy/` y `tools/` | Modelos de referencia, ensamblador, simulación y herramientas de validación. |
| `experiments/` y `evidence/` | Ensayos, resultados y registros de las distintas etapas, incluidas variantes anteriores. |
| `docs/` | Protocolo, hardware, defensa, procedimiento y presentación de la prueba maestra. |
| `output/` | Paquetes y PDF; la [comparación actualizada de Ancla y Swing](../output/pdf/Comparacion_Ancla_Swing_Practicas.pdf) conserva los resultados históricos. |
| `build/` | Archivos locales de trabajo y compilación; Git los ignora. |

El [video de la competencia](../evidence/competition/Competencia.mp4), la [presentación para la maestra](../docs/Presentacion_Prueba_Maestra.pdf) y el [respaldo de las lecturas de flash](../evidence/physical/respaldo_flash_mac.zip) se conservan con el proyecto. La [guía de estructura y respaldo](../docs/estructura_y_respaldo.md) explica qué se limpió y cómo recuperar los archivos de trabajo anteriores.

## Ancla para la maestra

La referencia física es **Ancla original en SW1**. En Apple de julio de 2022, el equipo fue la Fila 5. Marcó 9.772 el día 50 y terminó con 11.275, frente a 15.610 del ganador. En las capturas de Tesla y Meta el equipo fue observador.

Desde el 25 de noviembre la elección se basa exclusivamente en históricos fechados de **Netflix, Apple, Tesla, AMD y Meta**. Cada empresa pesa un quinto en la comparación equilibrada. La práctica multimercado del curso sirve para validar el firmware y preparar la entrega. Las comparaciones por período, las reglas de compra y los comandos de VS Code están en el [estudio histórico de Ancla](../evidence/competition/ancla_maestra/README.md).

El [ensayo de comisiones y seis señales](../evidence/competition/ancla_seguimiento/README.md) compara operar gratis con la tarifa real y documenta la candidata alcista. En las 35 rondas posteriores, esa candidata alcanzó 15.610 en nueve frente a siete de SW1 y terminó bajo 10.000 en once frente a siete.

## Selector instalado y antecedentes

La [imagen de cuatro opciones](../evidence/competition/selector4_display/README.md) tiene Ancla en SW1, Swing v2.1 en SW2, Swing v3.1 en SW3 y Swing v3 original en SW4. La flash se verificó en la Go Board. Ignacio observó un bloqueo intermitente después de alternar los pulsadores muchas veces. Para la próxima ronda con la maestra, seleccionar SW1 antes del primer precio.

La [imagen anterior de tres opciones](../evidence/competition/selector3_display/README.md) y las [comparaciones históricas de Swing](../evidence/competition/mejoras_cinco/README.md) documentan las configuraciones previas. Los resultados que siguen corresponden a esas etapas.

## Swing30 v3 para la práctica multimercado

Swing30 v3 cerró en **36.339** frente a **33.794** de la v2 con los 20.000 precios de `tb/practica.csv`. Si una posición comprada por encima de 76 ganó al menos 16 puntos por acción, la v3 empieza a vender cuando el precio cae 8 desde su máximo. Ambas estrategias cerraron en **11.863** al reiniciar en el tick 10.000. La comprobación con la maestra física sigue pendiente.

El [paquete Swing30 v3](../output/Entrega_Swing30_v3.zip) contiene el informe, las imágenes y las pruebas reproducibles. Los [resultados y las instrucciones](../evidence/competition/swing30_v3/README.md) incluyen la cartera por tick, los reinicios y la sensibilidad al punto de partida. Desde la raíz, `python3 tools/evaluar_swing30_v3.py --rtl verilator` repite las doce simulaciones.

## Comparación histórica por empresa

La [medición histórica por empresa](../evidence/competition/swing_60_mercados/README.md) compara el Swing30 original, la v2 y la v3 en las mismas 60 rondas de Apple, AMD, Meta y Netflix. En este ensayo complementario las medianas fueron 10.144, 9.804 y 9.807. Los aciertos al cierre de 23.000 o más fueron uno, uno y dos.

## Resultados de Swing30 v2 con la práctica multimercado

Con el archivo original `tb/practica.csv` y los 20.000 ticks en orden, Swing30 cerró en **31.739** y Swing30 v2 en **33.794**. La caída máxima relativa de la v2 fue **26,27 %** y la peor latencia medida fue **429 ciclos** a 25 MHz. El programa lee los precios uno a uno y ejecuta cada orden al precio del tick siguiente.

El [paquete de entrega](../output/Entrega_Swing30_v2.zip) incluye el informe, el código, la serie multimercado, las dos imágenes para placa y la traza por tick. La [comparación por tramos](../evidence/competition/practica_multimercado/README.md) documenta la corrida continua y cuatro reinicios de 5.000 ticks. El CSV identifica cada observación con `tick` y `price`. Los cortes permiten examinar toda la serie sin asignar empresas por inferencia.

Desde la raíz, `python3 tools/comparar_practicas.py --rtl verilator` compara las dos versiones con el RTL. La imagen para recibir precios de la maestra está en [trade.bin](../evidence/synthesis/swing30_v2/candidata/trade.bin).

## Estrategia para la meta de 23.000

El [contraste del 23 de noviembre](../evidence/competition/contraste_maestra23/README.md) identifica los minutos de la práctica de META, reproduce su patrimonio y compara Swing30 con diez reglas de giro y una variante de liquidación. Swing30 se conserva como referencia de este objetivo. La comprobación con la maestra externa sigue pendiente.

## Selección anterior de Ancla

**Ancla** se preparó anteriormente para competir en mercados desconocidos. De 1.210 rondas reservadas ganó a comprar y mantener en 1.058 y terminó entre las tres primeras de nueve estrategias locales en 556. El 17 de noviembre Ignacio observó D2 en la autoprueba de 288 respuestas y se verificó entonces la imagen individual de Ancla. Esa carga fue sustituida el 24 de noviembre por el selector Ancla/v2/v3 descrito arriba. El procedimiento y la comparación histórica están en [Ancla](../evidence/competition/ancla/README.md); no forman parte de la evaluación actual restringida a la práctica autorizada.

## Qué hace el proyecto

**Variante de oscilación anterior.** La variante de oscilación (`swing`) obtuvo 23.339 en la práctica anterior y 20.684 en META, desde 10.000. En el remuestreo de META perdió capital en 15 de 30 rondas. Falta la medición en la maestra física. El procedimiento de carga, el respaldo y las comparaciones de riesgo están en [Oscilación](../evidence/competition/swing/README.md).

**Prueba previa de oscilación en la Go Board.** La imagen de competencia de oscilación (`swing`) se verificó byte por byte, con CDONE alto. El usuario observó D2 en la prueba interna de oscilación y los LED apagados después de cargar la imagen de competencia. La imagen anterior de segunda compra (`scaled`) también se verificó en la placa. El usuario observó D2 en la prueba interna de 288 respuestas y los cuatro LED apagados con la imagen de competencia. En la simulación RTL de 20.000 precios, la variante obtuvo 8.714 con la práctica META que entonces estaba instalada como `tb/practica.csv` y 18.512 con la anterior. La práctica actual de `tb/practica.csv` es la multimercado original. La comprobación de esta variante por SPI con la maestra física seguía pendiente en esa etapa. [Validación física](../docs/validacion_fisica.md) · [Resultados de competencia](../docs/competencia.md#segunda-compra-para-competencia-candidata-para-implementar).

Espino recibe precios SPI, replica la cartera oficial, compara el precio con la media de los **64 precios anteriores** y publica una orden. La reversión utiliza un umbral de **8** y una posición objetivo de **16 acciones**. La orden se ejecuta al precio del tick siguiente. El mismo firmware sirve para todas las series y períodos; no contiene precios precargados.

Se implementan tres variantes equivalentes: `baseline` solo software, `shift` con SLLI y `window` con un periférico de ventana circular. **La primera candidata de hardware fue `window`**: acelera el kernel sin transferir la decisión al hardware. `baseline` permanece como respaldo y comparación. El resultado financiero depende de la serie: la candidata obtiene 11.003 en práctica, pero pierde en la segunda mitad reiniciada y en ciertos casos sintéticos. No se promete rentabilidad en las series ocultas.

**Prueba previa del 17 de noviembre.** La candidata `activity` conserva el acelerador de ventana y cambia la estrategia en assembly. Su prueba interna en la Go Board terminó con D2 y 288/288 respuestas SPI correctas. La práctica de 20.000 precios en RTL terminó con patrimonio 13.978. La imagen para la maestra externa se carga con `python3 tools/diagnostico_flash_mac.py --program-actividad` desde la raíz del repositorio. La prueba por el conector de la placa, las rondas oficiales y la ejecución en Windows siguen pendientes. El procedimiento para reconstruir el patrimonio desde una captura se encuentra en [Validación física](../docs/validacion_fisica.md).

## Requisitos

Python **3.9+**; OSS CAD Suite con Icarus Verilog, Yosys, nextpnr-ice40, icepack e iceprog. Los programas y pruebas funcionales usan solo la biblioteca estándar Python. El informe gráfico usa adicionalmente `matplotlib`.

Versiones ejecutadas en macOS: Python 3.9.6, Icarus Verilog 14.0 devel, Yosys 0.68+130 (`dd83bbad2-dirty`), nextpnr-ice40 0.11.1-13. Consultar los registros completos de `evidence/setup/versions.json` y las nuevas ejecuciones de síntesis. `versions` registra las versiones de la instalación actual.

### macOS

Desde la raíz del repositorio:

```sh
export OSS_CAD_SUITE="$HOME/oss-cad-suite"
python3 tools/project.py versions
python3 -m unittest discover -s strategy -p 'test_*.py' -v
python3 -m unittest discover -s tools -p 'test_*.py' -v
python3 tools/test_hardware.py
python3 tools/test_protocol.py
python3 strategy/evaluate.py
python3 tools/emulate.py --variant window --stress --output build/isa_window.json
python3 tools/project.py sim --variant window --tag verified --archive
python3 tools/project.py build --variant window --archive
```

### Windows PowerShell

Usar la distribución OSS CAD Suite para Windows. Se mantienen los mismos argumentos y rutas relativas; sustituir `python3` por `py -3`:

```powershell
$env:OSS_CAD_SUITE = 'C:\oss-cad-suite'
py -3 tools/project.py versions
py -3 -m unittest discover -s tools -p 'test_*.py' -v
py -3 tools/test_hardware.py
py -3 tools/test_protocol.py
py -3 tools/project.py sim --variant window --tag verified --archive
py -3 tools/project.py build --variant window --archive
```

El runner encuentra también herramientas en PATH y acepta `YOSYS_DATDIR` para localizar `ice40/cells_sim.v`. Estos comandos están preparados para Windows, pero no se han ejecutado en ese sistema.

## Ensamblar, simular y programar

```sh
python3 tools/project.py assemble --variant baseline
python3 tools/project.py sim --variant baseline --ticks 100 --tag smoke
python3 tools/project.py sim --variant shift --tag verified --archive
python3 tools/project.py sim --variant window --tag verified --archive
python3 tools/project.py build --variant window --archive
```

La simulación completa recorre **20.000 ticks a 100 µs** por defecto. Compara cada orden emitida, cada orden ejecutada y la cartera con Python; incluye la última orden calculada aunque no se ejecute. `--period-ns` acepta 100000, 1000000 y 10000000. `--series tb/stress.csv --ticks 1024` selecciona una serie artificial de prueba, que nunca se incorpora al HEX. `--tag` separa ejecuciones. Los resultados están en `build/<variante>/<tag>/`; `--archive` conserva CSV y logs en `evidence/rtl/` o `evidence/synthesis/`.

Cada variante selecciona automáticamente su assembly y definición Verilog. No intercambiar firmware y bitstream entre variantes. `assemble --variant baseline` produce también `sw/trade.hex` para compatibilidad con el banco original. Las imágenes contienen 512 palabras; el runner impide invadir los datos desde 0x400.

**Para esta Go Board en macOS**, después de revisar `docs/validacion_fisica.md`:

```sh
python3 tools/diagnostico_flash_mac.py --program-reset63
```

Este comando utiliza la imagen archivada `evidence/synthesis/window/reset63/trade.bin`, verifica su SHA-256, respalda la flash, y comprueba la lectura después de grabar. La variante window fue cargada y verificada el 17 de noviembre; una prueba interna breve pasó en la placa y la comunicación SPI externa sigue pendiente. La identificación de flash devuelve `FF`, por lo que el flujo general `tools/project.py program` se detiene en esta placa. Véase `evidence/physical/diagnostico_2026-11-17.md`.

## Firmware, memoria e interfaces

| Variante | Assembly | Macro | Código |
|---|---|---|---:|
| baseline | `sw/trade.s` | Ninguna | 79 instrucciones / 316 B |
| shift | `sw/trade_shift.s` | `P4_SHIFT` | 74 instrucciones / 296 B |
| window | `sw/trade_window.s` | `P4_WINDOW` | 68 instrucciones / 272 B |

La RAM compartida de instrucciones/datos tiene 2.048 B. El código ocupa menos de 0x400; baseline y shift usan 0x400–0x4FF para 64 precios de 32 bits. Window usa una RAM propia de 64×8 bits. La inicialización de la ventana no depende del contenido previo de RAM: los primeros 64 precios sobrescriben el anillo antes de usar sus valores antiguos.

| Registro | Uso |
|---|---|
| x0 | Cero arquitectónico |
| x1 | Base SPI 0x80010000 |
| x2 / x3 | Caja / acciones de la cartera propia |
| x4 | Orden pendiente, ejecutada contablemente con el próximo precio |
| x5 / x6 | Puntero circular / suma (baseline y shift) |
| x7 / x8 | Calentamiento saturado en 64 / precio actual |
| x9–x12 / x14 | Cantidades, aritmética y comparaciones temporales |
| x13 | Nueva decisión |
| x15 | Base MMIO 0x80020000 en window; sin uso en las otras |

| Dirección | Función |
|---|---|
| 0x80010000 | STATUS, bit0 precio nuevo |
| 0x80010004 | PRICE; leerlo limpia el indicador |
| 0x80010008 | DECISION: acción[7:6], cantidad[5:0] |
| 0x80020000 | Window: escribir precio |
| 0x80020004 | Window: leer diferencia signed 64×precio − suma previa |
| 0x80020008 | Window: BUSY bit0 |

Todas las operaciones son enteras. La comparación escalada evita dividir por 64. En baseline se calcula ×64 con seis duplicaciones ADD; las compras y ventas usan bucles acotados por 16 para evitar multiplicación/división. El ensamblador soporta el subconjunto utilizado y valida registros x0–x15, inmediatos, alineación y etiquetas. SLLI solo es válido en shift.

## Co-diseño y evidencia

Se parte de Espino del curso `nic0villegasc/pochoco_soc`, commit `33e8b5ae78faad7a9a36431d5ee8cf145e8573ec`, recuperado de la copia portable del Proyecto 2. Se preservan CPU y reloj de 25 MHz. Se corrige un caso de SPI tras trama abortada; el detalle y el test de regresión están en `docs/protocolo.md`.

Se desactiva por defecto el contador de ciclos de 32 bits heredado del Proyecto 2, que el programa no usa. Así caben ambas alternativas. El código se conserva bajo `P4_CYCLE_COUNTER`; activarlo vuelve a consumir recursos y obliga a repetir síntesis. Las tres variantes comparadas usan la misma base sin contador. LEDs, switches y displays siguen disponibles. Las mediciones de ciclos/IC son observaciones del testbench, sin instrucciones de instrumentación en firmware.

| Ruta | Evidencia o explicación |
|---|---|
| `docs/estrategia.md` | Selección exploratoria, referencias y riesgos de generalización |
| `docs/hardware.md` | Contratos del shifter y MMIO, FSM y pruebas |
| `docs/procedimiento.md` | Alcance exacto de las mediciones y reproducción |
| `docs/resultados.md` | Comparación generada, Amdahl y roofline |
| `docs/defensa.md` | Preguntas para todos los integrantes |
| `docs/validacion_fisica.md` | Prueba en placa y registro pendiente |
| `evidence/strategy/` | Selección de 32 configuraciones, trazas y estrés |
| `evidence/isa/` | Tres firmwares contra referencia, 20.000 ticks y 14 series sintéticas |
| `evidence/rtl/` | Trazas SPI, órdenes calculadas y métricas por tick |
| `evidence/synthesis/` | LUT, BRAM, celdas, Fmax, logs y bitstreams |
| `evidence/protocol/` | Regresión de SPI antes y después de la corrección |
| `tb/original/` | Testbench recibido, sin modificar |
| `output/pdf/` | Informe previo a FPGA y figuras |

Las métricas antiguas de `evidence/setup/` corresponden exclusivamente a HOLD y no describen el trading actual. El repositorio autorizado es privado `icruzat1/Proyecto-4`; ningún acceso a Maxtel-USA forma parte del flujo.

## Cierre de la evaluación competitiva

Se compararon 120 configuraciones y dos referencias en 72 series sintéticas, con semillas separadas de desarrollo y validación, además de ocho tramos de práctica. Se conserva reversión 64/8/16 porque la candidata ganadora de desarrollo no superó las comprobaciones fijadas. La justificación está en `docs/competencia.md`; reproducir con `python3 strategy/competition.py`. El PDF incluye la comparación ampliada.

Windows es una plataforma adicional cuya ejecución sigue sin comprobarse. Las observaciones de la placa y los pasos pendientes figuran en `docs/validacion_fisica.md` y en el registro de competencia; no se deben interpretar las simulaciones como pruebas físicas.
