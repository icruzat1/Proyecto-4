"""Evaluate the fixed competition firmware on paired 20,000-tick rounds."""
import argparse
import csv
import hashlib
import io
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from compare import course_benchmark
from reference import simulate_trader
from scaled import ScaledTrader
from swing import SwingTrader
from validate_recovery import MARKETS, RecoveryTrial, prices_for
from validate_scaled import resample

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/swing'
PUBLIC = {}


def load_practices():
    old = subprocess.check_output(['git', 'show', '34b2885:tb/practica.csv'], cwd=ROOT)
    return {name: [int(row['price']) for row in csv.DictReader(io.StringIO(data.decode()))]
            for name, data in [('anterior', old), ('meta', (ROOT / 'tb/practica.csv').read_bytes())]}


def init(practices):
    PUBLIC.update(practices)


def evaluate(task):
    group, family, seed = task
    if group == 'publica':
        prices = PUBLIC[family]
    elif group == 'sintetica':
        prices = prices_for(family, seed, 20000)
    else:
        prices = resample(PUBLIC[family], seed)
    row = dict(grupo=group, familia=family, semilla=seed, ticks=len(prices),
               sha256_precios=hashlib.sha256(bytes(prices)).hexdigest(),
               mantener=course_benchmark(prices)[0])
    for name, model in [('escalada', ScaledTrader()), ('margen4', RecoveryTrial(4, 16, 0)),
                        ('oscilacion', SwingTrader())]:
        metrics, _ = simulate_trader(prices, model)
        for field, key in [('saldo', 'equity'), ('caida', 'max_drawdown'), ('ordenes', 'orders')]:
            row[name + '_' + field] = metrics[key]
    return row


def save(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def summarize(group, rows, name):
    ending = [r[name + '_saldo'] for r in rows]
    diff = [balance - r['escalada_saldo'] for balance, r in zip(ending, rows)]
    return dict(grupo=group, variante=name, rondas=len(rows), mediana=median(ending),
                p10=sorted(ending)[(len(ending)-1)//10], minimo=min(ending),
                pierde_capital=sum(e < 10000 for e in ending),
                alcanza_20000=sum(e >= 20000 for e in ending),
                supera_escalada=sum(d > 0 for d in diff), empata_escalada=diff.count(0),
                diferencia_mediana=median(diff), caida_mediana=median(r[name+'_caida'] for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    practices = load_practices()
    tasks = [('publica', f, '') for f in practices]
    tasks += [('sintetica', f, 1400000+100*i+j) for i, f in enumerate(MARKETS) for j in range(30)]
    tasks += [('bloques_' + f, f, 1410000+100*i+j) for i, f in enumerate(practices) for j in range(30)]
    with ProcessPoolExecutor(max_workers=args.workers, initializer=init, initargs=(practices,)) as pool:
        rows = list(pool.map(evaluate, tasks, chunksize=3))
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT/'rondas.csv', rows)
    summary = [summarize(group, [r for r in rows if r['grupo'] == group], name)
               for group in ('sintetica', 'bloques_anterior', 'bloques_meta')
               for name in ('escalada', 'margen4', 'oscilacion')]
    save(OUT/'resumen.csv', summary)
    for row in summary:
        print(row)


if __name__ == '__main__':
    main()
