#!/usr/bin/env python3
"""Comprueba los tres pulsadores y SPI en el bitstream del selector3."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import project
from assemble import assemble
from comparar_practicas import leer_practica
from generar_selector3 import generar
from reference import simulate_trader
from selector3 import Selector3Trader

ROOT = project.ROOT
BUILD = ROOT / 'build/selector3/pines'
EVIDENCE = ROOT / 'evidence/competition/selector3'
IMAGE = ROOT / 'evidence/synthesis/selector3/candidata'


def run(command, log):
    result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log.write_text(result.stdout, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stdout[-3000:])
    return result.stdout


def vector(prices, switches, path):
    _, rows = simulate_trader(prices, Selector3Trader(switches), trace=True)
    with path.open('w', newline='', encoding='ascii') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    return rows[-1]['equity']


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((IMAGE / 'resources.json').read_text())
    image = (IMAGE / 'trade.bin').read_bytes()
    if manifest['variant'] != 'selector3' or hashlib.sha256(image).hexdigest() != manifest['bitstream_sha256']:
        raise ValueError('La imagen no coincide con el manifiesto del selector.')
    source = generar((ROOT / 'sw/trade_ancla.s').read_text(),
                     (ROOT / 'sw/trade_swing30_v2.s').read_text(),
                     (ROOT / 'sw/trade_swing30_v3.s').read_text())
    words = assemble(source)
    expected_hex = '\n'.join(words + ['00000000'] * (512 - len(words))) + '\n'
    if (IMAGE / 'trade.hex').read_text() != expected_hex:
        raise ValueError('La imagen no corresponde a las fuentes actuales.')

    asc, raw, net = (BUILD / name for name in ('selector.asc', 'selector_raw.v', 'selector_net.v'))
    run([project.tool('iceunpack'), str(IMAGE / 'trade.bin'), str(asc)], BUILD / 'iceunpack.log')
    raw.write_text(run([project.tool('icebox_vlog'), '-s', '-l', '-d', 'vq100', str(asc)],
                       BUILD / 'icebox_vlog.log'))
    raw_relative = raw.relative_to(ROOT).as_posix()
    net_relative = net.relative_to(ROOT).as_posix()
    script = f'read_verilog {raw_relative}; proc; write_verilog -noattr {net_relative}'
    run([project.tool('yosys'), '-Q', '-q', '-p', script], BUILD / 'netlist.log')
    executable = BUILD / 'selector.vvp'
    run([project.tool('iverilog'), '-g2012', '-s', 'tb_selector3_pines', '-o', str(executable),
         project.cells_model(), str(net), 'tb/tb_selector3_pines.sv'], BUILD / 'iverilog.log')

    prices = leer_practica()[4672:4960]
    results = []
    for name, switches, after in [('sw1_ancla', 1, 2), ('sw2_swing_v2', 2, 4),
                                  ('sw3_swing_v3', 4, 2)]:
        path = EVIDENCE / (name + '.csv')
        equity = vector(prices, switches, path)
        log = EVIDENCE / (name + '.log')
        output = run([project.tool('vvp'), str(executable), '+serie=' + path.relative_to(ROOT).as_posix(),
                      '+switches=' + str(switches), '+release_ns=8000',
                      '+change_tick=100', '+after=' + str(after)], log)
        if 'PASS 288/288 respuestas' not in output:
            raise RuntimeError('La prueba de pines no confirmó las 288 respuestas.')
        results.append(dict(prueba=name, ticks=len(prices), patrimonio=equity,
                            inicial=switches, cambio_en_tick=100, posterior=after,
                            sha256_vector=hashlib.sha256(path.read_bytes()).hexdigest()))
        print(name, output.strip())
    (EVIDENCE / 'pines.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
