"""Paired 52-session experiment. Run from proyecto-4 with numpy and numba."""
import csv
import gzip
import random
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np
from numba import njit

from ancla import AnclaTrader
from compare import course_benchmark
from reference import Account, simulate_trader
from swing30 import Swing30Trader
from validate_swing import load_practices
from ventanas_52 import EntradaParcial

ROOT = Path(__file__).resolve().parents[1] / 'evidence/competition'
OUT = ROOT / 'mediana25_historica'
FAMILIES = ('ruptura', 'tendencia', 'reversion', 'retroceso')
SEED = 20261118


def read_days(*files):
    days = defaultdict(list)
    for file in files:
        last = None
        with gzip.open(file, 'rt') as f:
            for r in csv.DictReader(f):
                day = r['utc'][:10] if 'utc' in r else r['date']
                stamp = (day, r['utc'] if 'utc' in r else int(r['minute']))
                if last is not None and stamp <= last:
                    raise ValueError((file, stamp))
                days[day].append(float(r['close']))
                last = stamp
    return days


def blocks(days, eligible, count):
    dates = sorted(d for d in days if eligible(d))
    offsets = sorted(random.Random(SEED).sample(range(len(dates)-count*52+count), count))
    for i, offset in enumerate(offsets):
        start = offset+i*51
        selected = dates[start:start+52]
        assert len(selected) == 52
        yield (selected[0], selected[-1], np.array([p for d in selected for p in days[d]]))


def windows():
    dev, test = [], []
    for sym in ('AMZN', 'GOOGL', 'MSFT', 'NVDA', 'TSLA', 'AAPL', 'FB', 'NFLX'):
        days = read_days(OUT / f'ucsd_{sym}.csv.gz')
        if sym in ('AAPL', 'FB', 'NFLX'):
            test.extend([('META' if sym == 'FB' else sym, *b) for b in
                         blocks(days, lambda d: d > '2016-11-18', 2)])
        else:
            dev.extend([(sym, *b) for b in blocks(days, lambda d: True, 1)])
    for sym in ('aapl', 'amd', 'meta'):
        days = read_days(OUT / f'feb_{sym}.csv.gz', ROOT / f'ventanas_52/{sym}.csv.gz')
        dev.extend([(sym.upper(), *b) for b in blocks(days, lambda d: d >= '2026-07-09', 1)])
        test.extend([(sym.upper(), *b) for b in blocks(days, lambda d: d < '2026-07-09',
                                                      2 if sym == 'amd' else 1)])
    return dev, test


def quotes(raw, span):
    return np.clip(np.rint(128+127*(raw/raw[0]-1)*100/span), 1, 255).astype(np.int64)


