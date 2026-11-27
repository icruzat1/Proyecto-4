"""Reproduce the 23 November study from the project root:

    python strategy/resumen_revision23.py --todo

With no arguments, only aggregate the frozen evaluations already on disk.
Outputs: evidence/competition/revision_23k/. Overlapping windows are descriptive.
The 2016–17 and 2026 archived minutes use the project's pre-existing 25% scale.
Official practices are development controls. No board or network is needed.
"""
import argparse
import csv
from statistics import median
import numpy as np
from numba import njit
from meta23_revision import OUT,dump
from medir_meta23 import rolling

@njit(cache=True)
def ceilings(p):
    cash=np.full(4,10000.);shares=np.zeros(4)
    for x in p:
        for i in range(1,4):
            shares[i]=max(shares[i],cash[i-1]/x)
            cash[i]=max(cash[i],shares[i]*x)
    return cash[1:]


def main():
    rows=list(csv.DictReader((OUT/'moviles.csv').open()))
    policy=list(csv.DictReader((OUT/'politica_moviles.csv').open()))
    des=[]
    for a,b in zip(rows,policy,strict=True):
        assert (a['mercado'],a['inicio'],a['offset'])==(b['mercado'],b['inicio'],b['offset'])
        a['Politica']=b['final']
    for name in ('Swing30','Continuidad','Umbral','Micro','Politica','Mantener'):
        for m in ('AAPL','AMD','META','NFLX','TOTAL'):
            z=[int(r[name]) for r in rows if m=='TOTAL' or r['mercado']==m]
            des.append(dict(modelo=name,mercado=m,n=len(z),mediana=median(z),desde18000=sum(v>=18000 for v in z),
                desde23000=sum(v>=23000 for v in z),desde26000=sum(v>=26000 for v in z),bajo10000=sum(v<10000 for v in z),peor=min(z)))
    dump('resumen.csv',des)
    cols=[]
    for (m,a,b,o,p),r in zip(rolling(),rows,strict=True):
        u=ceilings(p)
        assert abs(u[0]-float(r['techo_1']))<.006
        cols.append(dict(mercado=m,inicio=a,fin=b,offset=o,**{f'cota_{k}':round(x,4) for k,x in enumerate(u,1)}))
    dump('cotas.csv',cols)
    print('ideal >=23K in 1,2,3 round trips:',[sum(r[f'cota_{k}']>=23000 for r in cols) for k in (1,2,3)])
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--todo',action='store_true',help='ajustar, congelar y evaluar, antes de resumir')
    if parser.parse_args().todo:
        from meta23_revision import train
        from medir_meta23 import run
        from politica23 import main as run_policy
        train()
        run()
        run_policy()
    main()
