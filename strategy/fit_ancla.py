"""Screen a small inventory strategy against archived paired rounds (NumPy/Numba)."""
import csv
import itertools
import json
from pathlib import Path

import numpy as np
from numba import njit

from validate_recovery import prices_for
from validate_swing import load_practices
from validate_ancla import stress_prices
from validate_swing30_media import resample_at_same_price
from validate_swing30_protected import resample_blocks

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/ancla'
FIELDS = ('period', 'anchor_mode', 'discount', 'premium', 'core_budget', 'reserve', 'momentum')


@njit
def features(prices, period):
    out = np.empty((len(prices), 9), np.int32)
    anchor = opening = low = high = prev_low = prev_high = prices[0]
    error = travel = active = 0
    for i, price in enumerate(prices):
        if i % period == 0:
            prev_low, prev_high = low, high
            low = high = price
        low, high = min(low, price), max(high, price)
        if i:
            travel += abs(price - prices[i-1])
        if i % 256 == 255:
            active, travel = int(travel >= 320), 0
        diff = 2*(price-anchor)
        drift = anchor-opening
        clipped8 = min(8, max(-8, drift))
        clipped24 = min(24, max(-24, drift))
        out[i] = (diff, 2*price-min(prev_low,low)-max(prev_high,high),
                  diff+drift, active, diff+clipped8, diff+clipped24,
                  diff-clipped8, diff-clipped24, diff-drift)
        error += price - anchor
        if error >= period:
            anchor += 1
            error -= period
        elif error <= -period:
            anchor -= 1
            error += period
    return out


