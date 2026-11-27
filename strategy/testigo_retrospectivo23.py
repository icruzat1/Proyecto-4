"""Noncausal diagnostic only: construct a feasible witness, not an optimal policy.
Would a legal sequence of next-tick orders have been able to reach 23k in cash?
Never send this tape to firmware and never use it to select a trading signal.
"""
import csv
from pathlib import Path
import numpy as np
from numba import njit
from evaluar_feedback23 import OUT,quote,save,Account

@njit(cache=True)
def witness(p):
    n=len(p);future=np.zeros(n,np.int8)
    for k in range(n-2,-1,-1):
        future[k]=1 if p[k+1]>p[k] else -1 if p[k+1]<p[k] else future[k+1]
    tape=np.zeros(n,np.uint8);cash=10000;sh=trips=0;hit=-1
    for k in range(1,n): # cannot fill on the first incoming price
        x=p[k]
        if cash>=23000 and sh==0:break
        if sh and (cash+sh*x-5>=23000 or future[k]<0 or k==n-1):
            tape[k-1]=128+sh;cash+=x*sh-5;sh=0;trips+=1
            if cash>=23000:hit=k
        elif not sh and future[k]>0:
            q=min(63,max(0,cash-5)//x)
            if q:tape[k-1]=64+q;cash-=q*x+5;sh=q
    return cash+sh*p[-1],hit,trips,tape

def main():
    rows=[]
    with np.load(OUT/'insumos_nuevos.npz',allow_pickle=False) as f:
        for row in csv.DictReader((OUT/'bloques_nuevos.csv').open()):
            p=quote(f[row['clave']]);end,t,trips,tape=witness(p);a=Account();previous=0
            for price,order in zip(p,tape):
                a.execute(previous,int(price));previous=int(order)
                assert 0<=a.shares<=63 and a.cash>=0
            assert end==a.cash and a.shares==0 and a.orders==2*trips
            rows.append(dict(mercado=row['mercado'],inicio=row['inicio'],fin=row['fin'],caja_final=end,primer_tick_23k=t,ciclos=trips,comisiones=5*a.orders))
    save('testigo_no_causal.csv',rows)
    print('feasible',sum(r['primer_tick_23k']>=0 for r in rows),len(rows),'cycles median',np.median([r['ciclos'] for r in rows]))
if __name__=='__main__':main()
