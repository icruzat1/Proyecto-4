#!/usr/bin/env python3
"""Prueba pines con un tramo donde Swing v2 y v3 emiten órdenes distintas."""
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import project
from assemble import assemble
from comparar_practicas import leer_practica
from generar_selector3 import generar
from probar_selector3_pines import IMAGE, EVIDENCE, run, vector

ROOT = project.ROOT
BUILD = ROOT / 'build/selector3/pines_diferencias'
START, COUNT = 9056, 400


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((IMAGE / 'resources.json').read_text())
    image = (IMAGE / 'trade.bin').read_bytes()
    if manifest['variant'] != 'selector3' or hashlib.sha256(image).hexdigest() != manifest['bitstream_sha256']:
        raise ValueError('La imagen no coincide con el manifiesto del selector3.')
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
    script = (f'read_verilog {raw.relative_to(ROOT).as_posix()}; proc; '
              f'write_verilog -noattr {net.relative_to(ROOT).as_posix()}')
    run([project.tool('yosys'), '-Q', '-q', '-p', script], BUILD / 'netlist.log')
    executable = BUILD / 'selector400.vvp'
    run([project.tool('iverilog'), '-g2012', '-s', 'tb_selector3_pines',
         f'-Ptb_selector3_pines.NTICKS={COUNT}', '-o', str(executable),
         project.cells_model(), str(net), 'tb/tb_selector3_pines.sv'], BUILD / 'iverilog.log')

    prices = leer_practica()[START:START + COUNT]
    cases = [('sw2_diferencia_v2', 2, 4), ('sw3_diferencia_v3', 4, 2)]
    records, rows = [], []
    for name, switches, after in cases:
        path = EVIDENCE / (name + '.csv')
        equity = vector(prices, switches, path)
        with path.open(newline='', encoding='ascii') as stream:
            rows.append(list(csv.DictReader(stream)))
        records.append(dict(prueba=name, ticks=COUNT, primer_tick_archivo=START,
                            patrimonio=equity, inicial=switches, cambio_en_tick=100,
                            posterior=after, sha256_vector=hashlib.sha256(path.read_bytes()).hexdigest()))
    different = [i for i, (v2, v3) in enumerate(zip(*rows))
                 if v2['next_decision'] != v3['next_decision']]
    if not different or different[0] >= COUNT - 1:
        raise RuntimeError('El tramo no prueba una diferencia observable entre v2 y v3.')

    def run_case(record):
        name = record['prueba']
        output = run([project.tool('vvp'), str(executable),
                      '+serie=' + (EVIDENCE / (name + '.csv')).relative_to(ROOT).as_posix(),
                      '+switches=' + str(record['inicial']), '+release_ns=8000',
                      '+change_tick=100', '+after=' + str(record['posterior'])],
                     EVIDENCE / (name + '.log'))
        if f'PASS {COUNT}/{COUNT} respuestas' not in output:
            raise RuntimeError(f'La prueba de {name} no confirmó las {COUNT} respuestas.')
        print(name, output.strip(), flush=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run_case, records))
    for record in records:
        record['primer_tick_decision_distinta'] = different[0]
        record['cantidad_decisiones_distintas'] = len(different)
    (EVIDENCE / 'pines_diferencias.json').write_text(json.dumps(records, indent=2) + '\n')
    print(f'Primera decisión distinta: tick {different[0]} del vector, '
          f'observable por SPI en el siguiente tick.')


if __name__ == '__main__':
    main()
