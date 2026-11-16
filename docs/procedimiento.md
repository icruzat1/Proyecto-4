# Procedimiento de validación previo a FPGA

## Reproducción

Ejecutar desde la raíz con Python 3.9+ y OSS CAD Suite. `tools/check_all.py` agrupa las pruebas rápidas; `--full` agrega las tres simulaciones completas, síntesis y comparación. El reporte PDF requiere matplotlib. En Windows reemplazar `python3` por `py -3`; esa plataforma está pendiente de ejecución real.

1. `python3 tools/project.py versions`: registrar herramientas.
2. Pruebas de referencia, ensamblador e intérprete mediante unittest; no requieren herramientas RTL.
3. `python3 tools/test_hardware.py`: ALU, ventana y decodificación MMIO.
4. `python3 tools/test_protocol.py`: protocolo SPI y regresión de trama abortada.
5. `python3 strategy/evaluate.py`: reproducir la selección de parámetros y referencias financieras.
6. `python3 tools/emulate.py --variant baseline --stress --output evidence/isa/baseline.json --trace`, y equivalentes shift/window: igualdad causal en toda la práctica y 14 series artificiales. El intérprete no mide ciclos RTL.
7. `python3 tools/project.py sim --variant baseline --tag verified --archive`, y equivalentes shift/window: RTL completo, 20.000 ticks. El runner compara órdenes calculadas y ejecutadas, caja, acciones y patrimonio.
8. Repetir muestras en 1 ms y 10 ms y una serie de estrés con `--series tb/stress.csv --ticks 1024`.
9. `python3 tools/project.py build --variant baseline --archive`, y equivalentes: síntesis, ruteo y bitstream. Los hashes identifican fuentes e imágenes. La salida falla si cambia una fuente durante la ejecución.
10. `python3 tools/analyze.py`: deriva comparación, Amdahl, presupuestos y evidencia para el informe.

## Definición de métricas

El reloj simulado es 25 MHz: un ciclo equivale a 40 ns. Se usan dos intervalos diferentes:

- **Latencia**: flanco que publica el byte SPI recibido hasta el acceso de escritura DECISION. Incluye el sondeo restante de STATUS y comprueba el deadline real de respuesta.
- **Cómputo activo**: primer ciclo con la carga PRICE válida hasta el retiro de la instrucción que escribe DECISION, inclusive. Incluye la carga completa, la contabilidad, señal, actualización y publicación; excluye el sondeo ocioso entre ticks. IC cuenta retiros dentro de ese intervalo. CPI por tick = ciclos activos / IC. CPI agregado = suma de ciclos / suma de IC; no es necesariamente la media simple de los CPI individuales.

La instrucción que se retira se observa mediante `dut.u_core.u_id.commit`; Espino es secuencial y no retira varias instrucciones por ciclo. Los rangos PC para el perfil de kernels se obtienen de las etiquetas del assembly. Solo se atribuyen ciclos con instrucción válida, para no contar PCs de instrucciones anuladas por un branch. Las burbujas siguen formando parte de ciclos activos y se consideran explícitamente al predecir Amdahl.

El escalado contiene las seis ADD de precio×64 (una SLLI en shift). El kernel de ventana incluye escalado, diferencia, retirada del dato antiguo, actualización del anillo y calentamiento. En window se mide el bloque MMIO: escritura, lectura BUSY, ANDI, branch y lectura de resultado. Se documentan por separado los saltos de control que cambian entre variantes.

**Una operación útil de aplicación** significa procesar un precio y publicar una decisión, incluso cuando la decisión es mantener. Capacidad activa = 25 MHz / ciclos activos medios. No es la tasa efectiva de mercado: con períodos 10 ms, 1 ms y 100 µs, se procesan como máximo 100, 1.000 y 10.000 ticks/s. Se define otra operación numérica de kernel para el roofline interno y no se mezclan sus tasas con la aplicación completa.

El TB conserva el intercambio SPI de 9.500 ns del curso. El presupuesto conservador `(T − 9500)/40` es 249.762, 24.762 y 2.262 ciclos, respectivamente. Incluye margen frente al instante de disponibilidad real del último bit; no se interpreta como medición eléctrica de sincronización.

## Alcance y límites

Las pruebas completas en la ronda rápida cubren las operaciones financieras; muestras de los períodos lentos cubren el sondeo y la estabilidad de la decisión. No equivalen a 20.000 ticks en cada período lento. Las series sintéticas detectan pérdidas y casos extremos, pero no son una garantía de rendimiento económico en series ocultas.

El Fmax de nextpnr es una estimación estática tras ruteo. El reloj configurado permanece en 25 MHz, sin PLL. La simulación RTL no modela metastabilidad, alimentación, cableado ni el comportamiento físico de una placa. Las pendientes están en `validacion_fisica.md`.
