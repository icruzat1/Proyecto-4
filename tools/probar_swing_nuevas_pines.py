#!/usr/bin/env python3
"""Comprueba por SPI los bitstreams .1 y sus variantes de espera 384."""
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import project
from assemble import assemble
from comparar_practicas import leer_practica
from probar_selector3_pines import run
from reference import simulate_trader
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v2_1_t384 import Swing30V21T384
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader
from swing30_v3_1_t384 import Swing30V31T384

ROOT = project.ROOT
OUT = ROOT / 'evidence/competition/mejoras_cinco/pines'
BUILD = ROOT / 'build/mejoras_tres/pines'
COUNT = 400
CASES = [
    ('swing30_v2_1', Swing30V21Trader, Swing30V2Trader, 1408),
    ('swing30_v3_1', Swing30V31Trader, Swing30V3Trader, 1408),
    ('swing30_v2_1_t384', Swing30V21T384, Swing30V21Trader, 224),
    ('swing30_v3_1_t384', Swing30V31T384, Swing30V31Trader, 224),
]


def check_case(case, all_prices):
    name, cls, baseline, start = case
    work = BUILD / name
    work.mkdir(parents=True, exist_ok=True)
    image = ROOT / 'evidence/synthesis' / name / 'experimental'
    manifest = json.loads((image / 'resources.json').read_text())
    binary = (image / 'trade.bin').read_bytes()
    if (manifest['variant'] != name or len(binary) != manifest['bitstream_bytes'] or
            hashlib.sha256(binary).hexdigest() != manifest['bitstream_sha256']):
        raise RuntimeError(f'Imagen o manifiesto incorrectos para {name}')
    words = assemble((ROOT / 'sw' / f'trade_{name}.s').read_text())
    expected = '\n'.join(words + ['00000000'] * (512-len(words))) + '\n'
    if (image / 'trade.hex').read_text() != expected:
        raise RuntimeError(f'Firmware distinto en {name}')
    prices = all_prices[start:start+COUNT]
    _, rows = simulate_trader(prices, cls(), trace=True)
    _, base_rows = simulate_trader(prices, baseline(), trace=True)
    different = [i for i,(a,b) in enumerate(zip(rows,base_rows)) if a['next_decision'] != b['next_decision']]
    if not different or different[0] >= COUNT-1:
        raise RuntimeError(f'El tramo no distingue {name} de su base')
    vector = OUT / f'{name}.csv'
    with vector.open('w', newline='', encoding='ascii') as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    asc, raw, net = (work / n for n in ('chip.asc','chip_raw.v','chip_net.v'))
    run([project.tool('iceunpack'), str(image/'trade.bin'), str(asc)],work/'iceunpack.log')
    raw.write_text(run([project.tool('icebox_vlog'),'-s','-l','-d','vq100',str(asc)],work/'icebox_vlog.log'))
    script = f'read_verilog {raw.relative_to(ROOT).as_posix()}; proc; write_verilog -noattr {net.relative_to(ROOT).as_posix()}'
    run([project.tool('yosys'),'-Q','-q','-p',script],work/'netlist.log')
    executable=work/'pines.vvp'
    run([project.tool('iverilog'),'-g2012','-s','tb_candidata_practica_pines',
         f'-Ptb_candidata_practica_pines.NTICKS={COUNT}','-o',str(executable),
         project.cells_model(),str(net),'tb/tb_candidata_practica_pines.sv'],work/'iverilog.log')
    output=run([project.tool('vvp'),str(executable),'+serie='+vector.relative_to(ROOT).as_posix()], OUT/(name+'.log'))
    if f'PASS {COUNT}/{COUNT} respuestas SPI' not in output:
        raise RuntimeError(f'Prueba de pines incompleta: {name}')
    print(name,'PASS',COUNT,'respuestas; primera diferencia',different[0],flush=True)
    return dict(version=name,ticks=COUNT,origen_inicio=start,origen_fin=start+COUNT-1,
                primer_tick_decision_distinta=different[0],diferencias=len(different),
                patrimonio=rows[-1]['equity'],vector_sha256=hashlib.sha256(vector.read_bytes()).hexdigest(),
                bitstream_sha256=manifest['bitstream_sha256'])


def main():
    OUT.mkdir(parents=True,exist_ok=True);BUILD.mkdir(parents=True,exist_ok=True)
    prices=leer_practica()
    with ThreadPoolExecutor(max_workers=4) as pool:
        records=list(pool.map(lambda case:check_case(case,prices),CASES))
    (OUT/'resumen.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
