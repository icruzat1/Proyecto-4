"""Frozen comparison of Swing30 and its protected-cash variant."""
import csv
import hashlib
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from compare import course_benchmark
from reference import simulate_trader
from swing30 import Swing30Trader
from swing30_protected import ProtectedSwing30Trader
from swing21 import ExperimentalTrader
from validate_recovery import MARKETS, prices_for
from validate_scaled import resample
from validate_swing import load_practices

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/swing30_protected'
PUBLIC = {}


def resample_blocks(practice, seed, block_size):
    rng = random.Random(seed)
    prices = [practice[0]]
    while len(prices) < len(practice):
        start = rng.randrange(len(practice) - block_size)
        for i in range(start, start + min(block_size, len(practice) - len(prices))):
            prices.append(max(1, min(255, prices[-1] + practice[i + 1] - practice[i])))
    return prices


def init(practices):
    PUBLIC.update(practices)


def evaluate(task):
    group, family, seed, block = task
    if group == 'publica':
        prices = PUBLIC[family]
    elif group == 'bloques':
        prices = resample_blocks(PUBLIC[family], seed, block)
    else:
        prices = prices_for(family, seed, 20000)
    benchmark = course_benchmark(prices)[0]
    row = dict(grupo=group, familia=family, semilla=seed, bloque=block,
               sha256=hashlib.sha256(bytes(prices)).hexdigest(), comprar_mantener=benchmark)
    for name, cls in [('swing30', Swing30Trader), ('protegida', ProtectedSwing30Trader),
                      ('swing21', ExperimentalTrader)]:
        metrics, _ = simulate_trader(prices, cls())
        row.update({name + '_' + key: value for key, value in metrics.items()})
    return row


def main():
    public = load_practices()
    tasks = [('publica', f, '', '') for f in public]
    tasks += [('bloques', f, 4120000 + i * 1000 + j * 100 + k, block)
              for i, f in enumerate(public) for j, block in enumerate((64, 128, 256, 512))
              for k in range(20)]
    tasks += [('sintetica', f, 4110000 + i * 100 + j, '')
              for i, f in enumerate(MARKETS) for j in range(30)]
    with ProcessPoolExecutor(4, initializer=init, initargs=(public,)) as pool:
        rows = list(pool.map(evaluate, tasks, chunksize=3))
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / 'rondas.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} rondas terminadas en {OUT}')


if __name__ == '__main__':
    main()
