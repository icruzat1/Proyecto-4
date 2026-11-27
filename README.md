# Proyecto 4 · Pochoco Trader

Arquitectura de Computadores, Universidad de los Andes, semestre 2026-2. La entrega consiste en un agente que procesa precios por SPI mediante Espino en una Go Board. La fecha informada por el equipo para entrega y competencia fue el 27 de noviembre de 2026.

**Informe principal:** [Proyecto 4 · Ancla](Informe_Proyecto_4_Ancla.pdf). Reúne la arquitectura, el algoritmo, las pruebas y la evidencia en un solo documento. Para regenerarlo se usa `python3 tools/informe_proyecto4_ancla.py` con matplotlib instalado.

## Imagen de referencia para la placa

La última imagen cuya grabación quedó documentada es el **selector de cuatro modos**. La lectura de la flash del 25 de noviembre coincidió con el bitstream archivado y el registro informó `VERIFY OK` y CDONE alto. Eso demuestra lo observado entonces, no el contenido actual de una placa que después pudiera haberse reprogramado.

| Selección | Algoritmo | Indicador previsto en simulación |
|---|---|---|
| SW1, también valor inicial | Ancla original | A / D1 |
| SW2 | Swing v2.1 | S2 / D2 |
| SW3 | Swing v3.1 | S3 / D3 |
| SW4 | Swing v3 original | S4 / D4 |

La última selección válida anterior al primer precio queda fijada para la ronda. Ignacio observó un bloqueo intermitente al alternar repetidamente los pulsadores; no se reprodujo en simulación y su causa física está pendiente. La visualización de los cuatro modos no se confirmó físicamente. La opción predeterminada es Ancla. Véanse [selector y pruebas](evidence/competition/selector4_display/README.md) y [registro de programación](evidence/competition/selector4_display/carga_fisica.json).

- **Bitstream:** [trade.bin](evidence/synthesis/selector4_display/candidata/trade.bin), 32.220 bytes.
- **SHA-256:** `b95cec7d826eae2acf6dfda25772f11acb96b78ac0a10ac5276c993cde6a3228`.
- **Assembly combinado realmente sintetizado:** [trade_selector4.s](evidence/synthesis/selector4_display/candidata/trade_selector4.s).
- **Fuente individual de Ancla:** [trade_ancla.s](sw/trade_ancla.s); el generador la integra en el selector y traslada sus datos.
- **Referencia y guía de defensa de SW1:** [strategy/ancla.py](strategy/ancla.py) y [docs/defensa.md](docs/defensa.md).

La autoprueba que señalaba D2 es una imagen de diagnóstico distinta del selector. Observar D2 en aquella prueba no identifica por sí solo la imagen actualmente grabada.

## Qué hace Ancla en SW1

Mantiene una referencia lenta entera, iniciada con el primer precio, y una copia de caja y acciones. En operación normal calcula `d = 2 × (precio − ancla) + limitar(ancla − apertura, −24, 24)`. Con `d ≤ −4` solicita comprar dejando una reserva de caja; con `d ≥ 32` solicita vender hasta 63 acciones por orden. En la zona de precio 8 o inferior activa una regla de acumulación y, al alcanzar 24, comienza la liquidación. La reserva ordinaria es 3.000 y no se aplica a la compra de emergencia.

La decisión se ejecuta al precio de la **siguiente** transacción, no al que la originó. La caja inicial y la comisión usadas en las pruebas son 10.000 y 5 por orden ejecutada. La guía de defensa detalla el cálculo, los ejemplos y sus límites. No hay un calentamiento inicial de 64 precios en Ancla.

## Evidencia de SW1 y límites

En la práctica multimercado `tb/practica.csv`, la simulación RTL del selector con SW1 procesó 20.000 precios y obtuvo patrimonio 11.917, 25 órdenes, 125 en comisiones y pérdida máxima desde un máximo de 8.653. Las referencias del banco fueron 10.000 sin operar y 6.497 al comprar y mantener. Son resultados de la serie conocida, no una promesa para una ronda oculta. [Registro](evidence/rtl/selector4_display/sw1_practica/simulation.log).

La misma prueba registró una latencia máxima observada de **417 ciclos** a 25 MHz, frente a un presupuesto conservador de 2.262 ciclos en el período más rápido. La imagen completa del selector usó 1.240/1.280 celdas lógicas, 1.039 LUT4 y 13/16 BRAM; nextpnr estimó Fmax de 46,19 MHz para un objetivo de 25 MHz. La latencia es una medición de simulación de esa serie y la frecuencia es una estimación de implementación, no una medición eléctrica. [Métricas por tick](evidence/rtl/selector4_display/sw1_practica/timing.csv) · [Resumen](evidence/rtl/selector4_display/sw1_practica/summary.json) · [Síntesis](evidence/synthesis/selector4_display/candidata/resources.json).

