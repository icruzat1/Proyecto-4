"""Paired, exact-length windows for attributing final equity to position and fees."""
import csv
import random

import numpy as np
from threadpoolctl import threadpool_limits

from ancla import AnclaTrader
from ensayo_literatura import OUT as DATA, quotes, read_days, windows
from piso_18k import execute, score_rule, train
from reference import Account
from swing30 import Swing30Trader
from validate_swing import load_practices

OUT = DATA.parent / 'diagnostico_20000'
SEED = 20261119
LENGTH = 20000


def sample_windows():
    rng = random.Random(SEED)
    for symbol in ('AAPL', 'AMD', 'META', 'NFLX'):
        sources = []
        if symbol != 'AMD':
            name = 'FB' if symbol == 'META' else symbol
            sources.append(([DATA / f'ucsd_{name}.csv.gz'], 3 if symbol == 'NFLX' else 1))
        if symbol != 'NFLX':
            name = symbol.lower()
            sources.append(([DATA / f'feb_{name}.csv.gz', DATA.parent / f'ventanas_52/{name}.csv.gz'],
                            3 if symbol == 'AMD' else 2))
        for files, count in sources:
            days = read_days(*files)
            dates = sorted(days)
            # Uniformly sample disjoint blocks of 52 dates, then an interior minute offset.
            slots = sorted(rng.sample(range(len(dates) - 52 * count + count), count))
            for j, slot in enumerate(slots):
                start = slot + 51 * j
                selected = dates[start:start+52]
                raw = [p for d in selected for p in days[d]]
                lo = max(1, len(raw) - LENGTH - len(days[selected[-1]]) + 1)
                hi = min(len(raw) - LENGTH, len(days[selected[0]]) - 1)
                offset = rng.randint(lo, hi)
                p = np.array(raw[offset:offset + LENGTH])
                assert len(selected) == 52 and len(p) == LENGTH
                yield symbol, selected[0], selected[-1], offset, len(raw), p


class AnclaReserva(AnclaTrader):
    """Cap each buy by the cash left above 5,000 at the decision price."""
    def decide(self, price):
        decision = super().decide(price)
        if decision >> 6 == 1:
            q = min(decision & 63, max(0, self.account.cash - 5000 - 5) // price)
            return 64 + q if q else 0
        return decision


class AnclaApertura(AnclaTrader):
    """Buy a 25% starter lot on the first decision, then use ordinary Ancla."""
    def __init__(self):
        super().__init__()
        self.first = True

    def decide(self, price):
        if self.first:
            self.first = False
            size = min(63, (2500-5)//price)
            return 64+size if size else 0
        return super().decide(price)


class AnclaBase(AnclaTrader):
    """Keep the initial shares as a core; trade the remaining position with Ancla."""
    def __init__(self):
        super().__init__()
        self.base = None

    def decide(self, price):
        if self.base is None:
            self.base = min(63, (2500-5)//price)
            return 64+self.base if self.base else 0
        tradable = max(0, self.account.shares-self.base)
        if self.exiting and not tradable:
            self.exiting = False
        decision = super().decide(price)
        if decision >> 6 == 2:
            size = min(decision & 63, tradable)
            return 128+size if size else 0
        return decision


class AnclaRebote(AnclaBase):
    """Keep the core, allow one extra 63-share tranche after a two-unit rebound below 24."""
    def __init__(self):
        super().__init__()
        self.trough = None
        self.tranche = False

    def decide(self, price):
        decision = super().decide(price)
        if price >= 24:
            self.trough = None
            self.tranche = False
        elif price <= 8 or self.trough is not None:
            self.trough = price if self.trough is None else min(self.trough, price)
            if not self.tranche and price >= self.trough + 2:
                size = min(63, max(0, self.account.cash-3000-5)//price)
                if size:
                    self.tranche = True
                    return 64+size
            if decision >> 6 == 1:
                return 0
        return decision


def tape_for(prices, trader):
    return [trader.receive(int(p)) for p in prices]


def hold_tape(prices, pct):
    # Buy the initial lot at the next available prices, across multiple ticks if needed.
    account, pending = Account(), 0
    target = (10000-5)*pct//100//int(prices[0])
    tape = []
    for p in prices:
        account.execute(pending, int(p))
        size = min(63, target-account.shares, max(0,account.cash-5)//int(p))
        pending = 64+size if size else 0
        tape.append(pending)
    return tape


def measures(prices, tape):
    acct = Account()
    shares, last, peak, previous_order = 0, int(prices[0]), 10000, 0
    occupied = exposure = gross = dd = buys = sells = 0
    first = None
    for i, (p, order) in enumerate(zip(prices, tape)):
        p = int(p)
        gross += shares*(p-last)
        acct.execute(previous_order, p)
        if acct.shares > shares:
            buys += 1
            if first is None:
                first = i+1
        sells += int(acct.shares < shares)
        shares, last, previous_order = acct.shares, p, int(order)
        equity = acct.cash + shares*p
        peak = max(peak, equity)
        dd = max(dd, (peak-equity)/peak)
        if i+1 < len(prices):
            occupied += int(shares > 0)
            exposure += shares*p/equity if equity else 0
    fees = 5*(buys+sells)
    assert buys+sells == acct.orders and equity == 10000 + gross-fees
    return dict(final=equity, primera_compra_tick=first, compras=buys, ventas=sells,
                comisiones=fees, resultado_bruto=gross, tiempo_con_acciones_pct=100*occupied/(len(prices)-1),
                capital_invertido_pct=100*exposure/(len(prices)-1), caida_max_pct=100*dd)


def main():
    development, _ = windows()
    training = [quotes(raw,span) for m,_,_,raw in development
                if m in ('AMZN','GOOGL','MSFT','NVDA','TSLA') for span in (15,25,50)]
    models = train(training)
    rows = []
    def evaluate(m, start, end, offset, available, p, span):
        assert len(p) == LENGTH
        signal = score_rule(p,models,('mixta',256,1.0),{})
        tapes = {name:tape_for(p,model()) for name,model in
                 [('Ancla',AnclaTrader),('Ancla reserva 5000',AnclaReserva),
                  ('Ancla apertura',AnclaApertura),('Ancla base',AnclaBase),
                  ('Ancla base y rebote',AnclaRebote),('Swing30',Swing30Trader)]}
        tapes['Mantener'] = hold_tape(p,100)
        for name, cool in [('Mixta',4),('Mixta pausa 128',128)]:
            value, fills, tape = execute(p,signal,.25,.25,35,cool,18400,True)
            tapes[name] = tape
            check = measures(p,tape)
            assert check['final'] == value and check['compras']+check['ventas'] == fills
        for name,tape in tapes.items():
            rows.append(dict(mercado=m,inicio=start,fin=end,desplazamiento=offset,
                             disponibles=available,ticks=len(p),banda=span,modelo=name,
                             **measures(p,tape)))
    for m,a,b,offset,n,raw in sample_windows():
        for span in (15,25,50):
            evaluate(m,a,b,offset,n,quotes(raw,span),span)
    for m,p in load_practices().items():
        evaluate(m,'oficial','',0,len(p),np.array(p),0)
    OUT.mkdir(exist_ok=True)
    with (OUT/'operaciones.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
