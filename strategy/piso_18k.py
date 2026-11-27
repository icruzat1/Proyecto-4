"""Maximize the worst 52-session result, with a separate confirmation per stock."""
from pathlib import Path
import csv
from itertools import product
from statistics import median

import numpy as np
from numba import njit
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from ancla import AnclaTrader
from ensayo_literatura import OUT as DATA, read_days, blocks, quotes, windows, run as opening
from reference import Account, simulate_trader
from swing30 import Swing30Trader
from validate_swing import load_practices

OUT = DATA.parent / 'piso_18k'
GOAL = 18000
SPANS = (15,25,50)


def save(name, rows):
    with (OUT / name).open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


@njit
def features(p):
    out = np.zeros((len(p), 20), np.float32)
    avgs = np.full(5, float(p[0]))
    previous = age = 0
    volatility = 1.
    for i, price in enumerate(p):
        delta = price-p[max(0,i-1)]
        if delta:
            previous = np.sign(delta)
            age = 0
        else:
            age += 1
        volatility += (abs(delta)-volatility)/64
        for k, period in enumerate((4,16,64,256,1024)):
            out[i,k] = price-avgs[k]
            avgs[k] += (price-avgs[k])/period
            out[i,5+k] = price-p[max(0,i-period)]
        out[i,10:14] = np.array((price, min(age,64), previous, volatility))
        for k in range(4):
            out[i,14+k] = p[max(0,i-k)]-p[max(0,i-k-1)]
        out[i,18] = price-p[0]
        out[i,19] = i % 390
    return out


def train(train_rounds):
    models = {}
    for horizon in (4,32,256):
        x,y = [],[]
        for price in train_rounds:
            # Label starts at execution on t+1, and never crosses the round boundary.
            ix = np.arange(0,len(price)-1-horizon,3)
            x.append(features(price)[ix])
            y.append(np.clip(price[ix+1+horizon]-price[ix+1],-16,16))
        model = HistGradientBoostingRegressor(max_iter=60, max_leaf_nodes=12,
                min_samples_leaf=180, l2_regularization=30, early_stopping=False, random_state=18)
        model.fit(np.concatenate(x), np.concatenate(y))
        models[horizon] = model
    return models


@njit
def pivots(prices, enter, leave, stop, style):
    """Track a trough while flat and a peak while long. Include pullback reentries."""
    result = np.zeros(len(prices),np.float32)
    high = low = anchor = float(prices[0])
    long = False
    for i,p in enumerate(prices):
        high, low = max(high,p), min(low,p)
        if long:
            take = style != 0 and p >= anchor+leave
            trail = style != 1 and high-p >= leave
            if take or trail or p <= anchor-stop:
                long = False
                low = high = p
        else:
            if (style != 2 and p-low >= enter) or (style == 2 and high-p >= enter):
                long = True
                high = low = anchor = p
        result[i] = 1 if long else -1
    return result