El 27 de noviembre se reconstruyó el selector en macOS con las fuentes del repositorio y la imagen resultante tuvo el mismo SHA-256 que la archivada. Se ejecutaron además las pruebas del selector y una simulación RTL de 100 ticks en SW1. Esta comprobación no leyó ni programó la placa.

La comparación histórica de 127 ventanas incluye 58 iniciadas antes de 2022, por lo que no representa exclusivamente el período fijado después para la evaluación. Las 69 restantes son un subconjunto exploratorio de cobertura desigual. La tanda posterior de 25 ventanas, cinco por empresa, tiene su [protocolo](experiments/escalera/protocolo.md) y [resultados](evidence/competition/escalera/oficial_resumen.csv); las escalas de precios siguen siendo supuestos y no validan la escala real de la maestra.

## Co-diseño y antecedentes

Las variantes `baseline`, `shift` y `window` comparan alternativas de software y hardware sobre una estrategia anterior de reversión **64/8/16**. Son evidencia del proceso de co-diseño, pero esas mediciones no demuestran por sí solas una aceleración de Ancla. La guía de aquella etapa se conserva en [defensa histórica](docs/defensa_64_8_16_historica.md), y las mediciones originales en [resultados](docs/resultados.md). Conviene explicar esta diferencia expresamente en la defensa.

El enunciado solicita medir el algoritmo, comparar al menos dos alternativas de hardware y justificar la variante final. Su [resumen de requisitos](docs/requisitos_curso.md) distingue las evidencias disponibles y pendientes. El PDF original se encuentra en un enlace personal de ChatGPT y **no está incluido en este repositorio**; quien prepare la entrega debe incorporar una copia accesible si dispone de ella.

## Herramientas y reproducción

Python 3.9+ y OSS CAD Suite con Icarus Verilog, Yosys, nextpnr-ice40, icepack e iceprog. Algunas simulaciones completas usan Verilator; determinados estudios históricos también necesitan NumPy. Las versiones registradas en macOS incluyen Python 3.9.6, Icarus 14.0 devel, Yosys 0.68+130 y nextpnr-ice40 0.11.1-13. [Registro de versiones](evidence/setup/versions.json).

Desde la raíz del repositorio en macOS:

```sh
export OSS_CAD_SUITE="$HOME/oss-cad-suite"
python3 tools/project.py versions
python3 tools/project.py assemble --variant selector4_display
python3 tools/test_selector4.py
python3 tools/project.py sim --variant selector4_display --switches 1 --ticks 100 --tag revision_sw1
python3 tools/project.py build --variant selector4_display --tag revision_selector4
```

En Windows PowerShell, configurar `$env:OSS_CAD_SUITE` con la ruta de la instalación y reemplazar `python3` por `py -3`. Los comandos están preparados para Windows, pero la ejecución en ese sistema no se ha validado.

Para volver a programar la placa con el selector archivado en el Mac, solo cuando corresponda y después de revisar [validación física](docs/validacion_fisica.md):

```sh
python3 tools/diagnostico_flash_mac.py --program-selector4-display
```

La programación cambia la imagen de la flash. El archivo `trade.bin` y su hash pueden comprobarse sin conectar ni modificar la placa; esa comprobación no verifica el contenido actual de la flash.

## Estructura

| Ruta | Contenido |
|---|---|
| `rtl/`, `sw/`, `goboard.pcf` | Procesador, interfaces, estrategias y pines. |
| `tb/` | Práctica multimercado, bancos y copia del banco original en `tb/original/`. |
| `strategy/`, `tools/` | Modelos, ensamblador, simulación y validación. |
| `evidence/`, `experiments/` | Trazas, bitstreams, mediciones y experimentos históricos. |
| `docs/` | Defensa de SW1, protocolo, requisitos y documentación anterior identificada como histórica. |
| `output/` | Informes y paquetes anteriores; los paquetes Swing no son la imagen de referencia SW1. |
| `build/` | Productos locales de ejecución, ignorados por Git. |

El [README anterior](docs/README_historico_2026-11-27.md), la [guía de respaldo](docs/estructura_y_respaldo.md) y la [comparación de estrategias](output/pdf/Comparacion_Ancla_Swing_Practicas.pdf) conservan los antecedentes. La práctica META se mantiene para análisis histórico y queda fuera de los paquetes de entrega autorizados.
