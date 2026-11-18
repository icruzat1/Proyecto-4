"""Compare entry filters and quiet-market exit rules on paired, causal FPGA rounds."""
import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import median

from compare import course_benchmark
from competition import FAMILIES, synthetic
from reference import INITIAL_CASH, simulate_trader
from scaled import ScaledTrader
from validate_activity import changing_volatility
from validate_scaled import interior, resample

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition'
MARKETS = (*FAMILIES, 'variable_volatility', 'interior')
BASE = (0, 0, 0)
FIELDS = {
    'recovery': ('margen', 'descuento', 'tendencia'),
    'rebote': ('espera_venta', 'retroceso_refuerzo', 'lote_reducido'),
}


class RecoveryTrial(ScaledTrader):
    def __init__(self, margin, max_discount, trend_filter):
        super().__init__()
        self.margin = margin
        self.max_discount = max_discount
        self.trend_filter = trend_filter

    def decide(self, price, deviation):
        # In a quiet market wait for the initial lot to recover a minimum spread.
        # The independent stop and an ongoing liquidation still take priority.
        if (self.account.shares and self.margin and not self.active_market
                and price < self.entry + self.margin):
            deviation = min(deviation, -1)
        order = super().decide(price, deviation)
        if order >> 6 != 1 or self.account.shares:
            return order
        if self.active_market:
            if self.trend_filter and price > 16 and price < self.previous_open:
                return 0
        elif self.max_discount and deviation < -64 * self.max_discount:
            return 0
        return order


class ReboundTrial(ScaledTrader):
    def __init__(self, wait, reinforcement_drop, reduced_lot):
        super().__init__()
        self.wait = wait
        self.reinforcement_drop = reinforcement_drop
        self.reduced_lot = reduced_lot
        self.delayed = 0

    def decide(self, price, deviation):
        # Defer a quiet-market exit while the current price is still rising.
        # Bound the delay in consecutive ticks and preserve stop/liquidation.
        if (self.account.shares and not self.active_market and deviation >= 0
                and price > self.previous and self.delayed < self.wait):
            self.delayed += 1
            deviation = -1
        else:
            self.delayed = 0
        order = super().decide(price, deviation)
        # A second lot on a downward block exposes more capital to a falling price.
        if (order >> 6 == 1 and self.account.shares and self.reinforcement_drop
                and price <= self.previous_open - self.reinforcement_drop):
            return 64 + self.reduced_lot if self.reduced_lot else 0
        return order


def configurations(study):
    if study == 'recovery':
        return list(product((0, 2, 4, 8), (0, 8, 16), (0, 1)))
    return [(delay, drop, lot) for delay in (0, 1, 3, 8)
            for drop, lot in [(0, 0), *product((4, 12, 24), (0, 32))]]


