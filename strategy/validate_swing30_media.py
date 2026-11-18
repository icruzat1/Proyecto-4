"""Select a Swing30 variant on development blocks and evaluate on fresh paired rounds."""
import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean, median

from compare import course_benchmark
from reference import simulate_trader
from swing30 import Swing30Trader
from swing30_reserva import Swing30Banda, Swing30Reserva
from validate_recovery import MARKETS, prices_for
from validate_swing import load_practices
from validate_swing30_protected import resample_blocks

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'evidence/competition/swing30_media'
PRACTICES = {}


def init(practices):
    PRACTICES.update(practices)


def resample_at_same_price(prices, seed, block):
    """Join historical segments at a common quoted price, preserving the price range."""
    rng = random.Random(seed)
    starts = defaultdict(list)
    for index, price in enumerate(prices[:-1]):
        starts[price].append(index)
    sampled = [prices[0]]
    while len(sampled) < len(prices):
        start = rng.choice(starts[sampled[-1]])
        steps = min(block, len(prices) - len(sampled), len(prices) - 1 - start)
        sampled.extend(prices[start + 1:start + steps + 1])
    return sampled


def scenarios(stage, practices, band):
    start = 5100000 if stage == 'desarrollo' else 5200000
    if band:
        start += 200000
    if stage == 'comparacion':
        start = 5500000
    if stage == 'desarrollo':
        blocks_per_size = 4 if band else 8
        synthetic_per_family = 2
    elif stage == 'comparacion':
        blocks_per_size = 40
        synthetic_per_family = 60
    else:
        blocks_per_size = 20
        synthetic_per_family = 30
    for family in practices:
        yield 'publica', family, 0, 0
    for group, offset in [('bloques', 0), ('mismo_precio', 10000)]:
        if stage == 'desarrollo' and group == 'mismo_precio' and not band:
            continue
        for i, family in enumerate(practices):
            for j, block in enumerate((64, 128, 256, 512)):
                for k in range(blocks_per_size):
                    yield group, family, start + offset + 1000*i + 100*j + k, block
    for i, family in enumerate(MARKETS):
        for k in range(synthetic_per_family):
            yield 'sintetica', family, start + 20000 + i*100 + k, 0


def evaluate(task):
    (group, family, seed, block), configurations = task
    if group == 'sintetica':
        prices = prices_for(family, seed, 20000)
    elif group == 'publica':
        prices = PRACTICES[family]
    elif group == 'bloques':
        prices = resample_blocks(PRACTICES[family], seed, block)
    else:
        prices = resample_at_same_price(PRACTICES[family], seed, block)

    digest = hashlib.sha256(bytes(prices)).hexdigest()
    benchmark = course_benchmark(prices)[0]
    results = []
    for config in configurations:
        if config is None:
            trader = Swing30Trader()
        elif len(config) == 4:
            trader = Swing30Banda(*config)
        else:
            trader = Swing30Reserva(*config)
        metrics, _ = simulate_trader(prices, trader)
        label = 'swing30' if config is None else '-'.join(map(str, config))
        results.append(dict(grupo=group, familia=family, semilla=seed, bloque=block,
                            sha256=digest, minimo_precio=min(prices), mantener=benchmark,
                            variante=label, **metrics))
    return results


def stats(rows):
    values = sorted(r['equity'] for r in rows)
    return dict(rondas=len(values), media=mean(values), mediana=median(values),
                p10=values[(len(values)-1)//10], minimo=values[0], maximo=values[-1],
                bajo_10000=sum(v < 10000 for v in values), desde_25000=sum(v >= 25000 for v in values),
                supera_mantener=sum(r['equity'] > r['mantener'] for r in rows),
                caida_maxima=max(r['max_drawdown'] for r in rows))


def save(name, rows):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with (OUTPUT / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(stage, workers, band):
    practices = load_practices()
    prefix = 'banda_' if band else ''
    selected = OUTPUT / (prefix + 'seleccion.json')
    if stage == 'desarrollo':
        if band:
            candidates = list(product((1000, 3000), (6, 9, 12), (1, 4, 12), (2, 12)))
        else:
            candidates = list(product((0, 1500, 3500), (2, 8, 24), (12, 36, 72)))
    elif stage == 'comparacion':
        candidates = [tuple(json.loads((OUTPUT / name).read_text())['parametros'])
                      for name in ('seleccion.json', 'banda_seleccion.json')]
    else:
        candidates = [tuple(json.loads(selected.read_text())['parametros'])]
    tasks = [(scenario, [None, *candidates]) for scenario in scenarios(stage, practices, band)]
    with ProcessPoolExecutor(workers, initializer=init, initargs=(practices,)) as pool:
        rows = [row for batch in pool.map(evaluate, tasks) for row in batch]
    save(prefix + stage + '.csv', rows)
    groups = defaultdict(list)
    for row in rows:
        groups[row['variante'], row['grupo']].append(row)
    summary = {key: stats(batch) for key, batch in groups.items()}
    save(prefix + stage + '_resumen.csv', [dict(variante=v, grupo=g, **s) for (v, g), s in summary.items()])
    if stage == 'desarrollo':
        # Prioritize reaching the target on historical blocks, then typical outcome.
        # Do not select a variant that sacrifices either known practice below 20k.
        qualifying = []
        for config in candidates:
            label = '-'.join(map(str, config))
            blocks = summary[label, 'bloques']
            if band:
                ranged = summary[label, 'mismo_precio']
                means = [ranged['media'], blocks['media'], summary[label, 'sintetica']['media']]
                # Once all groups meet the target, prefer the stronger typical round.
                key = (min(25000, min(means)), min(ranged['mediana'], blocks['mediana']),
                       ranged['desde_25000'] + blocks['desde_25000'], min(means))
                qualifying.append((key, config))
            elif (summary[label, 'publica']['minimo'] >= 20000
                    and summary[label, 'sintetica']['media'] >= 25000):
                key = (blocks['media'] >= 25000, blocks['mediana'], -blocks['bajo_10000'],
                       blocks['desde_25000'], blocks['media'])
                qualifying.append((key, config))
        if not qualifying:
            raise RuntimeError('Ninguna variante cumple los criterios de desarrollo.')
        _, config = max(qualifying)
        selected.write_text(json.dumps(dict(parametros=config), indent=2) + '\n')
        print('Parámetros fijados:', config)
    else:
        for key, values in summary.items():
            print(*key, values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('desarrollo', 'reserva', 'comparacion'))
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--banda', action='store_true', help='ensayo adicional en el rango histórico')
    args = parser.parse_args()
    if args.stage == 'comparacion' and args.banda:
        parser.error('La comparación incluye ambas variantes.')
    run(args.stage, args.workers, args.banda)
