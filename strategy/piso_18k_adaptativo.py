"""Causal online expert selection. Run after piso_18k.py for the paired comparison."""
import csv
from itertools import product
from statistics import median

import numpy as np
from numba import njit

from ensayo_literatura import quotes, windows
from mediana_multimercado import signals
from piso_18k import OUT, SPANS, execute, held_out, pivots, save
from reference import Account
from validate_swing import load_practices


@njit
def expert_accounts(p, positions):
    """Virtual experts with individual starting portfolios, execution latency and fees."""
    size = positions.shape[1]
    equity = np.empty((len(p),size),np.float64)
    for k in range(size):
        cash,held,order = 10000,0,0
        for t,price in enumerate(p):
            if order > 0:
                q=min(order,max(0,(cash-5)//price))
                if q:
                    cash-=q*price+5
                    held+=q
            elif order < 0:
                q=min(-order,held)
                if q and cash+q*price>=5:
                    cash+=q*price-5
                    held-=q
            equity[t,k] = np.log(max(1,cash+held*price))
            order=min(63,max(0,(cash-5)//price)) if positions[t,k] else -min(63,held)
    return equity


def panel(p):
    columns=[signals(p)]
    for style,enter,leave in product(range(3),(2,6),(4,12)):
        columns.append((pivots(p,enter,leave,24,style)>0)[:,None])
    pos=np.ascontiguousarray(np.column_stack(columns),dtype=np.int8)
    return pos,expert_accounts(p,pos)


@njit
def vote(pos,equity,step,history,number):
    n,k = pos.shape
    best = np.arange(number)
    out = np.zeros(n,np.float32)
    for i in range(n):
        if i and i%step==0:
            # Recent realized returns plus a slower window. Ranking uses data through i.
            start=max(0,i-history)
            long_start=max(0,i-4*history)
            score=equity[i]-.75*equity[start]-.25*equity[long_start]
            best=np.argsort(score)[-number:]
        if i>=step:
            votes = 0
            for j in best:
                votes += pos[i,j]
            out[i] = votes/number*2-1
    return out


def check(p,s,cfg):
    balance,n,tape=execute(p,s,*cfg,True)
    account=Account()
    for cmd,price in zip(tape[:-1],p[1:]):
        account.execute(int(cmd),int(price))
    assert (balance,n)==(account.cash+account.shares*p[-1],account.orders)
    return balance


def main():
    _,known=windows()
    official=load_practices()
    tune=[(m,a,b,25,quotes(raw,25)) for m,a,b,raw in known]
    tune.extend([(m,'oficial','',0,np.array(p,dtype=np.int64)) for m,p in official.items()])
    panels=[panel(p) for *_,p in tune]
    grid=[]
    best=None
    for experts in product((32,128,512),(128,512,2048,8192),(1,3,9)):
        sig=[vote(pos,eq,*experts) for pos,eq in panels]
        for band,base,secure in product((.2,.65),(0,40,75),(0,18500)):
            cfg=(band,band,base,4,secure)
            vals=[execute(p,s,*cfg,False)[0] for (*_,p),s in zip(tune,sig)]
            key=(min(vals),sum(v>=18000 for v in vals),median(vals))
            if best is None or key>best[0]:
                best=(key,experts,cfg)
            grid.append(dict(expertos=repr(experts),ejecucion=repr(cfg),minimo=key[0],
                             cumplen=key[1],mediana=key[2]))
    save('busqueda_adaptativa.csv',grid)
    key,experts,cfg=best
    print('MEJOR',best,flush=True)
    checks=[('ajuste',*r) for r in tune]
    checks+= [('confirmacion',m,a,b,span,quotes(raw,span)) for m,a,b,raw in held_out() for span in SPANS]
    rows=[]
    for group,m,a,b,span,p in checks:
        s=vote(*panel(p),*experts)
        cut=len(p)//2
        assert np.array_equal(vote(*panel(p[:cut]),*experts),s[:cut])
        rows.append(dict(conjunto=group,mercado=m,inicio=a,fin=b,banda=span,
                         patrimonio=check(p,s,cfg)))
    save('adaptativa.csv',rows)
    for r in rows:
        if r['banda'] in (25,0):
            print(r['conjunto'],r['mercado'],r['patrimonio'])
    with (OUT/'rondas.csv').open() as f:
        prior=list(csv.DictReader(f))
    comparable=[r for r in prior if r['conjunto']!='control_matematico']
    assert len(comparable)==len(rows)
    for a,b in zip(comparable,rows):
        assert all(a[k]==str(b[k]) for k in ('mercado','inicio','fin','banda','conjunto'))


if __name__=='__main__':
    main()
