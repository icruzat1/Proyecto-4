"""Evaluate frozen policies on identical public rounds and new market seeds."""
import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from channel100 import Channel100Trader
from channel100r import ReserveTrader
from reference import Account, simulate_trader
from swing30 import Swing30Trader
from validate_recovery import MARKETS, prices_for
from validate_scaled import resample
from validate_swing import load_practices

OUT = Path(__file__).resolve().parents[1] / 'evidence/competition/objetivo_100k'
PUBLIC = {}


class Target75Trader(Channel100Trader):
    def __init__(self):
        super().__init__()
        self.exiting = False

    def receive(self, price):
        super().receive(price)
        equity = self.account.cash + price * self.account.shares
        if equity >= 75000 or equity <= 8000:
            self.exiting = True
        if self.exiting:
            self.pending = (128 | min(63, self.account.shares)) if self.account.shares else 0
        return self.pending


class FloorTrader:
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.liquidating = False

    def receive(self, price):
        self.account.execute(self.pending, price)
        if not self.account.shares:
            self.liquidating = False
        elif price >= 18:
            self.liquidating = True
        self.pending = 0
        if self.liquidating:
            self.pending = 191
        elif price <= 2:
            self.pending = 127
        return self.pending


# Separate seed ranges preserve a fresh comparison after each design change.
EXPERIMENTS = {
    'base': ('rondas.csv', 3150000, [('canal', Channel100Trader), ('swing30', Swing30Trader)]),
    'objetivo75': ('alternativa75.csv', 3250000, [('canal', Channel100Trader), ('objetivo75', Target75Trader)]),
    'piso': ('piso.csv', 3450000, [('piso', FloorTrader)]),
    'reserva': ('reserva.csv', 3550000, [('reserva', ReserveTrader), ('canal', Channel100Trader),
                                       ('swing30', Swing30Trader)]),
}


def init(practices):
    PUBLIC.update(practices)


def evaluate(task):
    experiment, group, family, seed = task
    if group == 'publica':
        prices = PUBLIC[family]
    elif group == 'bloques':
        prices = resample(PUBLIC[family], seed)
    else:
        prices = prices_for(family, seed, 20000)
    row = dict(grupo=group, familia=family, semilla=seed, ticks=len(prices),
               sha256=hashlib.sha256(bytes(prices)).hexdigest())
    for name, model in EXPERIMENTS[experiment][2]:
        metrics, _ = simulate_trader(prices, model())
        for key, value in metrics.items():
            row[f'{name}_{key}'] = value
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ensayo', choices=EXPERIMENTS, default='base')
    experiment = parser.parse_args().ensayo
    filename, seed_base, _ = EXPERIMENTS[experiment]
    practices = load_practices()
    tasks = [(experiment, 'publica', family, '') for family in practices]
    tasks.extend((experiment, 'bloques', family, seed_base + 10000 + i * 100 + j)
                 for i, family in enumerate(practices) for j in range(30))
    tasks.extend((experiment, 'sintetica', family, seed_base + i * 100 + j)
                 for i, family in enumerate(MARKETS) for j in range(30))
    with ProcessPoolExecutor(4, initializer=init, initargs=(practices,)) as pool:
        rows = list(pool.map(evaluate, tasks, chunksize=3))
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / filename).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
