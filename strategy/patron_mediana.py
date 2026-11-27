"""Online conditional-return table with rewards delayed until after the simulated fill."""
from itertools import product
from statistics import median

import numpy as np
from numba import njit

from sesgo_mediana import rounds, save, N, DATA
from diagnostico_20000 import hold_tape, measures, tape_for, AnclaTrader, load_practices, sample_windows
from ensayo_literatura import quotes


@njit
def forecast(p,horizon,mode):
    # Bucket time since price change, change direction, and a longer trend.
    count=np.zeros(192)
    total=np.zeros(192)
    states=np.zeros(len(p),np.int64)
    out=np.zeros(len(p))
    last=0
    direction=0
    for i,price in enumerate(p):
        delta=price-p[max(0,i-1)]
        if delta:
            last=i
            direction=1 if delta>0 else -1
        age=i-last
        age_bin=0 if age==0 else 1 if age==1 else 2 if age<5 else 3
        past=p[max(0,i-(8 if mode==0 else 64))]
        trend=0 if price<past else 1 if price==past else 2
        level=0 if mode!=2 else min(3,price//64)
        state=((level*3+trend)*3+direction+1)*4+age_bin
        states[i]=state
        j=i-horizon-1
        if j>=0:
            prev=states[j]
            # Moderate the effect of individual large overnight gaps on the table.
            reward=max(-8,min(8,price-p[j+1]))
            total[prev]+=reward
            count[prev]+=1
        out[i]=total[state]/(40+count[state])
    return out


@njit
def trade(p,score,up,down,core,cool,trace=False):
    cash,shares,order,state,last=10000,0,0,0,-100000
    target=(cash-5)*core//100//p[0]
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    for i,price in enumerate(p):
        if order>0:
            q=min(order,max(0,cash-5)//price)
            if q:
                shares+=q
                cash-=q*price+5
        elif order<0:
            q=min(-order,shares)
            if q and cash+q*price>=5:
                shares-=q
                cash+=q*price-5
        equity=cash+shares*price
        if i-last>=cool:
            new=1 if score[i]>=up else -1 if score[i]<=-down else state
            if new!=state:
                state,last=new,i
                target=max(0,equity-5)*(100 if new==1 else 0)//100//price
        gap=target-shares
        order=min(gap,63,max(0,cash-5)//price) if gap>0 else max(-63,gap)
        if trace:
            tape[i]=64+order if order>0 else 128-order if order<0 else 0
    return equity,tape


def main():
    periods=list(rounds())
    training=[(m,quotes(raw,25)) for g,m,a,b,o,raw in periods if g=='ajuste']
    training.extend([('oficial',np.array(p)) for p in load_practices().values()])
    best=None
    for h,mode in product((2,8,32,128,512),range(3)):
        signals=[forecast(p,h,mode) for m,p in training]
        for up,down,core,cool in product((.08,.25,.75),(.12,.4,1.),(50,100),(4,32,128)):
            scores={}
            for (m,p),sig in zip(training,signals):
                scores.setdefault(m,[]).append(trade(p,sig,up,down,core,cool)[0])
            med=[median(s) for s in scores.values()]
            key=(sum(v>=18000 for v in med),min(med),median(med))
            if best is None or key>best[0]:
                best=key,(h,mode,up,down,core,cool)
    key,cfg=best
    print('tabla',best,flush=True)
    def measure(g,m,a,b,o,p,span):
        sig=forecast(p,*cfg[:2])
        value,tape=trade(p,sig,*cfg[2:],True)
        assert np.array_equal(sig[:800],forecast(p[:800],*cfg[:2]))
        s=measures(p,tape)
        assert len(p)==N and value==s['final']
        return dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=span,**s)
    rows=[measure(g,m,a,b,o,quotes(raw,k),k) for g,m,a,b,o,raw in periods
          for k in ((15,25,50) if g=='reserva' else (25,))]
    rows.extend(measure('graficos',m,a,b,o,quotes(raw,25),25) for m,a,b,o,n,raw in sample_windows())
    rows.extend(measure('practica',m,'','',0,np.array(p),0) for m,p in load_practices().items())
    save('patron.csv',rows)
    save('parametros_patron.csv',[dict(config=cfg,criterio=key)])

if __name__=='__main__':
    main()
