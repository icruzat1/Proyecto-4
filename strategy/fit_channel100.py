"""Reproduce the compact threshold-table search. Requires NumPy and Numba."""
import json
import random
import statistics
from pathlib import Path

import numpy as np
from numba import njit

from validate_scaled import resample
from validate_swing import load_practices

PAIRS = [('price', 'open1024'), ('low256', 'open1024'), ('open256', 'open1024'),
         ('low256', 'high1024'), ('low64', 'open1024'), ('open64', 'high256')]
SEED = 198761


def features(prices):
    columns = {'price': prices}
    for size in (64, 256, 1024):
        low = high = opening = prices[0]
        cols = np.empty((3, len(prices)), np.int32)
        for tick, price in enumerate(prices):
            if tick % size == 0:
                previous_low, previous_high, previous_open = low, high, opening
                low = high = opening = price
            low, high = min(low, price), max(high, price)
            cols[:, tick] = (price - min(low, previous_low), max(high, previous_high) - price,
                             price - previous_open)
        for name, column in zip(('low', 'high', 'open'), cols):
            columns[f'{name}{size}'] = column
    return columns


@njit
def portfolio(prices, cells, actions):
    cash, shares, signal = 10000, 0, 0
    for tick in range(len(prices)):
        price = prices[tick]
        if signal == 1:
            quantity = min(63, (cash - 5) // price)
            if quantity > 0:
                cash -= quantity * price + 5
                shares += quantity
        elif signal == 2:
            quantity = min(63, shares)
            if quantity and cash + quantity * price >= 5:
                cash += quantity * price - 5
                shares -= quantity
        action = actions[cells[tick]]
        if action:
            signal = action
    return cash + shares * prices[-1]


def quantile_cuts(values, levels):
    return np.unique(np.quantile(values, np.arange(1, levels) / levels,
                                 method='inverted_cdf'))


def fit(practices):
    rng = random.Random(SEED)
    training = [np.asarray(series, np.int32) for series in practices]
    development = [np.asarray(resample(p, 2120000 + i*100 + j), np.int32)
                   for i, p in enumerate(practices) for j in range(4)]
    features_by_round = [features(p) for p in training + development]
    best_rank = None
    evaluations = 0
    for first, second in PAIRS:
        for levels in (8, 12, 16):
            bins = [quantile_cuts(np.concatenate([f[key] for f in features_by_round[:2]]), levels)
                    for key in (first, second)]
            ncols = len(bins[1]) + 1
            cells = [(np.searchsorted(bins[0], f[first]) * ncols
                      + np.searchsorted(bins[1], f[second])).astype(np.int32)
                     for f in features_by_round]
            actions = np.zeros((len(bins[0]) + 1) * ncols, np.uint8)
            for attempt in range(2):
                if attempt:
                    for i in rng.sample(range(len(actions)), len(actions)//6):
                        actions[i] = rng.randrange(3)
                last_score = -1
                for _ in range(5):
                    order = list(range(len(actions)))
                    rng.shuffle(order)
                    for i in order:
                        current = int(actions[i])
                        best_score = -1
                        for offset in range(3):
                            actions[i] = (current + offset) % 3
                            values = [portfolio(p, c, actions) for p, c in zip(training, cells)]
                            score = min(values) + 0.12 * min(150000, max(values))
                            if score > best_score:
                                best_score, best_action = score, actions[i]
                        actions[i] = best_action
                        evaluations += 3
                    if best_score == last_score:
                        break
                    last_score = best_score
                    public = [portfolio(p, c, actions) for p, c in zip(training, cells)]
                    dev = [portfolio(p, c, actions) for p, c in zip(development, cells[2:])]
                    rank = (min(100000, min(public)), sum(v >= 75000 for v in dev),
                            sum(v >= 10000 for v in dev), statistics.median(dev), -len(actions))
                    if best_rank is None or rank > best_rank:
                        best_rank = rank
                        winner = dict(features=[first, second], levels=levels,
                                      cuts=[b.tolist() for b in bins], actions=actions.tolist(),
                                      public=public, development=dev)
    return dict(seed=SEED, evaluations=evaluations, winner=winner)


if __name__ == '__main__':
    path = Path(__file__).resolve().parents[1] / 'build/channel100/fit.json'
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(fit(list(load_practices().values())), indent=2) + '\n')
    print(path)
