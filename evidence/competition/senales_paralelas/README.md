# Señales en paralelo: punto de entrada al azar y 52 sesiones

**Decisión, 24 de noviembre de 2026.** Conservar el selector actual y Swing v3 en SW3
para comprobar la conexión. Ancla sin filtro es la referencia para este ensayo
exploratorio; la selección para competencia queda abierta. El observador puede complementar a las cinco,
pero el veto ensayado no aporta una mejora constante. Giro32 queda como estrategia
independiente experimental para investigar exposición y caídas. Brújula queda en
software. No se reprogramó la Go Board ni se cambió el selector de tres modos.

## Prueba principal

Cuatro acciones distintas del panel previo (AMZN, MSFT, NVDA y PYPL). Se sortearon
24 inicios en 2022-23 y 16 en 2024-junio de 2025; cada ronda tiene 20.000 precios
consecutivos que tocan exactamente 52 sesiones bursátiles. Se sortea un índice de
minuto de entre los admisibles, se elimina todo inicio que compartiría sesiones
del mismo activo y se continúa con el cupo por activo. Todas las cuotas se
completaron en el primer sorteo. Distintos activos pueden compartir fechas:
los 40 resultados no son 40 réplicas de mercado estadísticamente independientes.
Los extremos, la cartera, las medias y la orden pendiente arrancan desde cero o
su valor de reset en cada sorteo. Nadie recibe los precios anteriores.

La conversión principal fija el divisor en el primer precio de 20 sesiones antes
del arranque y usa redondeo a par de 128 + 508 × (cierre/divisor − 1), limitado a
1..255. El divisor es solo del generador de mercado. Los primeros bytes reales
del sorteo variaron de 18 a 255. La repetición con divisor igual al primer precio
inicia en 128; son las mismas fechas. Esta transformación aproxima el protocolo y
no se conoce la que usará la maestra. En 15/40 rondas principales se tocó 1 o 255
y un 11,59 % de los ticks estuvieron en esos extremos. Los insumos son cierres por
minuto en horario regular del histórico ya aceptado en el proyecto. Un nuevo
sorteo no reproduce una ronda oculta. No se empleó el archivo de práctica META.

Reglas en [protocolo.md](../../../experiments/senales/protocolo.md). Por tick,
una sola cartera, una orden de hasta 63, 5 por cada orden que realmente se
ejecuta, al precio siguiente. Capital inicial 10.000; la última orden calculada
no se ejecuta. Comprar/mantener del banco es su referencia virtual al primer
precio. Las cinco referencias se cotejaron con las trazas previas; todos los
cierres, comisiones y caídas se reconstruyeron desde una segunda contabilidad.

| Estrategia | Mediana sin filtro | Mediana con filtro | Filtro mejora / empata / empeora | Cierres bajo 10.000 sin / con | Meta 23.000 sin / con |
|---|---:|---:|---:|---:|---:|
| Ancla | 11.988 | 11.988 | 10 / 23 / 7 | 10 / 10 | 4 / 4 |
| Swing v2 | 10.001,5 | 9.986 | 4 / 27 / 9 | 20 / 20 | 3 / 3 |
| Swing v2.1 | 10.255 | 10.256,5 | 6 / 27 / 7 | 18 / 18 | 3 / 3 |
| Swing v3 | 10.001,5 | 9.986 | 4 / 27 / 9 | 20 / 20 | 3 / 3 |
| Swing v3.1 | 10.255 | 10.256,5 | 6 / 27 / 7 | 18 / 18 | 3 / 3 |

Ninguna de las cinco tuvo diferencia mediana pareada positiva. En las 16 rondas
más recientes, cada Swing con filtro mejoró 0, empató 13 y empeoró 3. En las
60 fechas antiguas el filtro de Ancla ganó/empató/perdió 19/32/9, y en las 26
restantes 4/11/11. Ancla, sin filtro, superó al banco en 21/40 rondas nuevas;
el banco tuvo mediana 12.855,5 y cerró bajo 10.000 en 16/40.

Giro32, que compra rebotes y abre a lo sumo un lote, dio mediana 10.489,
caída máxima mediana 24,39 %, 14 pérdidas, 16 victorias contra el banco y
0 rondas en 23.000. Brújula, que exige coincidencia en dos de tres horizontes,
dio 10.191, 28,12 %, 18 pérdidas, 12 victorias contra el banco y 0 en la meta.
Ancla dio 11.988, 35,36 %, 10 pérdidas y 4 en la meta. Con tope idéntico de
63 acciones, Ancla dio 11.492 y 28,11 % de caída mediana y ganó a Giro32 en
25/40. Las entradas de Giro32 no separaron claramente el sentido posterior:
muestreando una vez cada 32 ticks, tras un bloque bajista con rebote hubo
48 subidas, 47 bajadas y 14 empates al mirar 32 ticks hacia adelante.
El diagnóstico se calculó después: nunca se usó en las órdenes.

## Si 52 días significa días calendario

