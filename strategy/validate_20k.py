"""Paired assessment of two previously explored targets on new seeds."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from validate_recovery import BASE, MARKETS, evaluate, paired, summary

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/objetivo_20k'
CANDIDATES = [BASE, (4, 0, 0), (4, 16, 0)]


def main():
    tasks = [('recovery', 'reserva', family, 831000 + 100*i + j, 20000, CANDIDATES)
             for i, family in enumerate(MARKETS) for j in range(30)]
    tasks += [('recovery', 'remuestreo', 'bloques_practica', 840000+j, 20000, CANDIDATES)
              for j in range(30)]
    tasks += [('recovery', 'publica', family, '', length, CANDIDATES) for family, length in
              [('completa', 20000), ('inicio', 2000), ('segunda_mitad', 10000)]]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = [row for batch in pool.map(evaluate, tasks) for row in batch]
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'series.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    for group in ('reserva', 'remuestreo'):
        for candidate in CANDIDATES:
            result = summary(*paired('recovery', rows, group, candidate))
            print(group, candidate, result, flush=True)
    for row in rows:
        if row['grupo'] == 'publica':
            print('publica', row['familia'], (row['margen'], row['descuento'], row['tendencia']),
                  'saldo', row['saldo'], 'caida', row['caida'], 'ordenes', row['ordenes'])


if __name__ == '__main__':
    main()
