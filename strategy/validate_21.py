"""Compare a fixed experimental exit policy against Oscilación on new markets."""
import csv
import hashlib
import multiprocessing
from pathlib import Path
from statistics import median

from reference import simulate_trader
from swing import SwingTrader
from validate_recovery import MARKETS, prices_for
from validate_scaled import resample
from validate_swing import load_practices

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/ensayo_21k'


from swing21 import ExperimentalTrader


def run(task):
    group, family, seed = task
    if group == 'publica':
        prices = load_practices()[family]
    elif group == 'sintetica':
        prices = prices_for(family, seed, 20000)
    else:
        prices = resample(load_practices()[family], seed)
    row = dict(grupo=group, familia=family, semilla=seed,
               precios_sha256=hashlib.sha256(bytes(prices)).hexdigest())
    for name, model in [('swing', SwingTrader()), ('experimental', ExperimentalTrader())]:
        result, _ = simulate_trader(prices, model)
        for key in ('equity', 'max_drawdown', 'orders'):
            row[name + '_' + key] = result[key]
    return row


def main():
    tasks = [('publica', f, '') for f in ('anterior', 'meta')]
    tasks += [('sintetica', f, 1700000 + i * 100 + j)
              for i, f in enumerate(MARKETS) for j in range(30)]
    tasks += [('bloques', f, 1710000 + i * 100 + j)
              for i, f in enumerate(('anterior', 'meta')) for j in range(30)]
    with multiprocessing.Pool(5) as pool:
        rows = pool.map(run, tasks, chunksize=3)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'rondas.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for group in ('publica', 'sintetica', 'bloques'):
        for family in (('anterior', 'meta') if group in ('publica', 'bloques') else ('todas',)):
            selected = [r for r in rows if r['grupo'] == group and
                        (family == 'todas' or r['familia'] == family)]
            diffs = [r['experimental_equity'] - r['swing_equity'] for r in selected]
            print(group, family, 'n=', len(selected),
                  'mediana', median(r['swing_equity'] for r in selected),
                  median(r['experimental_equity'] for r in selected),
                  'experimental superior', sum(d > 0 for d in diffs),
                  'inferior', sum(d < 0 for d in diffs),
                  'diferencia mediana', median(diffs),
                  'pierden capital', sum(r['swing_equity'] < 10000 for r in selected),
                  sum(r['experimental_equity'] < 10000 for r in selected),
                  'caída mediana', median(r['swing_max_drawdown'] for r in selected),
                  median(r['experimental_max_drawdown'] for r in selected),
                  flush=True)


if __name__ == '__main__':
    main()
