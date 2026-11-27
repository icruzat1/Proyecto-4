"""Buy confirmed rebounds and re-enter if a rally continues after an exit."""
from itertools import product
from statistics import median
import numpy as np
from numba import njit
from sesgo_mediana import rounds,save
from diagnostico_20000 import measures,load_practices,sample_windows
from ensayo_literatura import quotes


@njit
def simulate(p,first,dip,rebound,take,trail,breakout,trace=False):
    cash,shares,order=10000,0,0
    high=low=entry=exit_price=p[0]
    state=0
    target=(cash-5)*first//100//p[0]
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    for i,price in enumerate(p):
        if order>0:
            size=min(order,max(0,cash-5)//price)
            if size:
                shares+=size
                cash-=size*price+5
        elif order<0:
            size=min(shares,-order)
            if size and cash+size*price>=5:
                shares-=size
                cash+=size*price-5
        equity=cash+shares*price
        if state==0:
            low=min(low,price)
            discount=exit_price-low>=dip
            if (discount and price-low>=rebound) or price-exit_price>=breakout:
                state=1
                high=entry=price
                target=max(0,equity-5)//price
        else:
            high=max(high,price)
            if (high-entry>=take and high-price>=trail) or entry-price>=2*dip+trail:
                state=0
                low=exit_price=price
                target=0
        gap=target-shares
        order=min(63,gap,max(0,cash-5)//price) if gap>0 else max(-63,gap)
        if trace:
            tape[i]=64+order if order>0 else 128-order if order<0 else 0
    return equity,tape


def main():
    periods=list(rounds())
    train=[(m,quotes(raw,25)) for g,m,a,b,o,raw in periods if g=='ajuste']
    train.extend([('oficial',np.array(p)) for p in load_practices().values()])
    best=None
    for cfg in product((25,75),(2,6,12,24),(1,3,6),(2,8,20,40),(1,4,12),(4,12,32,256)):
        grouped={}
        for m,p in train:
            grouped.setdefault(m,[]).append(simulate(p,*cfg)[0])
        med=[median(v) for v in grouped.values()]
        key=sum(v>=18000 for v in med),min(med),median(med)
        if best is None or key>best[0]:
            best=key,cfg
    key,cfg=best
    print('reentrada',best,flush=True)
    def evaluate(g,m,a,b,p,k):
        equity,tape=simulate(p,*cfg,True)
        assert np.array_equal(tape[:800],simulate(p[:800],*cfg,True)[1])
        s=measures(p,tape)
        assert equity==s['final']
        return dict(grupo=g,mercado=m,inicio=a,fin=b,banda=k,**s)
    out=[evaluate(g,m,a,b,quotes(raw,k),k) for g,m,a,b,o,raw in periods
         for k in ((15,25,50) if g=='reserva' else (25,))]
    out.extend(evaluate('graficos',m,a,b,quotes(raw,25),25) for m,a,b,o,n,raw in sample_windows())
    out.extend(evaluate('practica',m,'','',np.array(p),0) for m,p in load_practices().items())
    save('reentrada.csv',out)
    save('parametros_reentrada.csv',[dict(config=cfg,criterio=key)])

if __name__=='__main__':
    main()
