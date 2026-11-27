"""Audita selección, precios, carteras y emulador del ensayo AMD."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'evidence/competition/amd_2022_enero'
sys.path.insert(0, str(ROOT/'tools'))
from comparar_amd_enero_2022 import MODELOS, SHA_SUBCONJUNTO, convertir, medir


def main():
    raw_path = OUT/'amd_2022_enero_abril.csv.gz'
    assert hashlib.sha256(raw_path.read_bytes()).hexdigest() == SHA_SUBCONJUNTO
    raw = pd.read_csv(raw_path, compression='gzip', parse_dates=['timestamp_utc'])
    assert raw.timestamp_utc.is_monotonic_increasing and not raw.timestamp_utc.duplicated().any()
    raw['ny'] = raw.timestamp_utc.dt.tz_convert('America/New_York')
    with (OUT/'rondas.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 41*3*5
    groups = defaultdict(list)
    for row in rows:
        assert int(row['ticks']) == 20000 and int(row['sesiones']) == 52
        groups[(int(row['id']), row['tipo'], row['escala'])].append(row)
    assert len(groups) == 41*3
    assert all(len(v) == 5 and {r['estrategia'] for r in v} == {n for n,_ in MODELOS}
               for v in groups.values())
    sampled = {k[0]: v[0] for k,v in groups.items() if k[1]=='sorteada'}
    assert len(sampled) == 40
    assert set(Counter(r['fecha'] for r in sampled.values()).values()) == {2}
    assert all(0 <= int(r['minuto_inicio']) <= 280 for r in sampled.values())
    index = {stamp.isoformat(): i for i,stamp in enumerate(raw.ny)}
    # Recalcular las cinco carteras en cuatro inicios previamente definidos y
    # las tres escalas, sin seleccionar casos según el patrimonio observado.
    verified = 0
    for number in (0,1,20,40):
        for scale in ('dolar_redondeado','inicio128_banda25','inicio128_banda50'):
            kind = 'referencia_3_enero_apertura' if number == 0 else 'sorteada'
            items = groups[(number,kind,scale)]
            first = items[0]
            assert all(r['inicio_ny']==first['inicio_ny'] and r['fin_ny']==first['fin_ny']
                       and r['banco']==first['banco'] for r in items)
            pos = index[first['inicio_ny']]
            window = raw.iloc[pos:pos+20000]
            assert len(window)==20000 and window.ny.iloc[-1].isoformat()==first['fin_ny']
            assert window.ny.dt.date.nunique()==52
            prices, clipped = convertir(window.close_usd.to_numpy(dtype=float),scale)
            assert clipped==int(first['limite_bytes'])
            assert prices[0]==int(first['precio_inicial_byte'])
            assert prices[-1]==int(first['precio_final_byte'])
            for (name,cls), actual in zip(MODELOS,items):
                assert name == actual['estrategia']
                v = medir(prices,cls)
                for col in ('patrimonio','ordenes','comisiones','caida_pct','caja','acciones'):
                    assert float(actual[col]) == float(v[col]), (number, scale, name, col)
            verified += 1
    with (OUT/'precios_AMD_3ene2022_20000_ticks.csv').open(newline='') as f:
        control = list(csv.DictReader(f))
    assert len(control)==20000 and [int(r['tick']) for r in control]==list(range(20000))
    assert control[0]['fecha_hora_ny']=='2022-01-03T09:30:00-05:00'
    assert control[-1]['fecha_hora_ny']=='2022-03-17T11:19:00-04:00'
    info=json.loads((OUT/'emulador.json').read_text())
    assert len(info['ejecuciones'])==10
    assert all(r['ticks']==20000 and r['decisiones_y_cartera']=='coinciden por tick'
               for r in info['ejecuciones'])
    for r in info['ejecuciones']:
        original=groups[(0,'referencia_3_enero_apertura',r['escala'])]
        expected=next(x for x in original if x['estrategia']==r['estrategia'])
        assert int(expected['patrimonio'])==r['patrimonio']
        assert int(expected['ordenes'])==r['ordenes']
    print(f'PASS: 40 inicios, 615 carteras, {verified} ventanas recalculadas y 10 emulaciones verificadas.')


if __name__ == '__main__':
    main()
