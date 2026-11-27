"""Apply frozen candidates: no parameter choice uses any of the rows scored here."""
import csv
import json
from pathlib import Path
import numpy as np
from numba import njit
from meta23_revision import OUT, DATA, BASE, N, stats, evaluate, audits, dump, read_days, quotes, measures, tape_for, Swing30Trader
from sesgo_mediana import rounds
from diagnostico_20000 import hold_tape
from oportunidades_mediana import hindsight
from reference import Account


def rolling():
    for m,old in [('AAPL','AAPL'),('AMD',None),('META','FB'),('NFLX','NFLX')]:
        sources=[[DATA/f'ucsd_{old}.csv.gz']] if old else []
        if m!='NFLX':sources.append([DATA/f'feb_{m.lower()}.csv.gz',DATA.parent/f'ventanas_52/{m.lower()}.csv.gz'])
        for src in sources:
            d=read_days(*src); ds=sorted(d)
            ix=np.cumsum([0]+[len(d[day]) for day in ds]);raw=np.array([v for day in ds for v in d[day]])
            for i in range(len(ds)-51):
                offset=(ix[i+52]-ix[i]-N)//2; s=ix[i]+offset
                assert 0<offset<len(d[ds[i]]) and ix[i+51]<s+N<=ix[i+52]
                yield (m,ds[i],ds[i+51],offset,quotes(raw[s:s+N],25))


def falling(p,tape):
    # Diagnostic only; never passed to the decision. Complete 128-tick horizons.
    acct=Account(); prev=0; eligible=down=up=0
    for i,(x,o) in enumerate(zip(p,tape)):
        old=acct.shares;acct.execute(prev,int(x));prev=int(o)
        if not old and acct.shares and i+128<len(p):
            eligible+=1
            for y in p[i+1:i+129]:
                if y<=x-4: down+=1; break
                if y>=x+4: up+=1; break
    return dict(entradas_evaluables=eligible,primero_menos4=down,primero_mas4=up)


@njit(cache=True)
def single_ceiling(p):
    lo=p[0];out=10000.
    for x in p:
        lo=min(lo,x);out=max(out,10000.*x/lo)
    return out


@njit(cache=True)
def buy_hold(p):
    cash=10000;shares=pending=0
    target=(10000-5)//p[0]
    for x in p:
        q=min(pending,max(0,cash-5)//x)
        if q: cash-=q*x+5;shares+=q
        pending=min(63,target-shares,max(0,cash-5)//x)
    return cash+shares*p[-1]


def run():
    cfg=json.loads((OUT/'parametros.json').read_text())
    algos={'Swing30':(), 'Continuidad':(), **cfg}
    kn,pub=audits()
    waves=[(g,m,a,b,o,band,quotes(raw,band)) for g,m,a,b,o,raw in rounds() if g=='reserva' for band in (15,25,50)]
    waves.extend((g,m,a,b,o,0,p) for g,m,a,b,o,p in pub)
    summary=[]
    for g,m,a,b,o,band,p in waves:
        results={}
        assert len(p)==N and (p>=1).all() and (p<=255).all()
        hold=hold_tape(p,100)
        h0=measures(p,hold)
        assert h0['final']==buy_hold(p)
        bound=hindsight(p)
        k=next((i for i in range(1,len(bound)) if bound[i]>=23000),-1)
        common=dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=band,minimo_scoring_ideal=k,
                    techo_1=round(single_ceiling(p),2))
        summary.append(dict(**common,modelo='Mantener',**h0,**falling(p,hold)))
        for name,c in algos.items():
            value,tape=evaluate(p,name,c,True)
            h=measures(p,tape);assert h['final']==value,(g,m,name)
            for t in (259,1917,10873):
                assert np.array_equal(evaluate(p[:t],name,c,True)[1],tape[:t]),(name,t)
            if band in (0,25) and name=='Swing30':
                assert np.array_equal(tape,tape_for(p,Swing30Trader())),(m,a)
            results[name]=value
            summary.append(dict(**common,modelo=name,**h,**falling(p,tape)))
        if band in (0,25):print('HOLDOUT',g,m,a,results,flush=True)
    dump('rondas.csv',summary)
    previous=DATA.parent/'swing_continuidad'/'moviles.csv'
    old={(r['mercado'],r['inicio']):r for r in csv.DictReader(previous.open())}
    rows=[]
    for m,a,b,o,p in rolling():
        base=dict(mercado=m,inicio=a,fin=b,offset=o,techo_1=round(single_ceiling(p),2),Mantener=int(buy_hold(p)))
        for name,c in algos.items():base[name]=int(evaluate(p,name,c)[0])
        for name in ('Swing30','Continuidad'):assert base[name]==int(old[m,a][name]),(m,a,name)
        rows.append(base)
    dump('moviles.csv',rows)
    for name in [*algos,'Mantener']:
        for m in ('AAPL','AMD','META','NFLX','TOTAL'):
            z=[r[name] for r in rows if m=='TOTAL' or r['mercado']==m]
            print('MOBILE',name,m,len(z),stats(z),'26K',sum(x>=26000 for x in z))
    print('IDEAL una operación',sum(r['techo_1']>=23000 for r in rows),len(rows))
if __name__=='__main__':run()
