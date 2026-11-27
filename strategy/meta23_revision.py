"""Causal, paired 20k tournament: confirmed dip gates and a short-range alternative."""
import csv
import json
from pathlib import Path
from itertools import product
from statistics import median
import numpy as np
from numba import njit
from swing_continuidad import BASE, simulate as swing, audits, read_days, DATA, quotes
from reference import Account
from diagnostico_20000 import measures, tape_for
from swing30 import Swing30Trader

OUT=DATA.parent/'revision_23k'
CONT=(4096,2,*BASE[2:])
N=20000


@njit(cache=True)
def dip(p, lifetime, depth, bounce, confirm):
    """The peak precedes the low; no state survives more than lifetime ticks."""
    out=np.zeros(len(p),np.bool_)
    peak=low=p[0]
    t_high=0
    armed=False
    valid=0
    for i,x in enumerate(p):
        if i-t_high>=lifetime or x>=peak:
            peak=low=x
            t_high=i
            armed=False
            valid=0
        elif x<=low:
            low=x
            armed=peak-low>=depth
            valid=0
        elif armed:
            valid=valid+1 if x>=low+bounce else 0
            out[i]=valid>=confirm
    return out


@njit(cache=True)
def micro(p, mode, scale, margin, delay, core, lock, trace=False):
    # Absolute trade clock uses only the latest received byte. Never use day/asset IDs.
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    cash=10000; shares=order=side=age=0; want=core; locked=False
    ema=float(p[0]); fast=ema; prev=p[0]; low=high=prev
    for i,x in enumerate(p):
        if order>0:
            q=min(order,max(0,cash-5)//x)
            if q: shares+=q;cash-=q*x+5
        elif order<0:
            q=min(-order,shares)
            if q and cash+q*x>=5: shares-=q;cash+=q*x-5
        eq=cash+shares*x
        if x!=prev:
            side=1 if x>prev else -1;age=0
        else: age+=1
        if lock and eq>=lock: locked=True
        if i>=scale and not locked:
            if mode==0:     # last move, trigger after delay unchanged ticks
                if age==delay and side: want=100 if side<0 else core
            elif mode==1:   # absolute spacing around local reference
                if age>=delay:
                    if x<=ema-margin: want=100
                    elif x>=ema+margin: want=core
            elif mode==2:   # price has moved away from and then returned toward its reference
                if age>=delay:
                    if x<=ema-margin and side>0: want=100
                    elif x>=ema+margin and side<0: want=core
            elif mode==3:   # first trade after a confirmed change in a flat section
                if age==delay and abs(x-ema)<=margin and side:
                    want=100 if side<0 else core
            elif mode==4:   # chase the local trend instead of fading it
                if age>=delay:
                    if fast>=ema+margin: want=100
                    elif fast<=ema-margin: want=core
        if locked: want=0
        # Saturate a lot at 63; avoid spending five on a one-share rebalance.
        target=max(0,(eq-5)*want//100//x)
        gap=target-shares
        if gap>0 and (shares==0 or gap>=8): order=min(63,gap,max(0,cash-5)//x)
        elif gap<0 and (want==0 or gap<=-8): order=max(-63,gap)
        else: order=0
        ema+=(x-ema)/scale
        fast+=(x-fast)/max(1,scale//8)
        prev=x
        if trace: tape[i]=64+order if order>0 else 128-order if order<0 else 0
    return cash+shares*p[-1],tape


def external():
    result=[]
    for m in ('AMZN','GOOGL','MSFT','NVDA','TSLA'):
        d=read_days(DATA/f'ucsd_{m}.csv.gz'); ds=sorted(d); raw=np.array([v for k in ds for v in d[k]])
        if len(raw)<=N: continue  # no padding or length relaxations (GOOGL: 19,680)
        start=(len(raw)-N)//2
        assert 0<start<len(d[ds[0]]) and start+N>len(raw)-len(d[ds[-1]])
        result.append(('otros',m,ds[0],ds[-1],start,quotes(raw[start:start+N],25)))
    return result


def stats(z):
    x=np.array(z);return [int(sum(x>=23000)),float(np.median(x)),int(sum(x<10000)),int(np.min(x))]


def dump(name, rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def evaluate(p, name, cfg, trace=False):
    if name in ('Swing30','Continuidad'):return swing(p,*(BASE if name=='Swing30' else CONT),trace)
    if name=='Umbral':
        scope,period,d,b,n=cfg
        return swing(p,*BASE,trace,0,False,dip(p,period,d,b,n),scope)
    if name=='Micro':return micro(p,*cfg,trace)
    raise ValueError(name)


def train():
    known,official=audits(); ext=external()
    # Same-symbol calibration dates always precede their reserves. The 4 eligible other
    # symbols help avoid picking a single favorable first graph for each asset.
    dev=[r for r in known if r[0]=='ajuste']+ext+official
    hist=dev[:-2]
    choices={'Umbral':product((1,2,3),(64,256,1024),(4,8,16),(2,4,8),(1,3)),
             'Micro':[(m,s,z,k,b,0) for m in range(5)
                 for s in ((16,) if m==0 else (4,16,64,256))
                 for z in ((0.5,) if m==0 else (0.25,0.5,1,2,4))
                 for k in (0,1,2,4) for b in (0,35)]}
    champ={}
    for name,grid in choices.items():
        rows=[];best=None
        for c in grid:
            z=[int(evaluate(r[-1],name,c)[0]) for r in dev]
            h=z[:len(hist)]
            # Priority: hits on ten historic calibration charts, then their
            # median and downside. Public charts are an explicitly known tiebreak.
            hits,med,loss,worst=stats(h)
            key=(hits,med,-loss,min(z[-2:]),worst)
            rows.append(dict(cfg=repr(c),hits=hits,mediana=med,bajo10=loss,minimo=worst,anterior=z[-2],meta=z[-1]))
            if best is None or key>best[0]:best=key,c,z
        champ[name]=best[1];dump('ajuste_'+name+'.csv',rows)
        print('DEV',name,best,flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT/'parametros.json').write_text(json.dumps(champ,indent=2)+'\n')
    for name in ('Swing30','Continuidad'):
        print(name,'DEV',stats([evaluate(r[-1],name,())[0] for r in hist]),flush=True)


if __name__=='__main__':train()
