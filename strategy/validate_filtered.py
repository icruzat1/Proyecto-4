"""Reproduce the held-out comparison and the vector used in the FPGA test."""
import csv
from pathlib import Path

from activity import ActivityTrader
from compare import course_benchmark
from competition import FAMILIES, synthetic
from filtered import FilteredTrader
from reference import simulate_trader
from validate_activity import changing_volatility

ROOT = Path(__file__).resolve().parents[1]


def scenarios():
    with (ROOT / 'tb/practica.csv').open() as source:
        prices = [int(row['price']) for row in csv.DictReader(source)]
    yield 'practica', '', prices
    yield 'primeros_2000', '', prices[:2000]
    yield 'segunda_mitad', '', prices[10000:]
    for scale in (95, 105):
        yield f'practica_{scale}', '', [(p * scale + 50) // 100 for p in prices]
    for index, family in enumerate(FAMILIES):
        first = 95100 + index * 100
        for seed in range(first, first + 30):
            yield family, seed, synthetic(family, seed, 20000)
    for seed in range(96400, 96490):
        yield 'variable_volatility', seed, changing_volatility(seed, 20000)


def diagnostic_vector():
    prices = [100] * 64 + [90, 91, 92, 93, 110, 110, 94, 95, 96, 97, 78, 77,
                           80, 81, 82, 83, 84, 85]
    while len(prices) < 256:
        prices.append(120 if len(prices) % 2 == 0 else 126)
    prices += [130, 152, 153, 242, 243, 15, 15, 42, 17, 18, 245, 249]
    prices += [100] * (288 - len(prices))
    _, rows = simulate_trader(prices, FilteredTrader(), trace=True)
    output = ROOT / 'evidence/selftest/filtered'
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'spi.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('tick', 'precio_mosi', 'respuesta_miso_esperada', 'siguiente_decision',
                         'caja_despues', 'acciones_despues', 'patrimonio_despues'))
        for row in rows:
            writer.writerow([row[k] for k in ('tick', 'price', 'decision', 'next_decision',
                                              'cash', 'shares', 'equity')])
    words = [f'{row["price"]:02x}{row["decision"]}' for row in rows]
    (output / 'spi.hex').write_text('\n'.join(words + ['0000'] * (512 - len(words))) + '\n')


def main():
    diagnostic_vector()
    output = ROOT / 'evidence/competition/filtered'
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'series.csv').open('w', newline='') as target:
        writer = csv.writer(target, lineterminator='\n')
        writer.writerow(('familia', 'semilla', 'ticks', 'filtered', 'activity', 'comprar_y_mantener',
                         'ordenes_filtered', 'caida_maxima_filtered', 'caida_maxima_activity'))
        for name, seed, prices in scenarios():
            new, _ = simulate_trader(prices, FilteredTrader())
            old, _ = simulate_trader(prices, ActivityTrader())
            writer.writerow((name, seed, len(prices), new['equity'], old['equity'],
                             course_benchmark(prices)[0], new['orders'], new['max_drawdown'], old['max_drawdown']))


if __name__ == '__main__':
    main()
