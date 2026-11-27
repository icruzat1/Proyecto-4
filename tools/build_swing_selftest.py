"""Build the 288-frame self-test and simulate pins of both packed HX1K images."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import random
import subprocess

import project
from channel100r import ReserveTrader
from reference import simulate_trader
from swing import SwingTrader
from swing21 import ExperimentalTrader
from ancla import AnclaTrader
from swing30 import Swing30Trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader
from swing30_protected import ProtectedSwing30Trader
from assemble import assemble

ROOT = project.ROOT


def run(name, arguments):
    completed = subprocess.run([project.tool(name), *map(str, arguments)], cwd=ROOT,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if completed.returncode:
        raise RuntimeError(completed.stdout[-3000:])
    return completed.stdout


def fixture(test, trader, practica_ancla=False):
    if trader is AnclaTrader and practica_ancla:
        from comparar_practicas import leer_practica
        # El tramo contiene compras parciales y dos ventas en varios lotes.
        prices = leer_practica()[4672:4960]
    elif trader is Swing30V3Trader:
        from comparar_practicas import leer_practica
        # En esta secuencia la v3 vende al devolver parte de una subida de 18.
        prices = leer_practica()[9072:9360]
    elif trader is Swing30V2Trader:
        from comparar_practicas import leer_practica
        # El banco de 288 tramas incluye un refuerzo aplazado y una compra parcial.
        prices = leer_practica()[320:608]
    elif trader is AnclaTrader:
        prices = ([128]*4 + [116]*6 + [164]*8 + [8]*16 + [20]*3 + [24]*24
                  + [120]*180 + [105]*22 + [155]*25)
    elif trader is ProtectedSwing30Trader:
        rng = random.Random(3)
        price = 100
        prices = []
        for _ in range(288):
            price = max(1, min(255, price + rng.choice((-5, -3, -2, -1, 0, 0, 1, 2, 3, 5))))
            prices.append(price)
    elif trader is ReserveTrader:
        prices = list(range(100, 120)) + [119] * 10 + [80] * 10 + [2] * 100 + [60] * 148
    elif trader is Swing30Trader:
        # Four fills at 32. The sale triggered at 96 executes on the next tick.
        prices = [32] * 70 + [94, 95, 96, 108, 120, 124, 126] + [130] * 211
    else:
        prices = [40] * 64 + [33, 32, 33, 34, 34, 34, 34, 34, 42, 42, 42, 42, 42]
        prices += [35, 32, 34, 35, 35, 12, 12, 12, 12, 12, 12, 24, 38, 50, 59, 60] + [60] * 8
        prices += [40] * (288 - len(prices))
    _, rows = simulate_trader(prices, trader(), trace=True)
    if trader is AnclaTrader and practica_ancla:
        operaciones = [(r['tick'], r['price'], r['decision'], r['shares'])
                       for r in rows if r['decision'] != '00']
        esperadas = [(30, 74, '7f', 63), (33, 73, '5f', 94),
                     (150, 91, 'bf', 31), (187, 77, '7f', 94),
                     (189, 74, '4c', 106), (230, 92, 'bf', 43),
                     (266, 94, 'ab', 0)]
        if operaciones != esperadas or rows[-1]['cash'] != 12872:
            raise RuntimeError('Las operaciones de control de Ancla difieren de la práctica.')
    elif trader is Swing30V3Trader:
        operaciones = [(r['tick'], r['price'], r['decision'], r['shares'])
                       for r in rows if r['decision'] != '00']
        if operaciones != [(126, 146, '7f', 63), (286, 156, 'bf', 0)] or rows[-1]['cash'] != 10620:
            raise RuntimeError('La compra y la salida por retroceso de la autoprueba v3 difieren.')
    elif trader is Swing30V2Trader:
        operaciones = [(r['tick'], r['decision'], r['shares']) for r in rows if r['decision'] != '00']
        if (len(rows) != 288 or rows[-1]['cash'] != 10722
                or operaciones != [(71, '7f', 63), (73, '7f', 79), (79, 'bf', 16), (80, '90', 0)]):
            raise RuntimeError('El tramo de práctica difiere de las operaciones de control de Swing30 v2.')
    elif trader is AnclaTrader:
        checkpoints = [(r['cash'], r['shares']) for r in (rows[7], rows[17], rows[36], rows[-1])]
        if checkpoints != [(3035, 60), (12870, 0), (3970, 1008), (91208, 0)]:
            raise RuntimeError('El vector debe cubrir reserva, acumulación y venta en varios lotes.')
    elif trader is ProtectedSwing30Trader:
        _, baseline = simulate_trader(prices, Swing30Trader(), trace=True)
        differences = [i for i, (a, b) in enumerate(zip(rows, baseline))
                       if a['next_decision'] != b['next_decision']]
        if differences != [255, 284] or rows[-1]['cash'] != 10774:
            raise RuntimeError('El vector no cubre la protección de caja.')
    elif trader is ReserveTrader:
        holdings = [rows[i]['shares'] for i in (29, 39, 139, 287)]
        if holdings != [90, 0, 3488, 0] or rows[-1]['cash'] != 209001:
            raise RuntimeError('El vector debe activar la reserva, recomprar y liquidar.')
    elif max(r['shares'] for r in rows) != 252 or rows[-1]['shares'] != 0:
        raise RuntimeError('El vector no cubre el máximo de acciones y la liquidación.')
    if trader is Swing30Trader:
        executed = [(r['tick'], r['decision']) for r in rows if r['decision'] != '00']
        expected = [(tick, '7f') for tick in range(65, 69)] + [(tick, 'bf') for tick in range(73, 77)]
        if executed != expected or rows[-1]['cash'] != 32010:
            raise RuntimeError('La serie de control swing30 difiere del cálculo de las ocho órdenes.')
    if trader is ExperimentalTrader:
        buys = [r['tick'] for r in rows if int(r['decision'], 16) & 0xc0 == 0x40]
        sales = [r['tick'] for r in rows if int(r['decision'], 16) & 0x80]
        _, old_rows = simulate_trader(prices, SwingTrader(), trace=True)
        changed = [r['tick'] for r, old in zip(rows, old_rows) if r['decision'] != old['decision']]
        if (buys != list(range(68, 72)) or sales != list(range(91, 95))
                or rows[-1]['cash'] != 16449 or len(changed) != 12 or changed[0] != 73):
            raise RuntimeError('El vector swing21 no coincide con el comportamiento esperado.')
    with (test/'spi.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['tick', 'price', 'decision', 'next_decision', 'cash', 'shares', 'equity'])
        for r in rows:
            writer.writerow(r[k] for k in ('tick', 'price', 'decision', 'next_decision', 'cash', 'shares', 'equity'))
    with (test/'precios.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['tick', 'price'])
        writer.writerows((r['tick'], r['price']) for r in rows)
    vector = [f'{r["price"]:02x}{r["decision"]}' for r in rows] + ['0000'] * (512 - len(rows))
    (test/'spi.hex').write_text('\n'.join(vector) + '\n')


def pins(build, test, kind, binary, top, bench, parameters):
    # Extract from the packed deliverable, including the initial BRAM contents.
    asc = build/(kind + '.asc')
    raw = build/(kind + '_raw.v')
    net = build/(kind + '_net.v')
    executable = build/(kind + '.vvp')
    run('iceunpack', [binary, asc])
    raw.write_text(run('icebox_vlog', ['-s', '-l', '-d', 'vq100', asc]))
    run('yosys', ['-Q', '-q', '-p', f'read_verilog {raw}; proc; write_verilog -noattr {net}'])
    run('iverilog', ['-g2012', '-s', top, *parameters, '-o', executable, project.cells_model(), net, bench])
    result = run('vvp', [executable])
    if 'PASS' not in result:
        raise RuntimeError(result)
    (test/(kind + '_pines.log')).write_text(result)
    print(result.splitlines()[-2], flush=True)


def main():
    import os
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=('ancla', 'swing', 'swing21', 'swing30', 'swing30_v2', 'swing30_v3', 'swing30p', 'channel100r'), default='swing')
    parser.add_argument('--practica-ancla', action='store_true',
                        help='Usa 288 precios de practica.csv para generar otra autoprueba de Ancla.')
    args = parser.parse_args()
    variant = args.variant
    if args.practica_ancla and variant != 'ancla':
        parser.error('--practica-ancla requiere --variant ancla.')
    build = Path('build') / variant / ('pines_practica' if args.practica_ancla else 'pines')
    test = Path('evidence/selftest') / ('ancla_practica' if args.practica_ancla else variant)
    image = Path('evidence/synthesis') / variant / ('experimental' if variant == 'swing21' else 'candidata')
    trader = project.TRADERS[variant]
    build.mkdir(parents=True, exist_ok=True)
    test.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((image/'resources.json').read_text())
    binary_data = (image/'trade.bin').read_bytes()
    if manifest['variant'] != variant or hashlib.sha256(binary_data).hexdigest() != manifest['bitstream_sha256'] or len(binary_data) != manifest['bitstream_bytes']:
        raise RuntimeError('La imagen de competencia no coincide con su manifiesto.')
    if trader is ReserveTrader:
        project.BUILD = ROOT / build
        project.assemble_firmware(args)
        expected_hex = (build/'trade.hex').read_text()
    else:
        words = assemble(Path(f'sw/trade_{variant}.s').read_text())
        expected_hex = '\n'.join(words + ['00000000'] * (512 - len(words))) + '\n'
    if (image/'trade.hex').read_text() != expected_hex:
        raise RuntimeError('El HEX de competencia no coincide con el assembly de la variante.')
    fixture(test, trader, practica_ancla=args.practica_ancla)
    pcf = build/'led.pcf'
    pcf.write_text('\n'.join(line for line in Path('goboard.pcf').read_text().splitlines()
                              if line.startswith(('set_io i_Clk ', 'set_io o_LED['))) + '\n')
    top_json, top_asc = build/'selftest.json', build/'selftest.asc'
    local_top = build/'selftest_top.v'
    template = Path('tb/selftest_top.v').read_text()
    local_top.write_text(template.replace('evidence/synthesis/filtered/candidata/', f'{image}/')
                         .replace('evidence/selftest/filtered/', f'{test}/'))
    (test/'selftest_top.v').write_text(local_top.read_text())
    define = project.VARIANTS[variant][1]
    define_arg = f'-D {define} ' if define else ''
    synth = run('yosys', ['-p', f'read_verilog {define_arg}rtl/*.v rtl/espino_core/*.v {local_top}; '
                          f'synth_ice40 -top selftest_top -json {top_json}'])
    (test/'synthesis.log').write_text(synth)
    route = run('nextpnr-ice40', ['--hx1k', '--package', 'vq100', '--freq', '25', '--json',
                                  top_json, '--pcf', pcf, '--asc', top_asc])
    (test/'place_route.log').write_text(route)
    binary = test/'test.bin'
    run('icepack', [top_asc, binary])
    pins(build, test, 'autoprueba', binary, 'tb_led', 'evidence/selftest/activity/tb_led.sv', [])
    pins(build, test, 'competencia', image/'trade.bin', 'tb_competencia_pines', 'tb/tb_competencia_pines.sv',
         ['-Ptb_competencia_pines.NTICKS=288', f'-Ptb_competencia_pines.SERIE="{test}/spi.csv"'])
    cells = json.loads(top_json.read_text())['modules']['selftest_top']['cells'].values()
    types = [cell['type'] for cell in cells]
    utilization = re.search(r'ICESTORM_LC:\s+(\d+)/\s*(\d+)', route)
    metadata = dict(variant=variant, physical_test=False, lut4=types.count('SB_LUT4'),
                    bram=types.count('SB_RAM40_4K'), logic_cells=int(utilization[1]),
                    bitstream_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                    bitstream_bytes=binary.stat().st_size, ticks=288,
                    fmax_mhz=float(re.findall(r'Max frequency for clock .*?: ([0-9.]+) MHz', route)[-1]),
                    spi_vector_sha256=hashlib.sha256((test/'spi.hex').read_bytes()).hexdigest(),
                    competition_sha256=hashlib.sha256((image/'trade.bin').read_bytes()).hexdigest())
    (test/'resources.json').write_text(json.dumps(metadata, indent=2) + '\n')


if __name__ == '__main__':
    main()
