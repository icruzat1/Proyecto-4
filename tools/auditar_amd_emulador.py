"""Contrasta assembly y referencia en dos escalas del ejemplo AMD de 20.000 ticks.

El emulador RV32E es independiente de la simulación del banco Python. No es
una simulación RTL ni una prueba de la placa o de la FPGA maestra física.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'strategy'))
from assemble import assemble
from emulate import Machine
from ancla import AnclaTrader
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader

OUT = ROOT/'evidence/competition/amd_2022_enero'
MODELOS = [('Ancla', 'trade_ancla.s', 'baseline', AnclaTrader),
           ('Swing v2', 'trade_swing30_v2.s', 'window', Swing30V2Trader),
           ('Swing v2.1', 'trade_swing30_v2_1.s', 'window', Swing30V21Trader),
           ('Swing v3', 'trade_swing30_v3.s', 'window', Swing30V3Trader),
           ('Swing v3.1', 'trade_swing30_v3_1.s', 'window', Swing30V31Trader)]


def main():
    path = OUT/'precios_AMD_3ene2022_20000_ticks.csv'
    with path.open(newline='', encoding='utf-8') as f:
        data = list(csv.DictReader(f))
    assert len(data) == 20000 and [int(r['tick']) for r in data] == list(range(20000))
    inp_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    completed = []
    for scale in ('dolar_redondeado', 'inicio128_banda50'):
        prices = [int(r[scale]) for r in data]
        for name, filename, hardware, cls in MODELOS:
            source = ROOT/'sw'/filename
            source_bytes = source.read_bytes()
            m = Machine(assemble(source_bytes.decode('utf-8')), hardware)
            ref = cls()
            highest = 0
            for tick, price in enumerate(prices):
                expected = ref.receive(price)
                got, steps = m.receive(price)
                highest = max(highest, steps)
                account = (ref.account.cash, ref.account.shares)
                if got != expected or (m.reg[2], m.reg[3]) != account:
                    raise RuntimeError(f'{name} {scale}, tick {tick}: '
                                       f'decisión {got}/{expected}, '
                                       f'cartera {(m.reg[2],m.reg[3])}/{account}')
            if source.read_bytes() != source_bytes:
                raise RuntimeError(f'{filename} cambió durante la prueba.')
            completed.append(dict(estrategia=name, escala=scale, ticks=len(prices),
                patrimonio=ref.account.cash+ref.account.shares*prices[-1],
                ordenes=ref.account.orders, max_instrucciones=highest,
                assembly_sha256=hashlib.sha256(source_bytes).hexdigest(),
                decisiones_y_cartera='coinciden por tick'))
            print(f'PASS {scale} {name}: 20.000 ticks, patrimonio '
                  f'{completed[-1]["patrimonio"]}', flush=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != inp_sha:
        raise RuntimeError('La serie cambió durante la prueba.')
    (OUT/'emulador.json').write_text(json.dumps(dict(
        serie=path.relative_to(ROOT).as_posix(), sha256=inp_sha,
        ejecuciones=completed, advertencia='Emulador RV32E; no equivale a RTL ni a prueba física.'),
        ensure_ascii=False, indent=2)+'\n')


if __name__ == '__main__':
    main()