Se verificó en el parquet fechado el minuto de inicio de las mismas 40 rondas
y se cortó a la misma hora local de Nueva York 52 días civiles más tarde. Se
incluye el precio inicial y se excluye la marca del final. Tras el último tick
se mantiene la valoración al último precio observado, sin fingir una liquidación.
Esos intervalos tocaron de 34 a 39 sesiones y de 13.080 a 14.820 minutos
observados. No se supuso que el CSV del curso cubra ninguno de estos plazos.

| Estrategia | Mediana en 52 días | Rondas bajo 10.000 | Rondas en 23.000 o más | Con filtro mejor / igual / peor |
|---|---:|---:|---:|---:|
| Ancla | 11.892 | 13 | 3 | 9 / 26 / 5 |
| Swing v2 | 9.850 | 22 | 3 | 3 / 28 / 9 |
| Swing v2.1 | 9.791,5 | 23 | 2 | 5 / 28 / 7 |
| Swing v3 | 9.850 | 22 | 3 | 3 / 28 / 9 |
| Swing v3.1 | 9.791,5 | 23 | 2 | 5 / 28 / 7 |
| Giro32 | 10.380 | 16 | 0 | No aplica |
| Brújula | 10.250,5 | 18 | 0 | No aplica |
| Comprar y mantener del banco | 11.728 | 15 | 1 | No aplica |
| No operar | 10.000 | 0 | 0 | No aplica |

La mejora mediana pareada sigue en cero para las cinco. Los criterios técnicos
no implican una clasificación oficial de estrategias. Ver [fechas y minutos](sorteo_calendario.csv),
[rondas](calendario_rondas.csv) y [comparaciones](calendario_pareadas.csv).

## Hardware

El observador P32 en Verilog toma un dato solo cuando el SPI terminó un byte.
El rango, el desplazamiento del bloque y la recuperación se actualizan a partir
del mismo precio. Espino lee el veto en SPI + 0x0C; únicamente la CPU escribe
DECISION y conserva la cartera. La prueba del módulo compara los cinco bits a
lo largo de 25.628 precios, cinco reinicios y ciclos ociosos. En el SoC del filtro
solo se exporta el veto y las señales innecesarias pueden ser eliminadas por síntesis.
Giro32 calcula las mismas señales en assembly usando el núcleo sin periférico nuevo.

| Diseño | Celdas / 1.280 | RAM / 16 | Fmax estimada | Validación |
|---|---:|---:|---:|---|
| Ancla + P32 | 1.269 | 12 | 46,07 MHz | 20.000 ticks de práctica; 10.889; máximo 393/2.262 ciclos |
| Selector de tres + P32 | 1.434 solicitadas | 13 | No ruteó | No cabe esta implementación ni hay bitstream |
| Giro32 standalone en Espino | 1.060 | 12 | 47,21 MHz | Práctica: 11.209, 903 ciclos. Ronda AMZN (A), 10.643, 901 ciclos |

Los bancos completos que se ejecutaron aprobaron 5/5 controles; en cada tick
se compararon orden enviada y pendiente, caja, acciones y patrimonio con el
modelo. Frecuencia configurada: 25 MHz. Son simulaciones y ruteos en macOS;
no se ha probado ninguna variante experimental con la FPGA maestra. Las
imágenes de investigación están identificadas en [imagenes.json](imagenes.json).

## Reproducir

Desde la raíz del proyecto, con Python 3.9+ y NumPy. Para hardware se requieren
OSS CAD Suite y Verilator; el ensamblado de la base crea el HEX por defecto que
Yosys usa durante la elaboración. Verificado en macOS arm64. En Windows cambiar
`python3` por `py -3`; esa plataforma no se ha probado.

    python3 experiments/senales/evaluar.py --jobs 4
    python3 experiments/senales/control_exposicion.py
    python3 experiments/senales/calendario.py
    python3 tools/project.py assemble --variant baseline
    python3 experiments/senales/hardware.py --modo unidad
    python3 experiments/senales/hardware.py --modo ancla
    python3 experiments/senales/hardware.py --modo selector
    python3 experiments/senales/hardware.py --modo giro_sw
    python3 experiments/senales/resumir.py
    python3 experiments/senales/empaquetar.py

El [manifiesto](sorteo_52.csv) identifica fecha y minuto exactos, activo, valor
de referencia, ambos bytes iniciales y huellas. [sorteo_52.npz](sorteo_52.npz)
permite repetir las pruebas sin descargar históricos. Para regenerar el sorteo
desde Parquet se necesitan además pandas, pyarrow y las dependencias de
`strategy/fuentes_feedback23.py`: `python3 experiments/senales/sortear.py RUTA/panel.parquet`.
La procedencia fija del archivo está en [fuentes.json](../feedback_23k/fuentes.json).
Para verificar los cortes civiles con ese mismo parquet: `python3 experiments/senales/calendario.py --parquet RUTA/panel.parquet`.

[Por ronda](rondas.csv) · [Resumen de 40 rondas](azar_resumen.csv) · [Comparación
pareada](azar_pareadas.csv) · [Por etapa y activo](resumen.csv) · [Control con
igual tope](exposicion_resumen.csv) · [Diagnóstico de dirección](direccion_32.csv) ·
[Auditoría](auditoria.json).
