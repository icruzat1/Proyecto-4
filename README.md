# Proyecto 4 · Pochoco Trader

Arquitectura de Computadores, Universidad de los Andes, semestre 2026-2.
Entrega: **27 de noviembre de 2026, 10:00**. Competencia y defensa: **10:30**, Santiago. La prueba con la maestra figura para el 19 de noviembre. Estas fechas sustituyen el 24 impreso en el [enunciado](https://chatgpt.com/library?file_id=libfile_fde3_f-e6b073fafb108191b7d327e055e6041c_da192ca8c21881918569c8dedc38c031&account_id=personal).

## Qué hace el proyecto

Espino recibe precios SPI, replica la cartera oficial, compara el precio con la media de los **64 precios anteriores** y publica una orden. La reversión utiliza un umbral de **8** y una posición objetivo de **16 acciones**. La orden se ejecuta al precio del tick siguiente. El mismo firmware sirve para todas las series y períodos; no contiene precios precargados.

Se implementan tres variantes equivalentes: `baseline` solo software, `shift` con SLLI y `window` con un periférico de ventana circular. **La candidata de hardware para probar en placa es `window`**: acelera el kernel sin transferir la decisión al hardware. `baseline` permanece como respaldo y comparación. El resultado financiero depende de la serie: la candidata obtiene 11.003 en práctica, pero pierde en la segunda mitad reiniciada y en ciertos casos sintéticos. No se promete rentabilidad en las series ocultas.

El trabajo local incluye referencia Python, assembly, intérprete ISA independiente, bancos RTL, síntesis, ruteo y bitstreams. **La programación real, la conexión con la maestra, la competencia y la ejecución en Windows requieren validación posterior.** El informe y la evidencia distinguen esas pendientes de las pruebas de software.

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
python3 tools/diagnostico_flash_mac.py --program
```

Este comando utiliza la imagen archivada `evidence/synthesis/window/full/trade.bin`, verifica su SHA-256, respalda la flash, y comprueba la lectura después de grabar. La variante window fue cargada y verificada el 17 de noviembre; una prueba interna breve pasó en la placa y la comunicación SPI externa sigue pendiente. La identificación de flash devuelve `FF`, por lo que el flujo general `tools/project.py program` se detiene en esta placa. Véase `evidence/physical/diagnostico_2026-11-17.md`.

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

Para trabajar en este Mac, el siguiente paso operativo es la prueba de placa de `docs/validacion_fisica.md`. Windows es una plataforma adicional cuya ejecución sigue sin comprobarse. La sincronización remota depende de resolver el acceso a GitHub desde este entorno.
