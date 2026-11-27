"""Causal market selection experiment, using the full round in the course CSV."""
import csv
import hashlib
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np
from numba import njit

from ancla import AnclaTrader
from compare import course_benchmark
from reference import Account, simulate_trader
from validate_ancla import STRESS, stress_prices
from validate_recovery import MARKETS, prices_for
from validate_swing import load_practices
from validate_swing30_media import resample_at_same_price
from validate_swing30_protected import resample_blocks

OUT = Path(__file__).resolve().parents[1] / 'evidence/competition/mediana_multimercado'
FAMILIES = (*MARKETS, *STRESS, 'bloques_anterior', 'rango_anterior')
PARAMS = list(product((64, 256, 1024), (1, 3, 7), (0, 1500), (0, 1)))
# score memory in blocks, protected cash, and optional override at low quotes
# are fixed for a whole round. Experts observe only the incoming price.


@njit
def signals(prices):
    periods = (8, 32, 128, 512)
    levels = (1, 4, 12)
    # Paired mean-reversion and trend rules plus cash, buy/hold and floor rebound.
    states = np.zeros(27, np.int8)
    states[1] = 1
    anchors = np.full(4, prices[0]*256)
    result = np.empty((len(prices), 27), np.int8)
    for t, p in enumerate(prices):
        if p <= 8:
            states[2] = 1
        elif p >= 24:
            states[2] = 0
        for j, period in enumerate(periods):
            gap = p*256 - anchors[j]
            for k, level in enumerate(levels):
                ix = 3 + 2*(3*j+k)
                if abs(gap) >= 256*level:
                    states[ix] = int(gap < 0)
                    states[ix+1] = int(gap > 0)
            anchors[j] += gap // period
        result[t] = states
    return result


@njit
def run_round(prices, states, block, memory, reserve, use_floor):
    # Score a one-share virtual position in sixteenths of a price unit.
    # This switching cost is a selection heuristic. Real orders pay 5 each.
    scores = np.zeros(states.shape[1], np.int64)
    cash, shares, pending, orders = 10000, 0, 0, 0
    decisions = np.zeros(len(prices), np.int64)
    best = 0
    secured = False
    for t, p in enumerate(prices):
        if t >= 2:
            for k in range(len(scores)):
                held = states[t-2, k]
                scores[k] += held * 16 * (p - prices[t-1])
                scores[k] -= 2 * abs(states[t-1, k] - held)
        if pending > 0:
            q = min(pending, max(0, (cash-5)//p))
            if q:
                cash -= q*p+5
                shares += q
                orders += 1
        elif pending < 0:
            q = min(-pending, shares)
            if q and cash+q*p >= 5:
                cash += q*p-5
                shares -= q
                orders += 1
        if (t+1) % block == 0:
            best = np.argmax(scores)
            for k in range(len(scores)):
                scores[k] = scores[k]*memory//(memory+1)
        long_signal = states[t, best]
        if use_floor and states[t, 2]:
            long_signal = 1
        if cash+shares*p >= 32000:
            secured = True
        if long_signal and not secured:
            pending = min(63, max(0, (cash-reserve-5)//p))
        else:
            pending = -min(63, shares)
        decisions[t] = pending
    return cash+shares*prices[-1], orders, decisions


def scenarios(practices, start, count):
    length = len(practices['anterior'])
    for i, family in enumerate(FAMILIES):
        for j in range(count):
            seed = start + i*100 + j
            if family in MARKETS:
                prices = prices_for(family, seed, length)
            elif family in STRESS:
                prices = stress_prices(family, seed, length)
            else:
                generator = resample_blocks if family.startswith('bloques') else resample_at_same_price
                prices = generator(practices['anterior'], seed, (64, 128, 256, 512)[j%4])
            yield family, seed, prices


def save(name, rows):
    with (OUT/name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def choose(practices):
    balances = []
    for _, _, prices in scenarios(practices, 9170000, 8):
        p = np.asarray(prices, dtype=np.int64)
        s = signals(p)
        balances.append([run_round(p, s, *cfg)[0] for cfg in PARAMS])
    a = np.asarray(balances).reshape(len(FAMILIES), 8, len(PARAMS))
    by_family = np.median(a, axis=1)
    # Prioritize coverage and the weakest families, then typical paired performance.
    quality = [(int(sum(m >= 25000)), np.quantile(m, .25), np.median(m))
               for m in by_family.T]
    idx = max(range(len(PARAMS)), key=quality.__getitem__)
    return PARAMS[idx]


def measure(family, seed, prices, cfg):
    p = np.asarray(prices, dtype=np.int64)
    if np.min(p) < 1 or np.max(p) > 255:
        raise ValueError('Precio fuera del rango SPI')
    end, orders, decisions = run_round(p, signals(p), *cfg)
    # Replay orders independently using the project's reference account and next quote.
    account = Account()
    for order, price in zip(decisions[:-1], prices[1:]):
        code = 64+int(order) if order > 0 else 128-int(order) if order < 0 else 0
        account.execute(code, price)
    assert (account.cash+account.shares*prices[-1], account.orders) == (end, orders)
    return dict(familia=family, semilla=seed, ticks=len(p), sha256=hashlib.sha256(bytes(prices)).hexdigest(),
                candidata=end, ancla=simulate_trader(prices, AnclaTrader())[0]['equity'],
                mantener=course_benchmark(prices)[0], ordenes=orders)


def main():
    practices = load_practices()
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = choose(practices)
    print('Configuración fijada en desarrollo:', cfg, flush=True)
    reserve = [measure(f, s, p, cfg) for f, s, p in scenarios(practices, 9310000, 32)]
    assert len({r['sha256'] for r in reserve}) == len(reserve)
    save('reserva.csv', reserve)
    save('publicas.csv', [measure(f, '', p, cfg) for f,p in practices.items()])
    summaries = []
    for group in (*FAMILIES, 'todas'):
        rows = [r for r in reserve if group == 'todas' or r['familia'] == group]
        for name in ('candidata', 'ancla', 'mantener'):
            values = [r[name] for r in rows]
            summaries.append(dict(familia=group, modelo=name, n=len(rows), mediana=median(values),
                                  bajo_10000=sum(v<10000 for v in values),
                                  alcanza_25000=sum(v>=25000 for v in values)))
    save('resumen.csv', summaries)


if __name__ == '__main__':
    main()