def prices_for(family, seed, length):
    if family == 'variable_volatility':
        return changing_volatility(seed, length)
    if family == 'interior':
        return interior(seed, length)
    if family in MARKETS:
        return synthetic(family, seed, length)
    with (ROOT / 'tb/practica.csv').open(newline='') as stream:
        prices = [int(row['price']) for row in csv.DictReader(stream)]
    if family == 'bloques_practica':
        return resample(prices, seed)
    if family == 'segunda_mitad':
        return prices[len(prices)//2:]
    return prices[:length]


def evaluate(task):
    study, group, family, seed, length, configs = task
    cls = RecoveryTrial if study == 'recovery' else ReboundTrial
    prices = prices_for(family, seed, length)
    digest = hashlib.sha256(bytes(prices)).hexdigest()
    benchmark = course_benchmark(prices)[0]
    results = []
    for config in configs:
        trader = cls(*config) if config != BASE else ScaledTrader()
        metrics, _ = simulate_trader(prices, trader)
        results.append(dict(grupo=group, familia=family, semilla=seed, ticks=len(prices),
                            sha256=digest, **dict(zip(FIELDS[study], config)),
                            saldo=metrics['equity'], caida=metrics['max_drawdown'],
                            ordenes=metrics['orders'], mantener=benchmark))
    return results


def configuration(study, row):
    return tuple(row[field] for field in FIELDS[study])


def paired(study, rows, group, config):
    series = [row for row in rows if row['grupo'] == group]
    return ([r for r in series if configuration(study, r) == config],
            [r for r in series if configuration(study, r) == BASE])


def summary(trial, base):
    def series_id(row):
        return row['familia'], row['semilla'], row['sha256']

    if not trial or list(map(series_id, trial)) != list(map(series_id, base)):
        raise ValueError('La comparación requiere las mismas series y hashes en ambas estrategias.')
    deltas = [a['saldo'] - b['saldo'] for a, b in zip(trial, base)]
    equities = sorted(r['saldo'] for r in trial)
    # Nearest-rank tenth percentile, including very small development samples.
    return dict(victorias=sum(d > 0 for d in deltas), empates=deltas.count(0),
                mediana_delta=median(deltas), mediana=median(equities),
                p10=equities[(len(equities)-1)//10], minimo=equities[0],
                perdidas=sum(e < INITIAL_CASH for e in equities),
                caida_mediana=median(r['caida'] for r in trial),
                supera_mantener=sum(r['saldo'] > r['mantener'] for r in trial))


def save(study, name, rows):
    directory = OUT / study
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run(study, stage, configs, workers):
    dev = stage == 'desarrollo'
    start, count, length = (601000, 6, 12000) if dev else (631000, 30, 20000)
    if study == 'rebote':
        start += 100000
    tasks = [(study, stage, family, start + i*100 + j, length, configs)
             for i, family in enumerate(MARKETS) for j in range(count)]
    tasks.extend((study, 'publica', f, '', n, configs) for f, n in
                 [('completa', 20000), ('inicio', 2000), ('segunda_mitad', 10000)])
    if not dev or study == 'rebote':
        offset = 640000 if study == 'recovery' else (710000 if dev else 740000)
        tasks.extend((study, 'remuestreo', 'bloques_practica', offset+j, 20000, configs)
                     for j in range(10 if dev else 30))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = [row for batch in pool.map(evaluate, tasks) for row in batch]
    save(study, stage + '.csv', rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--study', choices=FIELDS, default='recovery')
    args = parser.parse_args()
    study = args.study
    configs = configurations(study)
    rows = run(study, 'desarrollo', configs, args.workers)
    candidates = []
    for config in configs:
        metrics = summary(*paired(study, rows, 'desarrollo', config))
        public, _ = paired(study, rows, 'publica', config)
        if study == 'rebote':
            metrics['delta_bloques'] = summary(*paired(study, rows, 'remuestreo', config))['mediana_delta']
        candidates.append(dict(**dict(zip(FIELDS[study], config)),
                               **metrics, **{r['familia']: r['saldo'] for r in public}))
    save(study, 'seleccion.csv', candidates)
    baseline = candidates[0]
    eligible = [r for r in candidates[1:] if r['completa'] >= baseline['completa']
                and r['inicio'] >= INITIAL_CASH and r['p10'] >= baseline['p10']
                and r['perdidas'] <= baseline['perdidas'] and r['mediana_delta'] > 0]
    if study == 'rebote':
        eligible = [r for r in eligible if r['segunda_mitad'] >= baseline['segunda_mitad']
                    and r['delta_bloques'] >= 0]
    if not eligible:
        print('Ninguna candidata supera los criterios de desarrollo.')
        return
    winner = max(eligible, key=lambda r: (2*r['victorias'] + r['empates'],
                                          r['mediana_delta'], r['p10']))
    config = configuration(study, winner)
    print('Candidata fijada antes de la reserva:', config, winner, flush=True)
    validation = run(study, 'reserva', [BASE, config], args.workers)
    comparisons = []
    for group in ('reserva', 'remuestreo'):
        for variant in (BASE, config):
            metrics = summary(*paired(study, validation, group, variant))
            comparisons.append(dict(grupo=group, **dict(zip(FIELDS[study], variant)), **metrics))
    save(study, 'resumen.csv', comparisons)
    print(comparisons, flush=True)


if __name__ == '__main__':
    main()
