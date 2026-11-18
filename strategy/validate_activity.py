"""Evaluate one frozen firmware candidate against three references on paired prices."""
import csv
import hashlib
from pathlib import Path
import random
from statistics import mean, median

from activity import ActivityTrader
from competition import FAMILIES, synthetic
from compare import course_benchmark
from rebound import BASE, rebound
from reference import simulate, simulate_trader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/activity'


def changing_volatility(seed, length):
    rng = random.Random(seed)
    value = rng.uniform(50, 200)
    prices = []
    while len(prices) < length:
        duration = rng.randrange(90, 851)
        drift = rng.choice((-.10, 0.0, .10))
        sigma = rng.choice((.45, .85, 1.4, 2.3))
        center = rng.uniform(60, 195)
        pull = rng.choice((0, 0, .012))
        for _ in range(min(duration, length - len(prices))):
            value += drift + pull * (center - value) + rng.gauss(0, sigma)
            if value < 1:
                value = 2 - value
            elif value > 255:
                value = 510 - value
            prices.append(round(value))
    return prices


def scenarios():
    # Distinct seed ranges for development, validation and test at round length.
    for split, start, count, length in (('validation', 31000, 30, 2048),
                                        ('long', 41000, 10, 20000)):
        for i, family in enumerate(FAMILIES):
            for seed in range(start + i * 100, start + i * 100 + count):
                yield split, family, seed, synthetic(family, seed, length)
    for seed in range(51000, 51030):
        yield 'mixed', 'variable_volatility', seed, changing_volatility(seed, 20000)
    with (ROOT / 'tb/practica.csv').open() as source:
        practice = [int(r['price']) for r in csv.DictReader(source)]
    yield 'practice', 'full', 0, practice
    yield 'practice', 'second_half', 0, practice[len(practice)//2:]
    yield 'stress', 'constant', 0, [128] * 2048
    yield 'stress', 'alternating', 0, [1, 255] * 1024
    yield 'stress', 'decline', 0, [max(1, 255 - t // 8) for t in range(2048)]
    yield 'stress', 'rise', 0, [min(255, 1 + t // 8) for t in range(2048)]


def main():
    rows = []
    for split, family, seed, prices in scenarios():
        activity = simulate_trader(prices, ActivityTrader())[0]
        base = simulate(prices, BASE)[0]
        reb, reb_dd = rebound(prices, 63, 0)
        rows.append(dict(split=split, family=family, seed=seed, ticks=len(prices),
                         prices_sha256=hashlib.sha256(bytes(prices)).hexdigest(),
                         activity=activity['equity'], base=base['equity'], rebound=reb,
                         buy_hold=course_benchmark(prices)[0], activity_orders=activity['orders'],
                         activity_drawdown=activity['max_drawdown'], base_drawdown=base['max_drawdown'],
                         rebound_drawdown=reb_dd))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'series.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for split in ('validation', 'long', 'mixed'):
        group = [r for r in rows if r['split'] == split]
        print(split, len(group), 'mean', {k: round(mean(r[k] for r in group)) for k in
              ('activity', 'base', 'rebound', 'buy_hold')}, 'paired median vs base',
              median(r['activity'] - r['base'] for r in group), 'wins',
              {k: sum(r['activity'] > r[k] for r in group) for k in ('base','rebound','buy_hold')})
    for r in rows:
        if r['split'] in ('practice', 'stress'):
            print(r['family'], r['activity'], r['base'], r['rebound'], r['activity_drawdown'])


if __name__ == '__main__':
    main()
