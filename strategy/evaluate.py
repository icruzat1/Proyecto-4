"""Reproduce parameter comparison, segment checks and deterministic stress tests."""
import csv
import json
import random
from dataclasses import asdict
from pathlib import Path
from reference import Config, simulate
from compare import course_benchmark

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/strategy'


def write_csv(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with (ROOT / 'tb/practica.csv').open(newline='') as file:
        prices = [int(row['price']) for row in csv.DictReader(file)]
    training = prices[:10000]
    candidates = []
    for mode in ('momentum', 'reversion'):
        for window in (8, 16, 32, 64):
            for threshold in (2, 4, 8, 12):
                config = Config(mode, window, threshold, 16)
                metrics, _ = simulate(training, config)
                # Penalize drawdown explicitly, with selection confined to first half.
                score = metrics['equity'] - metrics['max_drawdown'] // 2
                candidates.append(dict(**asdict(config), **metrics, score=score))
    candidates.sort(key=lambda row: (-row['score'], row['window'], row['threshold'], row['mode']))
    write_csv('candidates.csv', candidates)
    finalists = []
    for candidate in candidates[:5]:
        config = Config(**{key: candidate[key] for key in asdict(Config())})
        result, _ = simulate(prices[10000:], config)
        finalists.append(dict(**asdict(config), training_score=candidate['score'], **result))
    write_csv('finalists_second_half.csv', finalists)
    best = candidates[0]
    selected = Config(**{key: best[key] for key in asdict(Config())})
    (OUT / 'selected.json').write_text(json.dumps(asdict(selected), indent=2) + '\n')
    comparisons = []
    series = [('first_half', training), ('second_half', prices[10000:]), ('full', prices)]
    series += [(f'block_{i+1}', prices[i*4000:(i+1)*4000]) for i in range(5)]
    for label, values in series:
        for name, config in [('selected', selected), ('hold', Config('hold')),
                             ('buy_hold_spi', Config('buy_hold', quantity=63)),
                             ('original_reversion', Config('reversion', 8, 3, 16))]:
            metrics, _ = simulate(values, config)
            comparisons.append(dict(series=label, strategy=name, **metrics))
        equity, orders, fees, drawdown = course_benchmark(values)
        comparisons.append(dict(series=label, strategy='course_buy_hold', equity=equity,
                                orders=orders, commissions=fees, max_drawdown=drawdown))
    write_csv('comparison.csv', comparisons)
    metrics, rows = simulate(prices, selected, trace=True)
    write_csv('reference.csv', rows)
    rng = random.Random(4)
    walks = []
    for run in range(10):
        values = [128]
        for _ in range(1999):
            values.append(max(1, min(255, values[-1] + rng.choice((-2, -1, 0, 1, 2)))))
        walks.append((f'random_walk_{run}', values))
    stresses = [('flat', [128]*2000), ('up', [1 + min(254, i//8) for i in range(2040)]),
                ('down', [255 - min(254, i//8) for i in range(2040)]),
                ('alternating_extremes', [1, 255]*1000)] + walks
    stress_rows = []
    for name, values in stresses:
        result, trace = simulate(values, selected, trace=True)
        assert all(row['cash'] >= 0 and 0 <= row['shares'] <= selected.quantity for row in trace)
        stress_rows.append(dict(series=name, **result))
    write_csv('stress.csv', stress_rows)
    print(json.dumps(dict(selected=asdict(selected), full=metrics,
                          comparisons=comparisons[:15], stress=stress_rows), indent=2))


if __name__ == '__main__':
    main()
