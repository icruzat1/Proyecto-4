"""Compare one frozen high-return candidate with swing21 on paired market rounds."""
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from reference import simulate_trader
from swing30 import Swing30Trader as CandidateTrader
from swing21 import ExperimentalTrader
from validate_recovery import MARKETS, prices_for
from validate_scaled import resample
from validate_swing import load_practices


OUT = Path(__file__).resolve().parents[1] / 'evidence/competition/objetivo_30k'
PRACTICES = {}


def init(practices):
    global PRACTICES
    PRACTICES = practices


def run(task):
    group, family, seed = task
    if group == 'publica':
        prices = PRACTICES[family]
    elif group == 'bloques':
        prices = resample(PRACTICES[family], seed)
    else:
        prices = prices_for(family, seed, 20000)
    row = dict(grupo=group, familia=family, semilla=seed, ticks=len(prices),
               precios_sha256=hashlib.sha256(bytes(prices)).hexdigest())
    for name, cls in [('swing21', ExperimentalTrader), ('candidata', CandidateTrader)]:
        metrics, _ = simulate_trader(prices, cls())
        for metric in ('equity', 'orders', 'max_drawdown'):
            row[f'{name}_{metric}'] = metrics[metric]
    return row


def main():
    practices = load_practices()
    tasks = [('publica', family, '') for family in practices]
    tasks += [('sintetica', family, 1800000 + 100 * i + j)
              for i, family in enumerate(MARKETS) for j in range(30)]
    tasks += [('bloques', family, 1810000 + 100 * i + j)
              for i, family in enumerate(practices) for j in range(30)]
    with ProcessPoolExecutor(4, initializer=init, initargs=(practices,)) as pool:
        rows = list(pool.map(run, tasks, chunksize=3))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'rondas.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for row in rows[:2]:
        print(row)


if __name__ == '__main__':
    main()
