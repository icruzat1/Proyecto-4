# Selector: Ancla, Swing30 v2 y Swing30 v3

Esta imagen permite elegir una estrategia antes de recibir el primer precio.
La decisión queda fija durante la ronda; la estrategia mantiene su propia caja y
acciones. Después de reiniciar la placa puede elegirse otra vez.

| Pulsador | Estrategia | Indicador | Valor para simulación |
|---|---|---|---:|
| SW1 | Ancla | D1 | 1 |
| SW2 | Swing30 v2 | D2 | 2 |
| SW3 | Swing30 v3 | D3 | 4 |

Tras reiniciar, el valor por defecto es Ancla. Un pulso válido se recuerda al
soltarlo. Si no se pulsa nada o se pulsan varios botones a la vez, se conserva
la última selección válida. Es necesario elegir antes de que llegue el primer
precio. Si la maestra comienza inmediatamente tras encender, mantener pulsado
el botón deseado durante el arranque hasta ver el indicador.

El enunciado exige el mismo programa para las rondas y limita la información
externa al flujo SPI. Las tres opciones usan la misma imagen, pero se seleccionan
mediante pulsadores. Confirmar con el profesor si está permitido y mantener la
misma selección en las tres rondas mientras no se indique otra cosa.

## Estado de la placa y carga

La imagen está sintetizada y validada en simulación. El 24 de noviembre de
2026 se intentó grabarla, pero no se detectó el dispositivo FTDI de la Go Board;
las lecturas de seguridad no se completaron y no se escribió la flash. La
grabación y el intercambio de precios con la maestra física siguen pendientes.
El [registro del intento](carga_intentada.log) conserva el diagnóstico.

Con la Go Board conectada al Mac y desde la raíz del repositorio:

```sh
python3 tools/diagnostico_flash_mac.py --program-selector3
```

El procedimiento primero realiza dos lecturas de seguridad, conserva un respaldo
cuando corresponde, graba la imagen, verifica la lectura y comprueba CDONE. Los
registros se guardan en `build/flash_mac/`. La [imagen anterior de dos opciones](../selector/README.md)
y las imágenes independientes se conservan. Para la imagen antigua se mantiene
el comando `--program-selector`.

## Resultado en la práctica multimercado

Se usó exclusivamente `tb/practica.csv` completo: 20.000 precios, capital
inicial de 10.000 y comisión de 5 por orden ejecutada. Se contrastó cada tick
del RTL con su estrategia independiente y con un emulador RV32E.

| Selección | Patrimonio | Órdenes | Comisiones | Caída máxima | Peor latencia |
|---|---:|---:|---:|---:|---:|
| SW1 - Ancla | 11.917 | 25 | 125 | 47,53 % | 417 ciclos |
| SW2 - Swing30 v2 | 33.794 | 104 | 520 | 26,27 % | 430 ciclos |
| SW3 - Swing30 v3 | 36.339 | 112 | 560 | 24,51 % | 434 ciclos |

La caída máxima porcentual se mide desde un máximo previo de patrimonio. Los
resultados reproducen los de las tres versiones por separado en esta práctica;
no garantizan los de las rondas ocultas.

## Diseño y verificación

El programa tiene 402 instrucciones y ocupa 1.608 bytes de los 2.048 bytes de
RAM. Los datos empiezan en 1.792 y la palabra en 1.844 conserva el modo elegido.
Las dos variantes Swing comparten el cuerpo de v3 y el selector activa la salida
por retroceso solo para v3. El generador comprueba que las fuentes de v2 y v3
difieran únicamente en los bloques conocidos antes de crear la imagen. Las
estrategias originales se conservan sin modificaciones.

La síntesis a 25 MHz utiliza 1.245 de 1.280 celdas lógicas, 1.036 LUT4 y 13 de
16 BRAM; nextpnr estima 46,04 MHz. La utilización lógica es alta. La imagen no
incluye precios de práctica precargados.

Las tres corridas completas aprobaron los cinco controles del banco y cumplieron
el plazo más exigente: 2.262 ciclos disponibles por decisión. También se
contrastaron las instrucciones y la contabilidad de los 20.000 ticks con un
emulador independiente. Se repitieron 288 precios de cada selección para los
períodos de 1 ms y 10 ms; el período de 0,1 ms se comprobó con la serie
completa.

Se extrajo la red lógica de la imagen definitiva y se simularon las conexiones
físicas con 288 precios de la práctica por opción. Cada prueba pulsó y soltó el
botón, verificó D1/D2/D3 y las 288 respuestas SPI, y activó otro pulsador en el
tick 100 sin cambiar la selección. Las tres pasaron 288/288. Es simulación de
pines; no reemplaza la prueba de la placa.

Además se usaron los ticks 9.056 a 9.455 de `practica.csv` con reinicio, un
tramo en que v2 y v3 emiten decisiones distintas. Se contrastaron las respuestas
SPI de SW2 y SW3 durante los 400 precios, incluyendo la decisión que las
diferencia, y se pulsó la otra opción durante la ronda. Esta comprobación
verifica la selección de versiones también en un caso donde sus salidas difieren.

## Reproducir

Desde la raíz del repositorio con Python y OSS CAD Suite:

```sh
python3 -m unittest discover -s tools -p test_selector3.py -v
python3 tools/project.py sim --variant selector3 --switches 1 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw1_practica --archive
python3 tools/project.py sim --variant selector3 --switches 2 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw2_practica --archive
python3 tools/project.py sim --variant selector3 --switches 4 --series tb/practica.csv --ticks 20000 --engine verilator --tag sw3_practica --archive
python3 tools/project.py build --variant selector3 --tag candidata --archive
python3 tools/probar_selector3_pines.py
python3 tools/probar_selector3_diferencias.py
python3 tools/auditar_selector3.py
```

La auditoría utiliza, además, los informes del emulador y de los períodos de
1 ms y 10 ms ya archivados. Las instrucciones de emulación son análogas:
`python3 tools/emulate.py --variant selector3 --switches 1 --series tb/practica.csv --ticks 20000 --output evidence/competition/selector3/emulador_sw1.json`,
reemplazando `--switches` y el nombre de salida por 2/sw2 y 4/sw3. Las pruebas
se ejecutaron en macOS; la ejecución en Windows no ha sido comprobada.

[Resumen](resumen.csv) · [Auditoría](auditoria.json) ·
[Imagen sintetizada](../../synthesis/selector3/candidata/trade.bin) ·
[Bitácora de pines](pines.json) · [Caso que distingue v2 y v3](pines_diferencias.json).