@njit
def execute(prices, score, enter, exit_band, base, cooldown, secure, trace):
    cash,shares,pending,n = 10000,0,0,0
    state,locked,last = False,False,-100000
    tape = np.zeros(len(prices) if trace else 0,np.uint8)
    for t,p in enumerate(prices):
        if pending > 0:
            q = min(pending,max(0,(cash-5)//p))
            if q:
                shares += q
                cash -= q*p+5
                n += 1
        elif pending < 0:
            q = min(-pending,shares)
            if q and cash+q*p>=5:
                cash += q*p-5
                shares -= q
                n += 1
        equity=cash+shares*p
        # Allow for liquidation in multiple orders and next-tick slippage.
        if secure and equity-5*((shares+62)//63)>=secure:
            locked = True
        if t-last>=cooldown:
            if not state and score[t]>=enter:
                state,last = True,t
            elif state and score[t]<=-exit_band:
                state,last = False,t
        desired = 0 if locked else ((equity-5)//p if state else int((equity-5)*base/100)//p)
        gap = desired-shares
        # Hysteresis for the fractional core. Avoid paying fees for rounding trades.
        if not locked and not state and base and abs(gap)<max(3,shares//10):
            gap = 0
        pending = min(63,gap,max(0,(cash-5)//p)) if gap>0 else max(-63,gap,-shares)
        if trace:
            tape[t]=64+pending if pending>0 else 128-pending if pending<0 else 0
    return equity,n,tape


def fixed_signal(p):
    # Simulate the SPI emitter's own account, including next-tick fills.
    trader=Swing30Trader()
    out=np.empty(len(p),np.float32)
    for t,v in enumerate(p):
        command=trader.receive(int(v))
        target=trader.account.shares + ((command&63) if command>>6==1 else -(command&63) if command>>6==2 else 0)
        out[t] = np.clip((target*int(v))/max(1,trader.account.cash+trader.account.shares*int(v)),0,1)*2-1
    return out


def score_rule(p, models, rule, cache):
    if rule not in cache:
        family,*args=rule
        if family=='pivote':
            cache[rule]=pivots(p,*args)
        elif family=='arbol':
            if 'features' not in cache:
                cache['features']=features(p)
            cache[rule]=models[args[0]].predict(cache['features']).astype(np.float32)
        elif family=='swing':
            cache[rule]=fixed_signal(p)
        else:
            a=score_rule(p,models,('arbol',args[0]),cache)
            b=score_rule(p,models,('swing',),cache)
            cache[rule]=np.clip(a/max(.1,args[1]),-1,1)+b
    return cache[rule]


def configurations():
    for style,up,down in product(range(3),(1,2,4,8),(2,4,8,16)):
        for hard in (6,18,60):
            rule=('pivote',up,down,hard,style)
            for base,secure in product((0,25,60),(0,18400)):
                yield rule, .5,.5,base,0,secure
    for h,a,b,base,cool,secure in product((4,32,256),(.05,.25,.75,1.5),
                                            (.05,.25,.75),(0,35),(4,32),(0,18400)):
        yield ('arbol',h),a,b,base,cool,secure
    for h,scale,band,base,secure in product((4,32,256),(.25,1.),(.25,.75),(0,35),(0,18400)):
        yield ('mixta',h,scale),band,band,base,4,secure
    for base,secure in product((0,25),(0,18400)):
        yield ('swing',),.25,.25,base,0,secure


def held_out():
    result=[]
    for source, market in [('AAPL','AAPL'),('FB','META'),('NFLX','NFLX')]:
        days=read_days(DATA/f'ucsd_{source}.csv.gz')
        result.extend([(market,*b) for b in blocks(days, lambda d:d<'2016-11-15',1)])
    days=read_days(DATA/'feb_amd.csv.gz', DATA.parent/'ventanas_52/amd.csv.gz')
    result.extend([('AMD',*b) for b in blocks(days,lambda d:d>='2026-07-09',1)])
    return result


def main():
    OUT.mkdir(exist_ok=True)
    dev,known = windows()
    # Train the regressor only on five other symbols, then tune its trading thresholds.
    training=[quotes(raw,span) for m,_,_,raw in dev if m in ('AMZN','GOOGL','MSFT','NVDA','TSLA')
              for span in SPANS]
    models=train(training)
    public=[(m,'oficial','',np.array(p,dtype=np.int64)) for m,p in load_practices().items()]
    tune=[(m,a,b,quotes(raw,25)) for m,a,b,raw in known]+public
    caches=[{} for _ in tune]
    best, family_best, summary = None, {}, []
    for cfg in configurations():
        rule,*params=cfg
        vals=[execute(p,score_rule(p,models,rule,c),*params,False)[0] for (*_,p),c in zip(tune,caches)]
        key=(min(vals),sum(x>=GOAL for x in vals),median(vals))
        if best is None or key>best[0]:
            best=(key,cfg)
        if rule[0] not in family_best or key>family_best[rule[0]][0]:
            family_best[rule[0]]=(key,cfg)
        summary.append(dict(config=repr(cfg),minimo=key[0],cumplen=key[1],mediana=key[2]))
    save('busqueda.csv',summary)
    print('MEJOR', best,'FAMILIAS',family_best,flush=True)
    def evaluate(group,m,a,b,span,p):
        c={}
        values={}
        for name,(_,cfg) in family_best.items():
            rule,*params=cfg
            signal=score_rule(p,models,rule,c)
            val,num,tape=execute(p,signal,*params,True)
            acct=Account()
            for cmd,price in zip(tape[:-1],p[1:]):
                acct.execute(int(cmd),int(price))
            assert (val,num)==(acct.cash+acct.shares*p[-1],acct.orders)
            cut=len(p)//2
            score=score_rule(p[:cut],models,rule,{})
            assert np.array_equal(execute(p[:cut],score,*params,True)[2],tape[:cut])
            values[name]=val
            if cfg==best[1]:
                values.update(candidata=val,ordenes=num)
        plain=p.tolist()
        return dict(conjunto=group,mercado=m,inicio=a,fin=b,banda=span,ticks=len(p),
                    ancla=simulate_trader(plain,AnclaTrader())[0]['equity'],
                    swing30=simulate_trader(plain,Swing30Trader())[0]['equity'],
                    ruptura=opening(p,0,15,2,100,25,False)[0],**values)
    rows=[evaluate('ajuste',m,a,b,0 if a=='oficial' else 25,p) for m,a,b,p in tune]
    for m,a,b,raw in held_out():
        for span in SPANS:
            rows.append(evaluate('confirmacion',m,a,b,span,quotes(raw,span)))
    for label,p in [('constante',np.full(20000,128)),('creciente_50pct',np.linspace(100,150,20000).astype(np.int64))]:
        rows.append(evaluate('control_matematico',label,'','',0,p))
    save('rondas.csv',rows)
    for r in rows:
        if r['banda'] in (25,0):
            print(r['conjunto'],r['mercado'],r['inicio'],r['candidata'],r['ancla'],r['swing30'],flush=True)


if __name__=='__main__':
    with threadpool_limits(limits=1):
        main()