@njit
def run(prices, family, period, band, exposure, probe, trace):
    cash, shares, pending, orders = 10000, 0, 0, 0
    peak, drawdown = cash, 0
    target = (cash-5)*probe//100//prices[0]
    avg = slow = float(prices[0])
    hi = lo = prices[0]
    state = -1
    tape = np.zeros(len(prices) if trace else 0, np.uint8)
    for tick, price in enumerate(prices):
        if pending > 0:
            size = min(pending, max(0, (cash-5)//price))
            if size:
                cash -= size*price+5
                shares += size
                orders += 1
        elif pending < 0:
            size = min(-pending, shares)
            if size and cash+size*price >= 5:
                cash += size*price-5
                shares -= size
                orders += 1
        equity = cash+shares*price
        peak = max(peak, equity)
        drawdown = max(drawdown, peak-equity)
        new_state = state
        if family == 0:
            # The FPGA sees ticks only. A 390-tick block approximates a trading session.
            phase = tick % 390
            if phase == 0:
                lo = hi = price
            if phase < period:
                lo, hi = min(lo, price), max(hi, price)
            elif price >= hi+band:
                new_state = 1
            elif price <= lo-band:
                new_state = 0
        elif tick >= period:
            diff = price-avg
            if family == 1:
                if diff >= band:
                    new_state = 1
                elif diff <= -band:
                    new_state = 0
            elif family == 2:
                if diff <= -band:
                    new_state = 1
                elif diff >= band:
                    new_state = 0
            else:
                if avg > slow and diff <= -band:
                    new_state = 1
                elif avg < slow-band or diff >= 2*band:
                    new_state = 0
        avg += (price-avg)/period
        slow += (price-slow)/(period*8)
        if new_state != state:
            target = max(0, equity-5)*exposure//100//price if new_state == 1 else 0
            state = new_state
        pending = min(63, target-shares, max(0, (cash-5)//price)) if target > shares else -min(63, shares-target)
        if trace:
            tape[tick] = (64+pending if pending > 0 else 128-pending if pending < 0 else 0)
    return equity, orders, drawdown, tape


def write(name, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def select(dev):
    # Objective gives each training instrument one vote. Use 25k coverage as tie-break.
    best, grid = [], []
    for family in range(4):
        options = []
        for period, band, exposure, probe in product(
                ((5,15,30,60) if family == 0 else (8,32,128,512)), (1,2,4,8),
                (50,75,100), (0,25)):
            cfg = family, period, band, exposure, probe
            scores = [run(p, *cfg, False)[0] for p in dev]
            key = (median(scores), sum(v>=25000 for v in scores), min(scores))
            options.append((key, cfg))
            grid.append(dict(familia=FAMILIES[family], periodo=period, banda=band,
                             posicion=exposure, apertura=probe, mediana=key[0], sobre_meta=key[1],
                             peor=key[2]))
        best.append(max(options))
    write('ajuste.csv', grid)
    return {FAMILIES[cfg[0]]:cfg for _, cfg in best}, FAMILIES[max(best)[1][0]]


def checked(prices, cfg):
    equity, orders, dd, tape = run(prices, *cfg, True)
    account = Account()
    for decision, price in zip(tape[:-1], prices[1:]):
        account.execute(int(decision), int(price))
    assert (account.cash+account.shares*prices[-1], account.orders) == (equity, orders)
    n = len(prices)//2
    assert np.array_equal(tape[:n], run(prices[:n], *cfg, True)[3])
    return equity, orders, dd


def best_single_round_trip(prices):
    """Upper bound on any one entry and exit, ignoring fees, latency and size limits."""
    low = prices[0]
    ratio = 1.0
    for price in prices:
        low = min(low, price)
        ratio = max(ratio, price / low)
    return int(round(10000 * ratio))


def main():
    dev, holdout = windows()
    controls = load_practices()
    configs, winner = select([quotes(d[3], 25) for d in dev] +
                             [np.array(p, dtype=np.int64) for p in controls.values()])
    print('Seleccionada:', winner, configs, flush=True)
    write('periodos_ajuste.csv', [dict(mercado=m,inicio=a,fin=b,ticks=len(p)) for m,a,b,p in dev])
    rows = []
    def measure(m, a, b, p, span):
        plain = p.tolist()
        result = dict(mercado=m,inicio=a,fin=b,banda=span,ticks=len(p),
                      saturados=int(np.sum((p==1)|(p==255))))
        for name, cls in [('ancla',AnclaTrader),('swing30',Swing30Trader),('parcial',EntradaParcial)]:
            result[name] = simulate_trader(plain, cls())[0]['equity']
        result['mantener'] = course_benchmark(plain)[0]
        result['techo_una_operacion'] = best_single_round_trip(plain)
        for name,cfg in configs.items():
            val, orders, dd = checked(p,cfg)
            result[name] = val
            if name == winner:
                result.update(ordenes=orders,caida_max=dd)
        return result
    for m,a,b,raw in holdout:
        for span in (15,25,50):
            rows.append(measure(m,a,b,quotes(raw,span),span))
    write('reserva.csv',rows)
    write('controles.csv',[measure(m,'','',np.array(p,dtype=np.int64),0) for m,p in controls.items()])
    for m in ('AAPL','AMD','META','NFLX'):
        group=[r for r in rows if r['mercado']==m and r['banda']==25]
        print(m,len(group),{k:median(r[k] for r in group) for k in ('ancla','swing30','parcial','mantener',*configs)})


if __name__ == '__main__':
    main()
