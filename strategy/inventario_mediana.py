"""Adjust holdings progressively as price moves around the observed trading range."""
from itertools import product
from statistics import median
import numpy as np
from numba import njit
from sesgo_mediana import rounds,save
from diagnostico_20000 import measures,load_practices,sample_windows
from ensayo_literatura import quotes


@njit
def inventory(p,period,opening,step,width,follow,trace=False):
    high=low=avg=float(p[0])
    cash,shares,order=10000,0,0
    level=opening
    target=(cash-5)*level//100//p[0]
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    for i,price in enumerate(p):
        if order>0:
            size=min(order,max(0,cash-5)//price)
            if size:
                cash-=size*price+5
                shares+=size
        elif order<0:
            size=min(shares,-order)
            if size and cash+size*price>=5:
                shares-=size
                cash+=size*price-5
        equity=cash+shares*price
        # Track fading extremes. Wider observed ranges attenuate position changes.
        midpoint=(high+low)/2
        amplitude=max(width,(high-low)/2)
        trend=min(1.,max(-1.,(midpoint-avg)/amplitude))
        desired=min(100.,max(0.,opening+60*(midpoint-price)/amplitude+follow*trend))
        if abs(desired-level)>=step or (desired==0 and level>=10) or (desired==100 and level<=90):
            level=int(desired)
            target=max(0,equity-5)*level//100//price
        gap=target-shares
        order=min(63,gap,max(0,cash-5)//price) if gap>0 else max(-63,gap)
        if trace:
            tape[i]=64+order if order>0 else 128-order if order<0 else 0
        high=max(price,high+(price-high)/period)
        low=min(price,low+(price-low)/period)
        avg+=(price-avg)/(8*period)
    return equity,tape


def main():
    periods=list(rounds())
    train=[(m,quotes(raw,25)) for g,m,a,b,o,raw in periods if g=='ajuste']
    train.extend([('oficial',np.array(p)) for p in load_practices().values()])
    best=None
    for cfg in product((8,32,128,512,2048),(50,75,90),(15,30,50),(2,4,8,16,32),(0,40,100)):
        grouped={}
        for m,p in train:
            grouped.setdefault(m,[]).append(inventory(p,*cfg)[0])
        med=[median(v) for v in grouped.values()]
        key=sum(v>=18000 for v in med),min(med),median(med)
        if best is None or key>best[0]:
            best=key,cfg
    key,cfg=best
    print('inventario',best,flush=True)
    def evaluate(g,m,a,b,p,k):
        equity,tape=inventory(p,*cfg,True)
        assert np.array_equal(tape[:800],inventory(p[:800],*cfg,True)[1])
        s=measures(p,tape)
        assert equity==s['final']
        return dict(grupo=g,mercado=m,inicio=a,fin=b,banda=k,**s)
    out=[evaluate(g,m,a,b,quotes(raw,k),k) for g,m,a,b,o,raw in periods
         for k in ((15,25,50) if g=='reserva' else (25,))]
    out.extend(evaluate('graficos',m,a,b,quotes(raw,25),25) for m,a,b,o,n,raw in sample_windows())
    out.extend(evaluate('practica',m,'','',np.array(p),0) for m,p in load_practices().items())
    save('inventario.csv',out)
    save('parametros_inventario.csv',[dict(config=cfg,criterio=key)])

if __name__=='__main__':
    main()
