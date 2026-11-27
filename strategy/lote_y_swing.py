"""Execute one opening allocation, then run Swing30 with the remaining cash."""
import numpy as np
from reference import Account
from swing30 import Swing30Trader
from sesgo_mediana import rounds, save
from diagnostico_20000 import measures, sample_windows, load_practices
from ensayo_literatura import quotes


def generate(p, allocation):
    swing, actual = Swing30Trader(), Account()
    tape = []
    core = previous = changes = pending = 0
    for i,raw in enumerate(p):
        price = int(raw)
        actual.execute(pending,price)
        if i<513:
            changes += int(i>0 and previous!=price)
        if i==0 or (allocation=='actividad' and i==512):
            fraction = (25 if i==0 else 0 if changes>=160 else 75) if allocation=='actividad' else allocation
            core = (actual.cash+actual.shares*price-5)*fraction//100//price
        # Swing warms up on all observations. At the handover the core is now immutable.
        handover = 520 if allocation=='actividad' else 8
        if i<=handover:
            swing.receive(price)
            swing.pending=0
            gap = core-actual.shares
            size = min(abs(gap),63)
            pending = (64+size if gap>0 else 128+size) if size else 0
            if i==handover:
                core=actual.shares
                pending=0
                swing.account.cash=actual.cash
        else:
            pending=swing.receive(price)
            assert actual.shares==core+swing.account.shares and actual.cash==swing.account.cash
        previous=price
        tape.append(pending)
    return tape


def main():
    rows=[]
    def evaluate(g,m,a,b,p,k):
        for allocation in (0,25,50,75,'actividad'):
            tape=generate(p,allocation)
            assert tape[:900]==generate(p[:900],allocation)
            rows.append(dict(grupo=g,mercado=m,inicio=a,fin=b,banda=k,lote=allocation,**measures(p,tape)))
    for g,m,a,b,o,raw in rounds():
        for k in ((15,25,50) if g=='reserva' else (25,)):
            evaluate(g,m,a,b,quotes(raw,k),k)
    for m,a,b,o,n,raw in sample_windows():
        evaluate('graficos',m,a,b,quotes(raw,25),25)
    for m,p in load_practices().items():
        evaluate('practica',m,'','',np.array(p),0)
    save('lote_swing.csv',rows)

if __name__=='__main__':
    main()
