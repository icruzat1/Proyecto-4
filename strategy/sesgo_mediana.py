"""Compare long-biased rules on disjoint calibration and later 20,000-tick windows."""
import csv
import random
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np
from numba import njit

from diagnostico_20000 import sample_windows, measures, tape_for, hold_tape
from ensayo_literatura import OUT as DATA, read_days, quotes
from ancla import AnclaTrader
from validate_swing import load_practices

OUT = DATA.parent / 'sesgo_mediana'
N = 20000


def rounds():
    rng = random.Random(18112026)
    for m, old in [('AAPL','AAPL'),('AMD',None),('META','FB'),('NFLX','NFLX')]:
        sources = [[DATA/f'ucsd_{old}.csv.gz']] if old else []
        if m != 'NFLX':
            sources.append([DATA/f'feb_{m.lower()}.csv.gz', DATA.parent/f'ventanas_52/{m.lower()}.csv.gz'])
        for src in sources:
            days = read_days(*src)
            dates = sorted(days)
            slots = sorted(rng.sample(range(len(dates)-153),3))
            for j,slot in enumerate(slots):
                ds = dates[slot+51*j:slot+51*j+52]
                raw = [p for d in ds for p in days[d]]
                offset = rng.randint(max(1,len(raw)-N-len(days[ds[-1]])+1),min(len(raw)-N,len(days[ds[0]])-1))
                yield ('ajuste' if j==0 else 'reserva',m,ds[0],ds[-1],offset,np.array(raw[offset:offset+N]))


@njit
def simulate(p, family, period, width, base, stop, trace=False):
    cash, shares, order = 10000,0,0
    target = (cash-5)*base//100//p[0]
    state = 0
    avg = slow = peak = low = float(p[0])
    tape = np.zeros(len(p) if trace else 0,np.uint8)
    for i,price in enumerate(p):
        if order>0:
            q = min(order,max(0,cash-5)//price)
            if q:
                shares += q
                cash -= q*price+5
        elif order<0:
            q = min(shares,-order)
            if q and cash+q*price>=5:
                shares -= q
                cash += q*price-5
        equity = cash+shares*price
        peak = max(peak,price)
        low = min(low,price)
        # Three entry and exit rules, all with a long bias from the first tick.
        next_state = state
        if family == 0:  # Buy dips and sell rallies around a slow average.
            if price <= avg-width:
                next_state = 1
            elif price >= avg+stop:
                next_state = -1
        elif family == 1:  # Buy strength, scale down after a trailing reversal.
            if state!=1 and price >= low+width:
                next_state = 1
            elif state==1 and price <= peak-stop:
                next_state = -1
        else:  # Hold through trends, trade back toward the mean in ranges.
            fair = avg-slow
            if fair >= width or price <= avg-width:
                next_state = 1
            elif fair <= -width or price >= avg+stop:
                next_state = -1
        if next_state != state:
            state = next_state
            peak = low = price
            # Retain half the opening allocation when scaling down.
            exposure = 100 if state==1 else base//2
            target = max(0,equity-5)*exposure//100//price
        gap = target-shares
        order = min(63,gap,max(0,cash-5)//price) if gap>0 else max(-63,gap)
        avg += (price-avg)/period
        slow += (price-slow)/(8*period)
        if trace:
            tape[i] = 64+order if order>0 else 128-order if order<0 else 0
    return equity,tape


def save(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/name).open('w', newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    periods=list(rounds())
    training=[(m,quotes(raw,25)) for g,m,a,b,o,raw in periods if g=='ajuste']
    training.extend([('oficial',np.array(p)) for p in load_practices().values()])
    options={}
    for family in range(3):
        best=None
        for period,width,base,stop in product(([8] if family==1 else [8,32,128,512,2048]),[1,2,4,8,16],[25,50,75,100],[1,3,8,16,32]):
            cfg=(family,period,width,base,stop)
            scores={}
            for m,p in training:
                scores.setdefault(m,[]).append(simulate(p,*cfg)[0])
            med=[median(s) for s in scores.values()]
            key=(sum(v>=18000 for v in med),min(med),median(med))
            if best is None or key>best[0]:
                best=(key,cfg)
        options[family]=best
    winner=max(options,key=lambda k:options[k][0])
    print('selección',options,winner,flush=True)
    out=[]
    def evaluate(g,m,a,b,o,p,span):
        row=dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,ticks=len(p),banda=span)
        assert len(p)==N
        for family,(key,cfg) in options.items():
            final,tape=simulate(p,*cfg,True)
            assert np.array_equal(tape[:800],simulate(p[:800],*cfg,True)[1])
            s=measures(p,tape)
            assert final==s['final']
            row['regla_'+str(family)]=final
            if family==winner:
                row.update(candidata=final,caida=s['caida_max_pct'],comision=s['comisiones'])
        row['ancla']=measures(p,tape_for(p,AnclaTrader()))['final']
        row['mantener']=measures(p,hold_tape(p,100))['final']
        out.append(row)
    for g,m,a,b,o,raw in periods:
        for span in ((15,25,50) if g=='reserva' else (25,)):
            evaluate(g,m,a,b,o,quotes(raw,span),span)
    for m,a,b,o,n,raw in sample_windows():
        evaluate('graficos',m,a,b,o,quotes(raw,25),25)
    for m,p in load_practices().items():
        evaluate('practica',m,'','',0,np.array(p),0)
    save('resultados.csv',out)
    save('seleccion.csv',[dict(familia=f,config=cfg,criterio=key,seleccion=f==winner) for f,(key,cfg) in options.items()])


if __name__=='__main__':
    main()
