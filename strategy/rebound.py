"""Screen a price-rebound entry before changing the competition firmware."""
import csv
import statistics
from collections import deque
from pathlib import Path

from compare import course_benchmark
from competition import FAMILIES, synthetic
from reference import Account, Config, INITIAL_CASH, simulate

ROOT = Path(__file__).resolve().parents[1]
BASE = Config('reversion', 64, 8, 16)


def rebound(prices, quantity, exit_threshold):
    """Arm below the 64-price mean and buy on an uptick while still below it."""
    account = Account()
    window = deque(maxlen=64)
    total = pending = 0
    armed = False
    peak, drawdown = INITIAL_CASH, 0
    for price in prices:
        account.execute(pending, price)
        equity = account.cash + account.shares * price
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
        pending = 0
        if len(window) == 64:
            deviation = 64 * price - total
            if account.shares:
                if deviation >= 64 * exit_threshold:
                    pending = 128 | account.shares
            elif deviation >= 0:
                armed = False
            elif armed and price > window[-1]:
                pending = 64 | quantity
                armed = False
            elif deviation <= -64 * 8:
                armed = True
            total -= window[0]
        window.append(price)
        total += price
    return equity, drawdown


def compare(prices, parameters, existing, benchmark):
    quantity, exit_threshold = parameters
    equity, drawdown = rebound(prices, quantity, exit_threshold)
    return equity, equity - existing, equity - benchmark, drawdown


def scenarios(start, count):
    for index, family in enumerate(FAMILIES):
        for seed in range(start + 100 * index, start + 100 * index + count):
            prices = synthetic(family, seed)
            existing = simulate(prices, BASE)[0]['equity']
            yield prices, existing, course_benchmark(prices)[0]


def score(difference):
    return 1 if difference > 0 else 0.5 if difference == 0 else 0


def summarize(results):
    return (sum(score(row[2]) for row in results),
            sum(score(row[1]) for row in results),
            statistics.median(row[1] for row in results))


def main():
    # Fix the selection rule and all splits before inspecting the new seeds.
    # Prefer wins vs the course benchmark, then vs firmware, then median gain.
    training = list(scenarios(2100, 12))
    choices = [(quantity, exit_threshold) for quantity in (16, 32, 48, 63)
               for exit_threshold in (0, 4, 8)]
    winner = max(choices, key=lambda p: summarize([
        compare(prices, p, base, bench) for prices, base, bench in training]))
    print('Ventana 64, entrada a 8 bajo la media con rebote, '
          f'cantidad {winner[0]}, salida a {winner[1]} sobre la media')
    print(f'Desarrollo: {len(training)} series, {len(choices)} candidatas')
    validation = list(scenarios(8100, 20))
    results = [compare(prices, winner, base, bench) for prices, base, bench in validation]
    for name, column in [('placa', 1), ('comprar y mantener', 2)]:
        gains = [r[column] for r in results]
        print(f'Validación frente a {name}: gana {sum(v > 0 for v in gains)}, '
              f'empata {gains.count(0)}, pierde {sum(v < 0 for v in gains)} de {len(gains)}')
    print(f'Patrimonio medio validación, placa {statistics.mean(v[1] for v in validation):.2f}, '
          f'candidata {statistics.mean(r[0] for r in results):.2f}')
    print(f'Mediana de diferencias frente a placa: {statistics.median(r[1] for r in results):.2f}')
    with (ROOT / 'tb/practica.csv').open() as source:
        practice = [int(row['price']) for row in csv.DictReader(source)]
    for name, prices in [('completa', practice), ('segunda mitad reiniciada', practice[len(practice)//2:])]:
        existing = simulate(prices, BASE)[0]
        equity, drawdown = rebound(prices, *winner)
        print(f'Práctica {name}: placa {existing["equity"]} (caída {existing["max_drawdown"]}), '
              f'candidata {equity} (caída {drawdown})')


if __name__ == '__main__':
    main()
