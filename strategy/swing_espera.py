"""Temporary position while the original Swing30 account is idle."""
from itertools import product
from statistics import median
import numpy as np
from numba import njit
from reference import Account
from swing_continuidad import BASE,simulate,rounds,audits,write,quotes,DATA,read_days,blocks
from diagnostico_20000 import measures,sample_windows


@njit
def shadow(p,tape):
    cash,shares,cmd=10000,0,0
    target=np.zeros(len(p),np.int64)
    active=np.zeros(len(p),np.bool_)
    for i,price in enumerate(p):
        if cmd>>6==1:
            size=min(cmd&63,max(0,cash-5)//price)
            if size:
                cash-=size*price+5
                shares+=size
        elif cmd>>6==2:
            size=min(cmd&63,shares)
            if size and cash+size*price>=5:
                cash+=size*price-5
                shares-=size
        cmd=tape[i]
        target[i]=shares
        if cmd>>6==1:
            target[i]+=cmd&63
        elif cmd>>6==2:
            target[i]-=min(shares,cmd&63)
        active[i]=bool(shares) or cmd>>6==1
    return target,active


@njit
def run(p,targets,active,delay,look,entry,trail,allocation,style,trace=False):
    cash,shares,pending=10000,0,0
    idle=0
    sleeve=0
    peak=low=last_exit=p[0]
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    for i,price in enumerate(p):
        if pending>0:
            q=min(pending,max(0,cash-5)//price)
            if q:
                cash-=q*price+5
                shares+=q
        elif pending<0:
            q=min(-pending,shares)
            if q and cash+q*price>=5:
                cash+=q*price-5
                shares-=q
        equity=cash+shares*price
        if active[i]:
            idle=sleeve=0
            peak=low=last_exit=price
        else:
            idle+=1
            peak=max(peak,price)
            low=min(low,price)
            if sleeve and peak-price>=trail:
                sleeve=0
                idle=0
                peak=low=last_exit=price
            elif not sleeve and idle>=delay:
                trend=price-p[max(0,i-look)]
                go=(style==0 and trend>=entry) or (style==1 and last_exit-low>=entry and price-low>=max(1,entry//2)) or style==2
                if go:
                    sleeve=max(0,equity-5)*allocation//100//price
                    peak=price
        gap=targets[i]+sleeve-shares
        pending=min(63,gap) if gap>0 else max(-63,gap)
        if trace:
            tape[i]=64+pending if pending>0 else 128-pending if pending<0 else 0
    return equity,tape


def prep(p):
    val,tape=simulate(p,*BASE,True)
    target,active=shadow(p,tape)
    assert val==run(p,target,active,1,1,1,1,0,0)[0]
    return p,target,active,val


def pick():
    known,public=audits()
    train=[(m,prep(p)) for g,m,a,b,o,p in known if g=='ajuste']
    aux=[]
    for m in ('AMZN','MSFT','TSLA','NVDA'):
        d=read_days(DATA/f'ucsd_{m}.csv.gz')
        for a,b,raw in blocks(d,lambda x:True,1):
            start=(len(raw)-20000)//2
            aux.append((m,prep(quotes(raw[start:start+20000],25))))
    official=[prep(r[-1]) for r in public]
    best=None
    count=0
    for style in range(3):
        for delay,look,entry,trail,allocation in product((1,128,512,2048),(64,512,2048) if style==0 else (64,),
                (2,6,16) if style!=2 else (2,), (6,16,40,255),(25,50,75,100)):
            cfg=delay,look,entry,trail,allocation,style
            if any(run(p,t,a,*cfg)[0]<max(18000,.9*baseline) for p,t,a,baseline in official):
                continue
            count+=1
            changes={}
            values={}
            for m,(p,t,a,v) in train:
                result=run(p,t,a,*cfg)[0]
                changes.setdefault(m,[]).append(result-v)
                values.setdefault(m,[]).append(result)
            med=[median(x) for x in changes.values()]
            extra=[run(p,t,a,*cfg)[0]-v for m,(p,t,a,v) in aux]
            key=(sum(median(x)>=18000 for x in values.values()),sum(x>0 for x in med),median(med+extra),min(med))
            if best is None or key>best[0]:
                best=key,cfg
    return best,count


def main():
    (key,cfg),count=pick()
    print(count,key,cfg,flush=True)
    write('config_espera.csv',[dict(criterio=key,config=cfg,admisibles=count)])
    out=[]
    def evaluate(g,m,a,b,o,p,band):
        p,t,active,baseline=prep(p)
        val,tape=run(p,t,active,*cfg,True)
        _,t1,a1,_=prep(p[:2500])
        assert np.array_equal(tape[:2500],run(p[:2500],t1,a1,*cfg,True)[1])
        s=measures(p,tape)
        assert val==s['final'] and len(p)==20000
        out.append(dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=band,swing30=baseline,**s))
    for g,m,a,b,o,raw in rounds():
        for k in ((15,25,50) if g=='reserva' else (25,)):
            evaluate(g,m,a,b,o,quotes(raw,k),k)
    for g,m,a,b,o,p in audits()[1]:
        evaluate(g,m,a,b,o,p,0)
    for m,a,b,o,n,raw in sample_windows():
        evaluate('graficos',m,a,b,o,quotes(raw,25),25)
    write('espera.csv',out)

if __name__=='__main__':
    main()
