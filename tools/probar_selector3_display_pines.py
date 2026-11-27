#!/usr/bin/env python3
"""Prueba A/S2/S3 y SPI en los pines extraídos del bitstream definitivo."""
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import project
from assemble import assemble
from comparar_practicas import leer_practica
from generar_selector3 import generar
from probar_selector3_pines import run, vector

ROOT = project.ROOT
IMAGE = ROOT / 'evidence/synthesis/selector3_display/candidata'
EVIDENCE = ROOT / 'evidence/competition/selector3_display'
BUILD = ROOT / 'build/selector3_display/pines'
START, COUNT = 9056, 400


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((IMAGE / 'resources.json').read_text())
    binary = (IMAGE / 'trade.bin').read_bytes()
    if (manifest['variant'] != 'selector3_display' or
            hashlib.sha256(binary).hexdigest() != manifest['bitstream_sha256']):
        raise ValueError('La imagen no coincide con el manifiesto.')
    source = generar((ROOT / 'sw/trade_ancla.s').read_text(),
                     (ROOT / 'sw/trade_swing30_v2.s').read_text(),
                     (ROOT / 'sw/trade_swing30_v3.s').read_text())
    words = assemble(source)
    expected_hex = '\n'.join(words + ['00000000'] * (512 - len(words))) + '\n'
    if (IMAGE / 'trade.hex').read_text() != expected_hex:
        raise ValueError('El firmware de la imagen no coincide con las estrategias actuales.')
    asc, raw, net = (BUILD / name for name in ('selector.asc', 'selector_raw.v', 'selector_net.v'))
    run([project.tool('iceunpack'), str(IMAGE / 'trade.bin'), str(asc)], BUILD / 'iceunpack.log')
    raw.write_text(run([project.tool('icebox_vlog'), '-s', '-l', '-d', 'vq100', str(asc)],
                       BUILD / 'icebox_vlog.log'))
    script = (f'read_verilog {raw.relative_to(ROOT).as_posix()}; proc; '
              f'write_verilog -noattr {net.relative_to(ROOT).as_posix()}')
    run([project.tool('yosys'), '-Q', '-q', '-p', script], BUILD / 'netlist.log')
    executable = BUILD / 'selector_display.vvp'
    run([project.tool('iverilog'), '-g2012', '-s', 'tb_selector3_display_pines',
         f'-Ptb_selector3_display_pines.NTICKS={COUNT}', '-o', str(executable),
         project.cells_model(), str(net), 'tb/tb_selector3_display_pines.sv'], BUILD / 'iverilog.log')

    prices = leer_practica()[START:START + COUNT]
    cases = [('sw1_ancla_A', 1, 2, 'A'), ('sw2_v2_S2', 2, 4, 'S2'), ('sw3_v3_S3', 4, 2, 'S3')]
    records, vectors = [], {}
    for name, switches, after, display in cases:
        path = EVIDENCE / (name + '.csv')
        equity = vector(prices, switches, path)
        with path.open(newline='', encoding='ascii') as stream:
            vectors[switches] = list(csv.DictReader(stream))
        records.append(dict(prueba=name, ticks=COUNT, primer_tick_archivo=START,
                            patrimonio=equity, inicial=switches, pantalla=display,
                            cambio_en_tick=100, posterior=after,
                            sha256_vector=hashlib.sha256(path.read_bytes()).hexdigest()))
    different = [i for i, (v2, v3) in enumerate(zip(vectors[2], vectors[4]))
                 if v2['next_decision'] != v3['next_decision']]
    if not different or different[0] >= COUNT - 1:
        raise RuntimeError('El tramo no distingue una respuesta observable de v2 y v3.')

    def run_case(record):
        name = record['prueba']
        output = run([project.tool('vvp'), str(executable),
                      '+serie=' + (EVIDENCE / (name + '.csv')).relative_to(ROOT).as_posix(),
                      '+switches=' + str(record['inicial']), '+release_ns=8000',
                      '+change_tick=100', '+after=' + str(record['posterior'])],
                     EVIDENCE / (name + '.log'))
        if f'PASS {COUNT}/{COUNT} respuestas, LEDs, displays' not in output:
            raise RuntimeError(f'La prueba de pines no confirmó {name}.')
        print(name, output.strip(), flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run_case, records))
    for record in records:
        record['primer_tick_decision_diferente_v2_v3'] = different[0]
    (EVIDENCE / 'pines.json').write_text(json.dumps(records, indent=2) + '\n')
    print(f'Versiones v2 y v3 diferenciadas en tick {different[0]}; salida SPI al siguiente tick.')


if __name__ == '__main__':
    main()
