#!/usr/bin/env python3
"""Derive comparison and independent Amdahl estimates from archived RTL evidence."""
import csv
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ('baseline', 'shift', 'window')

def read(path):
    return json.loads(path.read_text())

def main():
    rtl = {v: read(ROOT / f'evidence/rtl/{v}/verified/summary.json') for v in VARIANTS}
    area = {v: read(ROOT / f'evidence/synthesis/{v}/full/resources.json') for v in VARIANTS}
    for variant in VARIANTS:
        for evidence in (rtl[variant], area[variant]):
            for name, expected in evidence['sha256'].items():
                actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                if actual != expected:
                    # Full RTL runs preceded a packaging-only runner fix. Preserve
                    # and verify that exact runner; RTL/firmware/TB must still match.
                    archived = ROOT / 'evidence/reproducibility/project_before_clean_build_fix.py'
                    if name != 'tools/project.py' or not archived.is_file() or hashlib.sha256(archived.read_bytes()).hexdigest() != expected:
                        raise RuntimeError(f'Stale {variant} evidence: {name}')
        if rtl[variant]['ticks'] != 20000:
            raise RuntimeError('Comparison requires the full 20000 ticks')
        if rtl[variant]['financial'] != rtl['baseline']['financial']:
            raise RuntimeError('Financial results differ between variants')
    n = rtl['baseline']['ticks']; u = min(n, 64); m = n-u; w = n//64
    c0 = rtl['baseline']['timing']['active_cycles']['total']
    k0 = 31*m + 12*u + 2*w
    if rtl['baseline']['timing']['scale_cycles']['total'] != 12*m:
        raise RuntimeError('Scale profiling disagrees with six ADD instructions')
    if rtl['baseline']['timing']['window_cycles']['total'] != k0:
        raise RuntimeError('Window profiling disagrees with analytical instruction paths')
    predictions = {'baseline': c0, 'shift': c0-10*m, 'window': c0-k0+13*n+w}
    comparisons=[]
    for v in VARIANTS:
        result=rtl[v];timing=result['timing'];a=area[v]
        cycles=timing['active_cycles'];ic=timing['instructions'];lat=timing['latency_cycles']
        comparisons.append(dict(variant=v,lut4=a['lut4'],bram=a['bram'],logic_cells=a['logic_cells'],
                                fmax_mhz=a['fmax_mhz'],ic_mean=ic['mean'],ic_max=ic['maximum'],
                                cycles_mean=cycles['mean'],cycles_max=cycles['maximum'],
                                latency_max=lat['maximum'],cpi=result['active_cpi'],cpi_max=result['active_cpi_max'],
                                us_mean=cycles['mean']/25,us_max=cycles['maximum']/25,
                                ops_s=25000000/cycles['mean'],
                                speedup=c0/cycles['total'],amdahl_prediction=c0/predictions[v],
                                predicted_cycles=predictions[v],measured_cycles=cycles['total'],
                                prediction_error_cycles=cycles['total']-predictions[v],
                                fast_deadline_margin_cycles=2262-lat['maximum']))
    # Roofline numeric operation = updating the ring sum and computing 64*p-old_sum.
    # Baseline 9 arithmetic instructions, shift 4; each minimum two core cycles.
    # Memory ceiling is a PORT-width theoretical bound, not a measured memory bandwidth.
    roofline=[]
    for v, bytes_per_op, bandwidth, arithmetic_cycles in (
        ('baseline',8,100e6,18),('shift',8,100e6,8),('window',2,50e6,2)):
        with (ROOT / f'evidence/rtl/{v}/verified/timing.csv').open(newline='') as file:
            full_window = list(csv.DictReader(file))[64:]
        kernel_cycles = sum(int(row['window_cycles']) for row in full_window) / len(full_window)
        roofline.append(dict(variant=v,scope='numeric rolling-window kernel after 64-price warmup, not entire application',
                             bytes_per_op=bytes_per_op,intensity=1/bytes_per_op,
                             theoretical_port_bytes_s=bandwidth,
                             theoretical_compute_ops_s=25e6/arithmetic_cycles,
                             measured_kernel_ops_s=25e6/kernel_cycles,
                             mean_profiled_kernel_cycles=kernel_cycles))
    result=dict(ticks=n,financial=rtl['baseline']['financial'],variants=comparisons,
                amdahl=dict(scale_fraction=12*m/c0,window_fraction=k0/c0,
                            window_kernel_speedup=k0/(12*n),window_overhead_fraction=(n+w)/c0,
                            assumptions='ADD/SLLI/ALU 2 cycles; LW 3; SW 2; BUSY clear on first read; control bubbles explicit'),
                roofline=roofline,io_roofline=dict(spi_hz=1000000,aggregate_bytes_per_tick=2,
                    full_duplex_bytes_s=250000,theoretical_spi_ticks_s=125000,
                    tb_transaction_ticks_s=1e9/9500,round_ticks_s=[100,1000,10000]))
    (ROOT/'evidence/comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    with (ROOT/'evidence/comparison.csv').open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(comparisons[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(comparisons)
    lines=['# Resultados previos a FPGA','',
           'Generado por `python3 tools/analyze.py` a partir de evidencia RTL completa y síntesis. Hardware físico y Windows pendientes.', '',
           '| Variante | LUT4 | BRAM | LC /1280 | Fmax MHz | IC medio / máx | Ciclos medio / máx | CPI agregado | µs medio | Ops/s activos |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for x in comparisons:
        lines.append(f"| {x['variant']} | {x['lut4']} | {x['bram']} | {x['logic_cells']} | {x['fmax_mhz']:.2f} | {x['ic_mean']:.4f} / {x['ic_max']} | {x['cycles_mean']:.4f} / {x['cycles_max']} | {x['cpi']:.4f} | {x['us_mean']:.4f} | {x['ops_s']:.0f} |")
    lines += ['',f"Las tres variantes reproducen los {n:,} ticks: patrimonio 11.003, 33 órdenes, 165 comisiones y caída máxima 1.744. Todas las órdenes calculadas y ejecutadas, y todos los estados de cartera oficial, coinciden con Python. El intérprete ISA comprueba además los registros de cartera internos. Última decisión pendiente incluida en comparación. Mismo algoritmo y reloj 25 MHz.", '',
              '## Amdahl', '',
              f'La fracción de escalado es {12*m/c0:.4%}; la del kernel de ventana {k0/c0:.4%}. Se utiliza la base medida y los costes de instrucciones para predecir; no se obtiene la predicción dividiendo dos tiempos ya medidos.', '',
              '`U=min(N,64); M=N-U; W=floor(N/64); K0=31*M+12*U+2*W`.', '',
              '`Cshift=C0-10*M`. Seis ADD de 2 ciclos se reemplazan por una SLLI de 2. `S=1/(1-f+f/6)`.', '',
              '`Cwindow=C0-K0+13*N+W`. El bloque MMIO cuesta 12 ciclos/tick: SW2+LW3+ANDI2+BNE2+LW3. Se agregan 2 ciclos/tick de calentamiento/salto y se retiran las burbujas del puntero (N-W). En Amdahl con overhead: `s=K0/(12*N); h=(N+W)/C0; S=1/(1-f+f/s+h)`.', '',
              '| Variante | Speedup predicho | Medido | Error total ciclos |', '|---|---:|---:|---:|']
    for x in comparisons:
        lines.append(f"| {x['variant']} | {x['amdahl_prediction']:.6f} | {x['speedup']:.6f} | {x['prediction_error_cycles']} |")
    lines += ['', '## Deadline', '', '| Variante | Latencia máxima ciclos | µs | Margen frente 2.262 ciclos |','|---|---:|---:|---:|']
    for x in comparisons:
        lines.append(f"| {x['variant']} | {x['latency_max']} | {x['latency_max']/25:.2f} | {x['fast_deadline_margin_cycles']} |")
    lines += ['', '## Roofline y tasa efectiva', '',
              'Una operación de aplicación es un precio procesado y una decisión publicada. Ops/s activos excluye sondeo ocioso. Las rondas limitan a 100, 1.000 y 10.000 ticks/s. SPI 1 MHz full-duplex:2 bytes agregados/tick, 250 kB/s, intensidad 0,5 Op/B; techo 125.000 ticks/s. La transacción TB 9,5 µs limita a 105.263 ticks/s antes del período de ronda.', '',
              'Para el kernel numérico se define 1 Op=actualizar suma/anillo y calcular64*p-suma_previa. No cuenta la contabilidad ni decisión. Baseline requiere 9 instrucciones aritméticas mínimas (6 ADD, 3 ADD/SUB) y shift 4; a 2 ciclos/instrucción sus techos son 25 MHz/18 y 25 MHz/8. Window acepta una actualización cada 2 ciclos, techo 25 MHz/2.', '',
              'El límite de datos software es teórico: puerto B de 32 bits, una transferencia/ciclo => 100 MB/s; leer y escribir una palabra => 8 B/Op, intensidad 0,125. En el acelerador, lectura y escritura de 8 bits concurrentes => 50 MB/s agregados; 2 B/Op, intensidad 0,5. Excluye el puerto de instrucciones, actividad MMIO y burbujas. Es una cota de ancho de banda de puertos, NO una medición física. El punto medido del kernel usa únicamente ticks posteriores al calentamiento de 64 precios; incluye MMIO/control atribuido al kernel y por eso queda bajo el techo. Las comparaciones de aplicación utilizan siempre la operación completa y sus ciclos activos.', '',
              '## Selección y límites', '',
              'Window se recomienda para la prueba física: conserva resultado financiero, reduce ciclos y cabe a 25 MHz. No hay ventaja económica atribuible al acelerador en práctica porque todas las variantes cumplen el deadline. Baseline ofrece mayor margen de área y queda disponible como respaldo. Fmax es estático postruteo; el reloj real configurado no cambia.', '',
              'La estrategia seleccionada es exploratoria. Segunda mitad reiniciada: 9.181; alternancia extrema: 64. No demuestra rentabilidad en las series ocultas. Pendientes: conexión realSPI, reinicio por ronda, maestra, resultados competitivos, Windows y defensa de todos los integrantes.']
    (ROOT/'docs/resultados.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
