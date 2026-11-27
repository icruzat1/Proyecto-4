"""Walk-forward estimates of the price change following an executable entry."""
from itertools import product
from statistics import median

import numpy as np
from numba import njit

from mediana_multimercado import FAMILIES, OUT, save, scenarios
from validate_swing import load_practices
from reference import Account, simulate_trader
from swing30 import Swing30Trader

HORIZONS = (8, 32, 128)
BANDS = (1, 4, 12)  # sixteenths of a quote unit


@njit
def bin_move(move):
    if abs(move) <= 1:
        return 3+move
    if abs(move) <= 4:
        return 5 if move > 0 else 1
    return 6 if move > 0 else 0


@njit
def contexts(prices):
    keys = np.empty((len(prices), 5), np.int32)
    slow = prices[0]*256
    last_sign = 0
    age = 0
    for t, p in enumerate(prices):
        delta = p-prices[max(t-1, 0)]
        if delta:
            age = 0
            last_sign = 1 if delta > 0 else -1
        else:
            age = min(age+1, 8)
        phase = 4*(last_sign+1) + int(age>=1) + int(age>=3) + int(age>=8)
        fast = bin_move(p-prices[max(0, t-8)])
        slow_gap = bin_move((256*p-slow)//256)
        region = min(7, p//32)
        keys[t] = (phase*7+fast, slow_gap*7+fast, region*7+slow_gap,
                   region*12+phase, bin_move(p-prices[max(0,t-64)])*7+slow_gap)
        slow += (p*256-slow)//128
    return keys


@njit
def forecast(prices, keys, horizon):
    # Cache only settled observations. The execution quote is t+1.
    sums = np.zeros((5, 96), np.int64)
    counts = np.zeros((5, 96), np.int64)
    estimates = np.empty((len(prices), 2), np.int64)
    for t, price in enumerate(prices):
        old = t-1-horizon
        if old >= 0:
            observed = price-prices[old+1]
            for k in range(5):
                key = keys[old,k]
                sums[k,key] += 16*observed
                counts[k,key] += 1
        if t and t%2048 == 0:
            sums //= 2
            counts //= 2
        total = 0
        for k in range(5):
            key = keys[t,k]
            # Symmetric rounding keeps a tiny negative estimate from triggering a sale.
            numerator = sums[k,key]
            estimate = np.sign(numerator)*(abs(numerator)//(counts[k,key]+32))
            total += estimate
            if k == 1:
                estimates[t,0] = total
        estimates[t,1] = total
    return estimates


@njit
def trade(prices, estimates, band, mode):
    cash, shares, pending = 10000, 0, 0
    invested = secured = False
    orders = np.zeros(len(prices), np.int8)
    threshold = band*(2 if mode == 0 else 5)
    for t, p in enumerate(prices):
        if pending > 0:
            q = min(pending, max(0, (cash-5)//p))
            if q:
                shares += q
                cash -= q*p+5
        elif pending < 0:
            q = min(shares, -pending)
            if q and cash+q*p >= 5:
                cash += q*p-5
                shares -= q
        score = estimates[t, mode]
        if score > threshold:
            invested = True
        elif score < -threshold:
            invested = False
        if cash+shares*p >= 32000:
            secured = True
        if invested and not secured:
            pending = min(63, max(0, (cash-5)//p))
        else:
            pending = -min(63, shares)
        orders[t] = pending
    return cash + shares*prices[-1], orders


def compare(prices, configs):
    p = np.array(prices, dtype=np.int64)
    keys = contexts(p)
    predictions = {h:forecast(p,keys,h) for h in sorted({c[0] for c in configs})}
    return [trade(p,predictions[h],b,m) for h,b,m in configs]


def main():
    from mediana_multimercado import measure
    practices = load_practices()
    OUT.mkdir(parents=True, exist_ok=True)
    configs = list(product(HORIZONS, BANDS, (0,1)))
    dev = []
    for family, _, prices in scenarios(practices, 9470000, 12):
        dev.append([v for v,_ in compare(prices, configs)])
    balances = np.asarray(dev).reshape(len(FAMILIES),12,len(configs))
    medians = np.median(balances,axis=1)
    # Put the two practice-derived families first; require breadth as a tiebreaker.
    chosen = max(range(len(configs)),key=lambda i:(min(medians[-2:,i]),sum(medians[:,i]>=25000)))
    cfg = configs[chosen]
    print('Segunda regla fijada en desarrollo:', cfg, flush=True)
    def evaluate(family, seed, prices):
        row = measure(family,seed,prices,(256,7,0,1))
        row['selector'] = row.pop('candidata')
        row['ordenes_selector'] = row.pop('ordenes')
        (value,orders), = compare(prices,[cfg])
        account = Account()
        for order, p in zip(orders[:-1],prices[1:]):
            q = int(order)
            account.execute(64+q if q>0 else 128-q if q<0 else 0,p)
        assert value == account.cash+account.shares*prices[-1]
        row.update(condicional=value, ordenes_condicional=account.orders,
                   swing30=simulate_trader(prices, Swing30Trader())[0]["equity"])
        return row
    rows = [evaluate(f,s,p) for f,s,p in scenarios(practices, 9650000, 32)]
    assert len({r['sha256'] for r in rows}) == len(rows)
    save('reserva_condicional.csv',rows)
    save('publicas_condicional.csv',[evaluate(f,'',p) for f,p in practices.items()])
    print('Medianas de reserva (familia, condicional, selector, ancla):')
    for group in (*FAMILIES,'todas'):
        subset = [r for r in rows if group=='todas' or r['familia']==group]
        print(group,*(median(r[k] for r in subset) for k in ('condicional','selector','ancla')))


if __name__ == '__main__':
    main()