@njit
def screen(prices, indicators, configs):
    result = np.empty(len(configs), np.int64)
    for j, (_, mode, discount, premium, budget, reserve, momentum) in enumerate(configs):
        core = min(63, budget // prices[0])
        cash, shares, pending, deep = 10000, 0, 0, 0
        pivot = prices[0]
        rising = False
        for i, price in enumerate(prices):
            if pending > 0:
                fill = min(pending, max(0, (cash-5)//price))
                if fill:
                    cash -= fill*price+5
                    shares += fill
            elif pending < 0:
                fill = min(shares, -pending)
                if fill and cash+fill*price >= 5:
                    cash += fill*price-5
                    shares -= fill
            # Track the most recent confirmed reversal, independent of holdings.
            if rising:
                pivot = max(pivot, price)
                if price <= pivot-24:
                    rising, pivot = False, price
            else:
                pivot = min(pivot, price)
                if price >= pivot+24:
                    rising, pivot = True, price
            if price <= 8:
                deep = 1
            elif deep == 1 and price >= 24:
                deep = 2
            if deep == 2 and shares <= core:
                deep = 0
            pending = 0
            if price <= 8:
                if cash >= price+5:
                    pending = 63
            elif deep == 2:
                pending = -min(63, shares-core)
            elif deep == 0:
                spread = indicators[i,mode]
                buy = spread <= -2*discount
                sell = spread >= 2*premium
                if momentum and indicators[i,3]:
                    buy = rising and price < 240
                    sell = not rising or price >= 240
                if buy:
                    pending = min(63, max(0, (cash-reserve-5)//price))
                elif shares < core and cash >= price+5:
                    pending = core-shares
                elif sell and shares > core:
                    pending = -min(63, shares-core)
        result[j] = cash + shares*prices[-1]
    return result


def main(adaptive=False):
    practices = load_practices()
    OUT.mkdir(parents=True, exist_ok=True)
    paired = {}
    if adaptive:
        configs = np.array(list(itertools.product((128,512,1024,2048), (0,4,5,6,7,8),
                                                  (2,6,12), (2,8,16), (0,3000),
                                                  (1000,3000), (0,1))), dtype=np.int64)
        with (OUT / 'rondas.csv').open() as stream:
            for row in csv.DictReader(stream):
                group, seed = row['grupo'], int(row['semilla'])
                if group != 'publica' and seed % 100 >= (8 if group == 'estres' else 6):
                    continue
                key = (group, row['familia'], seed, int(row['bloque']))
                paired[key] = {name:int(row[name]) for name in
                               ('mantener','caja','swing30','swing21','protegida','reserva','banda','ancla')}
    else:
        configs = np.array(list(itertools.product((128, 512, 1024), (0, 1, 2), (2, 6, 12),
                                                  (2, 8, 16), (0, 2500, 5000),
                                                  (1000, 3000), (0, 1))), dtype=np.int64)
        source = ROOT / 'evidence/competition/swing30_media/comparacion.csv'
        with source.open() as stream:
            for row in csv.DictReader(stream):
                group = row['grupo']
                seed = int(row['semilla'])
                if group != 'publica' and seed % 100 >= 6:
                    continue
                key = (group, row['familia'], seed, int(row['bloque']))
                peers = paired.setdefault(key, {'mantener':int(row['mantener']), 'caja':10000})
                peers[row['variante']] = int(row['equity'])
    groups, rank, wins, balances = [], [], [], []
    for (group, family, seed, block), peers in paired.items():
        if group == 'publica':
            p = practices[family]
        elif group == 'sintetica':
            p = prices_for(family, seed, 20000)
        elif group == 'estres':
            p = stress_prices(family, seed, 20000)
        elif group in ('mismo_precio','rango'):
            p = resample_at_same_price(practices[family], seed, block)
        else:
            p = resample_blocks(practices[family], seed, block)
        p = np.asarray(p, dtype=np.int64)
        ends = np.empty(len(configs), dtype=np.int64)
        for period in np.unique(configs[:,0]):
            subset = configs[:,0] == period
            ends[subset] = screen(p, features(p, period), configs[subset])
        scores = [(ends > v) + .5*(ends == v) for v in peers.values()]
        groups.append(group)
        rank.append(np.mean(scores, axis=0))
        wins.append(ends > peers['mantener'])
        balances.append(ends)
    groups = np.array(groups)
    rank, wins, balances = map(np.array, (rank, wins, balances))
    # Balance historical increments, original price ranges and synthetic families.
    by_group = []
    group_names = ('bloques','rango','sintetica','estres') if adaptive else ('bloques','mismo_precio','sintetica')
    for group in group_names:
        mask = groups == group
        by_group.append((rank[mask].mean(axis=0) + wins[mask].mean(axis=0)) / 2)
    quality = .5*np.min(by_group, axis=0) + .5*np.mean(by_group, axis=0)
    public_min = balances[groups == 'publica'].min(axis=0)
    minimum = 15000 if adaptive else 10000
    eligible = np.flatnonzero(public_min >= minimum)
    if adaptive and not len(eligible):
        print('Sin candidatas a 15.000 en ambas prácticas. Se aplica el mínimo original de 10.000;',
              'mejor mínimo público', public_min.max(), flush=True)
        eligible = np.flatnonzero(public_min >= 10000)
    if not len(eligible):
        raise RuntimeError('Ninguna configuración preservó el capital en ambas prácticas.')
    best = eligible[np.argmax(quality[eligible])]
    out = dict(zip(FIELDS, map(int, configs[best])))
    prefix = 'adaptativa_' if adaptive else ''
    (OUT / (prefix+'seleccion.json')).write_text(json.dumps(out, indent=2) + '\n')
    with (OUT / (prefix+'desarrollo.csv')).open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow((*FIELDS, 'min_publico', *group_names, 'puntaje_local'))
        writer.writerows((*config, public_min[j], *(values[j] for values in by_group), quality[j])
                         for j,config in enumerate(configs))
    print(len(paired), 'rondas,', len(configs), 'configuraciones,', len(eligible), 'elegibles', out,
          'puntaje local', quality[best], 'mínimo público', public_min[best], flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adaptativa", action="store_true")
    main(parser.parse_args().adaptativa)
