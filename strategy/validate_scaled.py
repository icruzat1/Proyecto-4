"""Paired validation of one frozen strategy against the installed bitstream's model."""
import argparse
import csv
import hashlib
import random
from pathlib import Path

from compare import course_benchmark
from competition import FAMILIES, synthetic
from filtered import FilteredTrader
from reference import simulate_trader
from scaled import GuardedTrader, ScaledTrader
from validate_activity import changing_volatility

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/scaled'


def interior(seed, length):
    rng = random.Random(seed)
    price = rng.uniform(75, 175)
    prices = []
    while len(prices) < length:
        duration = rng.randrange(160, 1201)
        center = rng.randrange(55, 201)
        pull = rng.choice((.004, .014, .035))
        sigma = rng.choice((.6, 1.35, 2.1))
        for _ in range(min(duration, length - len(prices))):
            price = max(1, min(255, price + pull * (center - price) + rng.gauss(0, sigma)))
            prices.append(round(price))
    return prices


def resample(practice, seed):
    """Concatenate blocks of 128 consecutive course price changes."""
    rng = random.Random(seed)
    prices = [practice[0]]
    while len(prices) < len(practice):
        start = rng.randrange(len(practice) - 128)
        for i in range(start, start + min(128, len(practice) - len(prices))):
            prices.append(max(1, min(255, prices[-1] + practice[i + 1] - practice[i])))
    return prices


def scenarios(offset=0):
    with (ROOT / 'tb/practica.csv').open() as stream:
        practice = [int(r['price']) for r in csv.DictReader(stream)]
    yield 'publica', 'practica', '', practice
    yield 'publica', 'primeros_2000', '', practice[:2000]
    yield 'publica', 'segunda_mitad', '', practice[10000:]
    for percent in (95, 105):
        yield 'publica', f'escala_{percent}', '', [(p * percent + 50) // 100 for p in practice]
    for i, family in enumerate(FAMILIES):
        for j in range(30):
            seed = 220000 + offset + 100 * i + j
            yield 'reserva', family, seed, synthetic(family, seed, 20000)
    for family, generate, start, count in (
        ('variable_volatility', changing_volatility, 222000, 90),
        ('interior', interior, 223000, 30),
    ):
        for seed in range(start + offset, start + offset + count):
            yield 'reserva', family, seed, generate(seed, 20000)
    for seed in range(224000 + offset, 224030 + offset):
        yield 'remuestreo', 'bloques_practica', seed, resample(practice, seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guard', action='store_true', help='evaluate the loss rule on fresh seeds')
    guard = parser.parse_args().guard
    variants = [('filtered', FilteredTrader), ('scaled', ScaledTrader)]
    if guard:
        variants.append(('guarded', GuardedTrader))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / ('proteccion.csv' if guard else 'series.csv')).open('w', newline='') as target:
        writer = csv.writer(target, lineterminator='\n')
        names = [name for name, _ in variants]
        writer.writerow(['grupo', 'familia', 'semilla', 'ticks', 'sha256_precios', *names,
                         'comprar_y_mantener', *['caida_' + n for n in names],
                         *['ordenes_' + n for n in names], *['primeros_2000_' + n for n in names]])
        for group, family, seed, prices in scenarios(10000 if guard else 0):
            results = [simulate_trader(prices, cls())[0] for _, cls in variants]
            short = [simulate_trader(prices[:2000], cls())[0]['equity'] for _, cls in variants]
            writer.writerow([group, family, seed, len(prices), hashlib.sha256(bytes(prices)).hexdigest(),
                             *[r['equity'] for r in results], course_benchmark(prices)[0],
                             *[r['max_drawdown'] for r in results], *[r['orders'] for r in results], *short])


if __name__ == '__main__':
    main()
