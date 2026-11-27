"""Fuentes con revisión fija y reserva no solapada para las pruebas de 23K."""
import argparse
import csv
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from fuentes_feedback23 import sessions
from identificar_practica_meta import EVIDENCE, OUT, series_by_session, write_csv

PRIOR = EVIDENCE / 'feedback_23k'
MARKETS = ('AAPL', 'AMD', 'META', 'NFLX')


def raw_markets(folder):
    manifests = json.loads((PRIOR/'fuentes_suplemento.json').read_text())
    for m in manifests:
        market = m['mercado']
        path = folder/f'hf_{market}.parquet'
        if hashlib.sha256(path.read_bytes()).hexdigest() != m['sha256']:
            raise ValueError(path)
        d = pd.read_parquet(path, columns=['ts', 'volume', 'close'])
        yield market, path.name, d.loc[d.volume > 0].set_index('ts').close

    originals = json.loads((PRIOR/'fuentes.json').read_text())
    for _, _, _, size, blob, name in originals:
        p = folder/name
        raw = p.read_bytes()
        if len(raw) != size or hashlib.sha1(f'blob {size}\0'.encode() + raw).hexdigest() != blob:
            raise ValueError(name)
        del raw
        if name == 'panel.parquet':
            df = pd.read_parquet(p, columns=['timestamp', 'symbol', 'close'])
            for m in ('AAPL', 'NFLX'):
                yield m, name, df.loc[df.symbol == m].set_index('timestamp').close
        elif name == 'AMD.parquet':
            df = pd.read_parquet(p, columns=['timestamp', 'close']).reset_index()
            yield 'AMD', name, df.set_index('timestamp').close
        else:
            df = pd.read_parquet(p, columns=['BarDateTime', 'LastTradePrice', 'TotalTrades'])
            m = name.split('.')[0]
            yield 'META' if m == 'FB' else m, name, df.loc[df.TotalTrades>0].set_index('BarDateTime').LastTradePrice


def day_ranges():
    blocks = {m: set() for m in MARKETS}
    for file in ('bloques_nuevos.csv', 'moviles.csv', 'rondas.csv'):
        with (PRIOR/file).open() as stream:
            for row in csv.DictReader(stream):
                if row['inicio'] and row['mercado'] in blocks:
                    blocks[row['mercado']].add((date.fromisoformat(row['inicio']), date.fromisoformat(row['fin'])))
    for row in pd.read_csv(OUT/'calibracion_practicas.csv').itertuples():
        blocks[row.mercado].add((date.fromisoformat(row.desde[:10]), date.fromisoformat(row.hasta[:10])))
    return blocks


def reserve(folder):
    # Prefer a single source per interval. Alternate providers may fill unused dates.
    excluded = day_ranges()
    candidates = {m: [] for m in MARKETS}
    for market, source, series in raw_markets(folder):
        _, s, _ = next(series_by_session(source, series, False))
        dates = s.index.tz_convert('America/New_York').tz_localize(None).to_numpy(dtype='datetime64[D]')
        days, starts = np.unique(dates, return_index=True)
        starts = np.r_[starts, len(s)]
        obs = {day.item(): (starts[i], starts[i+1]) for i, day in enumerate(days)}
        calendar = sessions(days[0].item(), days[-1].item())
        current = []
        for day in calendar:
            if day not in obs or any(a <= day <= b for a, b in excluded[market]):
                current = []
                continue
            current.append(day)
            if len(current) < 52:
                continue
            first, last = current[0], current[-1]
            lo, next_day = obs[first]
            last_start, hi = obs[last]
            left = max(lo+1, last_start-20000+1)
            right = min(next_day-1, hi-20000)
            if right >= left:
                pos = (left+right)//2
                values = s.iloc[pos:pos+20000].to_numpy(dtype=float, copy=True)
                candidates[market].append((first, last, source, int(pos-lo), values))
                current = []
            else:
                # A holiday/illiquid day may make this specific 52-session block too short.
                current.pop(0)

    rows, arrays = [], {}
    for market in MARKETS:
        chosen = []
        for item in sorted(candidates[market], key=lambda v:(v[1], v[0], v[2])):
            if not chosen or item[0] > chosen[-1][1]:
                chosen.append(item)
        if not chosen:
            continue
        pick = np.linspace(0, len(chosen)-1, min(12, len(chosen)), dtype=int)
        for i in pick:
            a, b, source, offset, prices = chosen[i]
            assert not any(c <= b and a <= d for c, d in excluded[market])
            key = market+'_'+a.isoformat()
            arrays[key] = prices
            rows.append(dict(mercado=market, inicio=str(a), fin=str(b), fuente=source, sesiones=52,
                             offset=offset, ticks=len(prices), clave=key,
                             sha256=hashlib.sha256(prices.astype('<f8').tobytes()).hexdigest()))
    if not rows:
        raise ValueError('No hay rondas de reserva admisibles')
    write_csv(OUT/'reserva_fechas.csv', rows)
    np.savez_compressed(OUT/'reserva_precios.npz', **arrays)
    print(pd.DataFrame(rows).groupby('mercado').size().to_dict())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquets', type=Path)
    reserve(parser.parse_args().parquets)
