"""Paired tournament with frozen strategies and independent test seeds."""
import argparse
import csv
import hashlib
import random
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

from ancla import AnclaTrader
from ancla_inicial import AnclaInicial
from compare import course_benchmark
from reference import simulate_trader
from swing21 import ExperimentalTrader
from swing30 import Swing30Trader
from swing30_protected import ProtectedSwing30Trader
from swing30_reserva import Swing30Banda, Swing30Reserva
from validate_recovery import MARKETS, prices_for
from validate_swing import load_practices
from validate_swing30_media import resample_at_same_price
from validate_swing30_protected import resample_blocks

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/ancla'
PRACTICES = {}
STRESS = ('tendencia_alcista', 'tendencia_bajista', 'corredor_con_saltos')
MODELS = {'ancla': AnclaInicial, 'swing30': Swing30Trader, 'swing21': ExperimentalTrader,
          'protegida': ProtectedSwing30Trader, 'reserva': lambda: Swing30Reserva(3500,8,12),
          'banda': lambda: Swing30Banda(1000,9,4,2)}


def init(practices, final):
    PRACTICES.update(practices)
    if final:
        MODELS['ancla_inicial'] = AnclaInicial
        MODELS['ancla'] = AnclaTrader


def stress_prices(family, seed, length):
    rng = random.Random(seed)
    start, finish = (62, 196) if family == 'tendencia_alcista' else (196, 62)
    level = start if family != 'corredor_con_saltos' else 128
    noise = 0
    prices = []
    for tick in range(length):
        if family == 'corredor_con_saltos':
            if tick % 400 == 0:
                level = rng.uniform(70, 185)
        else:
            level = start + (finish-start) * tick / (length-1)
        noise = .984*noise + rng.gauss(0, 1.2)
        prices.append(max(30, min(230, round(level+noise))))
    return prices


def evaluate(task):
    group, family, seed, block = task
    if group == 'publica':
        prices = PRACTICES[family]
    elif group == 'sintetica':
        prices = prices_for(family, seed, 20000)
    elif group == 'estres':
        prices = stress_prices(family, seed, 20000)
    elif group == 'rango':
        prices = resample_at_same_price(PRACTICES[family], seed, block)
    else:
        prices = resample_blocks(PRACTICES[family], seed, block)
    benchmark = course_benchmark(prices)[0]
    entries = {name: simulate_trader(prices, cls())[0] for name, cls in MODELS.items()}
    balances = {name: m['equity'] for name, m in entries.items()}
    balances.update(mantener=benchmark, caja=10000)
    row = dict(grupo=group, familia=family, semilla=seed, bloque=block,
               sha256=hashlib.sha256(bytes(prices)).hexdigest(), minimo_precio=min(prices),
               **balances, caida_ancla=entries['ancla']['max_drawdown'],
               ordenes_ancla=entries['ancla']['orders'])
    return row


def scenarios(practices, final):
    offset = 1000000 if final else 0
    for family in practices:
        yield 'publica', family, 0, 0
    for group, start in [('bloques',6100000), ('rango',6110000)]:
        for i, family in enumerate(practices):
            for j, block in enumerate((64,128,256,512)):
                for k in range(40):
                    yield group, family, offset + start + 1000*i + 100*j + k, block
    for i, family in enumerate(MARKETS):
        for k in range(60):
            yield 'sintetica', family, offset + 6120000 + i*100 + k, 0
    for i, family in enumerate(STRESS):
        for k in range(30):
            yield 'estres', family, offset + 6130000 + i*100 + k, 0


def save(filename, rows):
    with (OUT / filename).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(final):
    OUT.mkdir(parents=True, exist_ok=True)
    prefix = 'final_' if final else ''
    practices = load_practices()
    init(practices, final)
    with ProcessPoolExecutor(5, initializer=init, initargs=(practices, final)) as pool:
        results = list(pool.map(evaluate, scenarios(practices, final), chunksize=4))
    if len({r['sha256'] for r in results}) != len(results):
        raise RuntimeError('Se encontraron series duplicadas.')
    save(prefix+'rondas.csv', results)
    summaries = []
    groups = defaultdict(list)
    for row in results:
        groups[row['grupo']].append(row)
    for group, rows in groups.items():
        for name in (*MODELS, 'mantener', 'caja'):
            values = [r[name] for r in rows]
            peers = set((*MODELS, 'mantener', 'caja')) - {name}
            places = [1 + sum(r[p]>r[name] for p in peers)
                      + .5*sum(r[p]==r[name] for p in peers) for r in rows]
            summaries.append(dict(grupo=group, estrategia=name, rondas=len(rows),
                                  puesto_medio=mean(places), top3=sum(x<=3 for x in places),
                                  gana_mantener=sum(r[name]>r['mantener'] for r in rows),
                                  empate_mantener=sum(r[name]==r['mantener'] for r in rows),
                                  media=mean(values), mediana=median(values), minimo=min(values),
                                  bajo_10000=sum(x<10000 for x in values)))
    save(prefix+'resumen.csv', summaries)
    for row in summaries:
        if row['estrategia'] == 'ancla':
            print(row, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final", action="store_true")
    main(parser.parse_args().final)
