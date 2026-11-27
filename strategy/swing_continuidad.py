"""Continuation entries and patient exits for Swing30, with paired 20,000-tick audits."""
import csv
import random
from itertools import product
from statistics import median
import numpy as np
from numba import njit

from sesgo_mediana import DATA,rounds
from diagnostico_20000 import measures,tape_for,load_practices,sample_windows
from ensayo_literatura import quotes,read_days,blocks
from swing30 import Swing30Trader

OUT=DATA.parent/'swing_continuidad'
BASE=(0,0,5,3,8,12,256,128,20,76,64)


@njit
def simulate(p,look,rise,discount,bounce,dear,profit,timeout,cool,stop,cheap,take,trace=False,quiet_threshold=0,block_entry=False,opening_mask=None,gate_scope=0,cheap_open=True,cheap_exit=True):
    cash,shares,pending=10000,0,0
    held=False
    selling=False
    opened=next_entry=pause=travel=total=0
    block_open=prev_open=pivot=entry=prev=p[0]
    active=False
    trough=-1
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    settings=(look,rise,discount,bounce,dear,profit,timeout,cool,stop,cheap,take)
    changes=0
    older=recent=p[0]
    for i,price in enumerate(p):
        if block_entry and i%(settings[0]//2)==0:
            older,recent=recent,price
        if quiet_threshold and i%512==0:
            if i==0 or changes>quiet_threshold:
                look,rise,discount,bounce,dear,profit,timeout,cool,stop,cheap,take=BASE
            else:
                look,rise,discount,bounce,dear,profit,timeout,cool,stop,cheap,take=settings
            changes=0
        changes+=int(price!=prev)
        before=shares
        if pending>0:
            q=min(pending,max(0,cash-5)//price)
            if q:
                shares+=q
                cash-=q*price+5
        elif pending<0:
            q=min(-pending,shares)
            if q and cash+price*q>=5:
                shares-=q
                cash+=price*q-5
        if bool(before)!=bool(shares):
            pivot=price
            trough=-1
            if shares:
                entry=price
        if i%256==0:
            prev_open,block_open=block_open,price
        travel+=abs(price-prev)
        if i%256==255:
            active=travel>=320
            travel=0
        pivot=max(pivot,price) if shares else min(pivot,price)
        pending=0
        if i>=64:
            deviation=price*64-total
            if held!=bool(shares):
                if shares:
                    opened=i
                else:
                    next_entry=i+cool
                    selling=False
            held=bool(shares)
            if abs(price-prev)>=32:
                pause=5
            can_buy=pause==0
            pause=max(0,pause-1)
            if not shares:
                signal=False
                if active:
                    signal=price<240 and (price<=16 or price>=pivot+24)
                elif deviation>=0:
                    trough=-1
                elif trough==-1:
                    if deviation<=-discount*64:
                        trough=price
                else:
                    trough=min(trough,price)
                    if price>prev and price>=trough+bounce:
                        trough=-1
                        signal=price>prev_open-16
                if look and not active and i>=look:
                    long_reference=older if block_entry else p[i-look]
                    short_reference=recent if block_entry else p[i-look//2]
                    if price>=long_reference+rise and price>=short_reference+rise//2:
                        signal=True
                if can_buy and ((cheap_open and price<=cheap) or ((active or i>=next_entry) and signal)):
                    pending=63
                    # Optional experiment: filter opening buys only. The original
                    # signal, all held-position orders and default run are unchanged.
                    if opening_mask is not None and not opening_mask[i]:
                        if gate_scope==2 or (gate_scope==1 and price<=cheap) or (gate_scope==3 and price<prev_open):
                            pending=0
            else:
                if cheap_exit and entry<=cheap:
                    exit_now=price>=entry+take
                elif price<=entry-stop:
                    exit_now=True
                elif active:
                    trough=-1
                    exit_now=price>=240 or (price>16 and price<=pivot-24)
                else:
                    exit_now=(deviation>=dear*64 and price>=entry+profit) or (i-opened>=timeout and price<entry)
                if exit_now or selling:
                    selling=True
                    pending=-min(63,shares)
                elif can_buy and shares in (63,126,189) and entry<=price<=entry+4 and cash>=16*price+5:
                    pending=63
            total-=p[i-64]
        total+=price
        prev=price
        if trace:
            tape[i]=64+pending if pending>0 else 128-pending if pending<0 else 0
    return cash+shares*p[-1],tape


def write(name,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def audits():
    rows=list(rounds())
    known=[(g,m,a,b,o,quotes(raw,25)) for g,m,a,b,o,raw in rows]
    official=[('oficial',m,'','',0,np.array(p)) for m,p in load_practices().items()]
    return known,official


def evaluate(cfg,p):
    val,tape=simulate(p,*cfg,True)
    assert np.array_equal(tape[:1000],simulate(p[:1000],*cfg,True)[1])
    metrics=measures(p,tape)
    assert val==metrics['final']
    return metrics


def main():
    known,official=audits()
    training=[r for r in known if r[0]=='ajuste']
    for _,m,a,b,o,p in known+official:
        assert np.array_equal(tape_for(p,Swing30Trader()),simulate(p,*BASE,True)[1]),(m,a)
    rng=random.Random(180411)
    grid={BASE}
    # Separate controlled changes followed by a reproducible broader search.
    for look,rise in product((64,256,1024,4096),(2,4,8,16,32)):
        grid.add((look,rise,*BASE[2:]))
    for idx,values in ((2,(2,3,7)),(3,(1,2,4)),(4,(3,5,12)),(5,(6,20,32)),(6,(64,512,2048)),(7,(0,32,256)),(8,(8,32,64)),(9,(32,96)),(10,(16,32,96))):
        for value in values:
            cfg=list(BASE);cfg[idx]=value;grid.add(tuple(cfg))
    choices=((0,64,256,1024,4096),(3,6,12,24),(2,3,5,8),(1,2,3,5),(3,5,8,12),(6,12,20,32),
             (64,256,1024,4096),(0,32,128,512),(10,20,32,64),(32,60,76,96),(16,32,64,96))
    for _ in range(4096):
        grid.add(tuple(rng.choice(opts) for opts in choices))
    best=None
    best_simple=None
    rows=[]
    for cfg in sorted(grid):
        practice=[simulate(r[-1],*cfg)[0] for r in official]
        if min(practice)<18000:
            continue
        grouped={}
        for _,m,a,b,o,p in training:
            grouped.setdefault(m,[]).append(simulate(p,*cfg)[0])
        meds=[median(x) for x in grouped.values()]
        key=sum(x>=18000 for x in meds),min(meds),median(meds),min(min(x) for x in grouped.values())
        row=dict(config=cfg,mercados=key[0],menor_mediana=key[1],mediana=key[2],peor=key[3],anterior=practice[0],meta=practice[1])
        rows.append(row)
        if best is None or key>best[0]:
            best=(key,cfg)
        if cfg[2:]==BASE[2:] and (best_simple is None or key>best_simple[0]):
            best_simple=(key,cfg)
    print(len(grid),len(rows),best,best_simple,flush=True)
    write('ajuste.csv',rows)
    configs={'Swing30':BASE,'Continuidad':best_simple[1],'Combinada':best[1]}
    write('configuraciones.csv',[dict(modelo=k,parametros=v) for k,v in configs.items()])
    results=[]
    def measure_group(g,m,a,b,o,p,band):
        assert len(p)==20000
        for name,cfg in configs.items():
            results.append(dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=band,modelo=name,**evaluate(cfg,p)))
    for g,m,a,b,o,raw in rounds():
        for band in ((15,25,50) if g=='reserva' else (25,)):
            measure_group(g,m,a,b,o,quotes(raw,band),band)
    for g,m,a,b,o,p in official:
        measure_group(g,m,a,b,o,p,0)
    for m,a,b,o,n,raw in sample_windows():
        measure_group('graficos',m,a,b,o,quotes(raw,25),25)
    for m in ('AMZN','GOOGL','MSFT','NVDA','TSLA'):
        d=read_days(DATA/f'ucsd_{m}.csv.gz')
        for a,b,raw in blocks(d,lambda x:True,min(3,len(d)//52)):
            if len(raw)<20000:
                continue
            offset=(len(raw)-20000)//2
            measure_group('otros',m,a,b,offset,quotes(raw[offset:offset+20000],25),25)
    write('rondas.csv',results)

if __name__=='__main__':
    main()
