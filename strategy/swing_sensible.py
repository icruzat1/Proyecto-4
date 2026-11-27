"""Run an activity-normalized Swing30 signal, with fills at the original price."""
from itertools import product
from statistics import median
import numpy as np
from numba import njit
from sesgo_mediana import rounds, save
from diagnostico_20000 import measures, tape_for, load_practices, sample_windows
from ensayo_literatura import quotes
from swing30 import Swing30Trader


@njit
def signal_prices(p,period,gain):
    ref=float(p[0])
    result=np.empty(len(p),np.int64)
    for i,price in enumerate(p):
        result[i]=max(1,min(255,round(128+gain*(price-ref))))
        if period:
            ref+=(price-ref)/period
    return result


@njit
def account(p,commands,base):
    tape=np.zeros(len(p),np.uint8)
    cash,shares,order=10000,0,0
    long=False
    target=(cash-5)*base//100//p[0]
    for i,price in enumerate(p):
        if order>0:
            size=min(order,max(0,cash-5)//price)
            if size:
                cash-=size*price+5
                shares+=size
        elif order<0:
            size=min(shares,-order)
            if size and cash+size*price>=5:
                cash+=size*price-5
                shares-=size
        equity=cash+shares*price
        cmd=commands[i]>>6
        if cmd==1 and not long:
            target=max(0,equity-5)//price
            long=True
        elif cmd==2 and long:
            target=max(0,equity-5)*base//100//price
            long=False
        gap=target-shares
        order=min(gap,63,max(0,cash-5)//price) if gap>0 else max(-63,gap)
        tape[i]=64+order if order>0 else 128-order if order<0 else 0
    return equity,tape


def commands(p,period,gain):
    return np.array(tape_for(signal_prices(p,period,gain),Swing30Trader()),dtype=np.uint8)


def main():
    periods=list(rounds())
    train=[(m,quotes(raw,25)) for g,m,a,b,o,raw in periods if g=='ajuste']
    train.extend([('oficial',np.array(p)) for p in load_practices().values()])
    best=None
    for period,gain in product((0,256,1024,4096),(1,2,4,8)):
        signals=[commands(p,period,gain) for m,p in train]
        for base in (0,25,50,75):
            values={}
            for (m,p),cmd in zip(train,signals):
                values.setdefault(m,[]).append(account(p,cmd,base)[0])
            med=[median(v) for v in values.values()]
            key=sum(v>=18000 for v in med),min(med),median(med)
            if best is None or key>best[0]:
                best=key,(period,gain,base)
    key,(period,gain,base)=best
    def evaluate(g,m,a,b,p,k):
        cmd=commands(p,period,gain)
        value,tape=account(p,cmd,base)
        assert np.array_equal(tape[:800],account(p[:800],commands(p[:800],period,gain),base)[1])
        s=measures(p,tape)
        assert s['final']==value
        return dict(grupo=g,mercado=m,inicio=a,fin=b,banda=k,**s)
    out=[evaluate(g,m,a,b,quotes(raw,k),k) for g,m,a,b,o,raw in periods
         for k in ((15,25,50) if g=='reserva' else (25,))]
    out.extend(evaluate('graficos',m,a,b,quotes(raw,25),25) for m,a,b,o,n,raw in sample_windows())
    out.extend(evaluate('practica',m,'','',np.array(p),0) for m,p in load_practices().items())
    save('swing_sensible.csv',out)
    save('parametros_sensible.csv',[dict(periodo=period,ganancia=gain,base=base,criterio=key)])

if __name__=='__main__':
    main()
