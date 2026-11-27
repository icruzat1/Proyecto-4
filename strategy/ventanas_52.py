"""Compare fixed trading rules on paired historical sessions."""
import csv
import gzip
import random
from collections import defaultdict
from pathlib import Path
from statistics import median

from ancla import AnclaTrader
from channel100r import ReserveTrader
from compare import course_benchmark
from reference import Account, simulate_trader
from swing30 import Swing30Trader
from validate_swing import load_practices

OUT = Path(__file__).resolve().parents[1] / 'evidence/competition/ventanas_52'
SEED = 20261118
DAYS = 52


class EntradaParcial:
    """Small opening position, add on strength, exit after a trailing reversal."""
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.peak = self.trough = None
        self.invested = False

    def receive(self, price):
        self.account.execute(self.pending, price)
        if self.peak is None:
            self.peak = self.trough = price
            self.pending = 64 + min(63, (self.account.cash // 4 - 5) // price)
            return self.pending
        self.peak = max(self.peak, price)
        self.trough = min(self.trough, price)
        if self.invested and price * 100 <= self.peak * 90:
            self.invested = False
            self.trough = price
        elif not self.invested and price * 100 >= self.trough * 106:
            self.invested = True
            self.peak = price
        if self.invested:
            q = min(63, max(0, (self.account.cash - 5) // price))
            self.pending = 64 + q if q else 0
        elif price * 100 <= self.peak * 90 and self.account.shares:
            self.pending = 128 + min(63, self.account.shares)
        else:
            self.pending = 0
        return self.pending


MODELS = {'ancla': AnclaTrader, 'canal100r': ReserveTrader,
          'swing30': Swing30Trader, 'entrada_parcial': EntradaParcial}


def evaluate(prices):
    result = {name: simulate_trader(prices, cls())[0]['equity'] for name, cls in MODELS.items()}
    result['mantener'] = course_benchmark(prices)[0]
    return result


def intervals(sessions, symbol):
    if symbol == "nflx":
        # The timestamp-free UCSD panel is missing a session in November.
        # Use only the continuous stretch with corroborated closes before it.
        early = [d for d in sessions if d < "2016-11-15"]
        starts = list(range(len(early) - DAYS + 1))
        split = len(starts) // 2
        rng = random.Random(SEED)
        for start in (rng.choice(starts[:split]), rng.choice(starts[split:])):
            yield early[start:start+DAYS]
        return

    n = min(3, len(sessions) // DAYS)
    if n < 2:
        raise ValueError('Se necesitan al menos 104 sesiones')
    # Uniform among valid sets of n disjoint chronological windows.
    slots = random.Random(SEED).sample(range(len(sessions) - n * DAYS + n), n)
    for i, slot in enumerate(sorted(slots)):
        start = slot + i * (DAYS - 1)
        yield sessions[start:start+DAYS]


def write(name, rows):
    with (OUT / name).open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = []
    for file in sorted(OUT.glob('*.csv.gz')):
        days = defaultdict(list)
        last = ''
        with gzip.open(file, 'rt') as stream:
            for row in csv.DictReader(stream):
                stamp = row['utc']
                if stamp <= last:
                    raise ValueError(f'Minutos duplicados o desordenados en {file}')
                days[stamp[:10]].append(float(row['close']))
                last = stamp
        for window in intervals(sorted(days), file.name.split('.')[0]):
            closing = [p for d in window for p in days[d]]
            for span in (15, 25, 50):
                quotes = [max(1, min(255, round(128 + 127 * (p / closing[0] - 1) * 100 / span))) for p in closing]
                rows.append(dict(mercado=file.name.split('.')[0].upper(), inicio=window[0], fin=window[-1],
                                 sesiones=len(window), ticks=len(quotes), escala_pct=span,
                                 ticks_limite=sum(p in (1, 255) for p in quotes), **evaluate(quotes)))
    write('rondas.csv', rows)
    summary = []
    for market in sorted({r['mercado'] for r in rows}):
        for span in (15, 25, 50):
            values = [r for r in rows if r['mercado']==market and r['escala_pct']==span]
            summary.append(dict(mercado=market, escala_pct=span, ventanas=len(values),
                                **{k: median(r[k] for r in values) for k in (*MODELS, 'mantener')}))
    write('medianas.csv', summary)
    write('controles.csv', [dict(serie=k, **evaluate(p)) for k,p in load_practices().items()])
    for row in summary:
        if row['escala_pct'] == 25:
            print(row)


if __name__ == '__main__':
    main()
