"""Reproduce review experiments with Python/Numpy/Numba from the project root."""
import csv, hashlib, random
from pathlib import Path
from statistics import median
import numpy as np
from numba import njit
from h1_volatilidad_23k import run as h1
from swing_continuidad import BASE,simulate as swing,DATA
from sesgo_mediana import rounds
from medir_meta23 import rolling,hold_tape,measures,buy_hold
from resumen_revision23 import ceilings
from swing30 import Swing30Trader
from reference import Account
from validate_swing import load_practices
from validate_swing30_media import resample_at_same_price
OUT=DATA.parent/'feedback_23k'
FLAGS={'Swing30':(True,True),'SinApertura76':(False,True),'SinSalida76':(True,False),'SinAmbas76':(False,False)}
N=20000

def save(name,rows):
    OUT.mkdir(exist_ok=True)
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def quote(raw,anchor=128,scale=508):
    return np.clip(np.rint(anchor+scale*(raw/raw[0]-1)),1,255).astype(np.int64)

@njit(cache=True)
def replay(p,tape):
    cash,shares,last,fees=10000,0,0,0;peak=10000;dd=0.
    for i,x in enumerate(p):
        if last>>6==1:
            q=min(last%64,max(0,cash-5)//x)
            if q:shares+=q;cash-=q*x+5;fees+=5
        elif last>>6==2:
            q=min(last%64,shares)
            if q and cash+q*x>=5:shares-=q;cash+=q*x-5;fees+=5
        eq=cash+shares*x;peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
        last=int(tape[i])
    return eq,dd,fees

@njit(cache=True)
def hold(p):
    a=np.zeros(len(p),np.uint8);cash=10000;shares=q=0; goal=(10000-5)//p[0]
    for t,x in enumerate(p):
        q=min(q,max(0,cash-5)//x)
        if q:shares+=q;cash-=q*x+5
        q=min(63,goal-shares,max(0,cash-5)//x)
        a[t]=64+q if q else 0
    return a

def candidates(p, lst):
    for model in lst:
        if model=='H1':
            end,d,f,n,tape=h1(p,True)
            check=replay(p,tape);assert (end,d,f)==check
        elif model=='Mantener':
            tape=hold(p);end,d,f=replay(p,tape)
            assert end==buy_hold(p)
        else:
            a,b=FLAGS[model]
            end,tape=swing(p,*BASE,True,0,False,None,0,a,b)
            final,d,f=replay(p,tape);assert final==end
        yield model,dict(final=int(end),caida_pct=round(100*d,4),comisiones=int(f)),tape

def metrics(p):
    x=np.diff(p);t=np.abs(x);v=np.var(x);block=np.ptp(p[:len(p)//390*390].reshape(-1,390),axis=1)
    return dict(primero=p[0],minimo=p.min(),maximo=p.max(),cero=round(np.mean(t==0),5),abs1=round(np.mean(t==1),5),
      abs8omas=round(np.mean(t>=8),5),bajo76ticks=sum(p<=76),sobre200ticks=sum(p>=200),saturacion1=sum(p==1),
      saturacion255=sum(p==255),rango390_mediana=np.median(block),**{f'VR{k}':round(np.var(p[k:]-p[:-k])/(k*v),4) if v else 0 for k in (1,16,256,4096)})

def attribution(p,n):
    t=Swing30Trader();acct=Account();ci=10000;rows=[];signal=None;cycle=None;pending=0
    for i,x_ in enumerate(p):
        x=int(x_);before=acct.shares;acct.execute(pending,x)
        if not before and acct.shares:
            cycle=dict(serie=n,t_senal=i-1,p_senal=signal[0],activo_senal=signal[1],t_entrada=i,p_entrada=x,capital_inicial=ci)
        if before and not acct.shares:
            rows.append(dict(**cycle,t_fin=i,abierta=False,pnl=acct.cash-ci));cycle=None
        if not acct.shares:ci=acct.cash
        pending=t.receive(x);signal=(x,t.active_market)
        assert (acct.cash,acct.shares)==(t.account.cash,t.account.shares)
    if acct.shares:rows.append(dict(**cycle,t_fin=len(p)-1,abierta=True,pnl=acct.cash+acct.shares*p[-1]-ci))
    assert 10000+sum(r['pnl'] for r in rows)==acct.cash+acct.shares*p[-1]
    return rows

def row_set(g,m,date,p,models,offset=0,anchor=128,scale=508,verbose=False,fin=''):
    assert len(p)==N and p.min()>=1 and p.max()<=255
    new=[]
    for n,z,tape in candidates(p,models):
        if verbose:
            human=measures(p,tape)
            assert human['final']==z['final'] and human['comisiones']==z['comisiones'] and abs(human['caida_max_pct']-z['caida_pct'])<.00006
            for prefix in (70,390,1025,10033):
                other=next(candidates(p[:prefix],(n,)))[2]
                assert np.array_equal(other,tape[:prefix]),(n,prefix)
        new.append(dict(grupo=g,mercado=m,inicio=date,fin=fin,offset=offset,ancla=anchor,escala=scale,modelo=n,**z))
    return new

def main():
    official=load_practices();rows=[];profiles=[];cycles=[];mob=[];boots=[];bootstrap_stats=[]
    all_models=('Swing30','SinApertura76','SinSalida76','SinAmbas76','H1','Mantener')
    for n,raw in official.items():
        p=np.array(raw,dtype=np.int64)
        rows+=row_set('oficial',n,'',p,all_models,anchor=0,scale=0,verbose=True)
        profiles.append(dict(grupo='oficial',mercado=n,inicio='',**metrics(p)))
        cycles+=attribution(p,n)
    print('practicas',[(v['mercado'],v['modelo'],v['final']) for v in rows],flush=True)
    for g,m,a,b,o,raw in rounds():
        p=quote(raw)
        profiles.append(dict(grupo=g,mercado=m,inicio=a,**metrics(p)))
        for anchor in (100,128,160):
            for sc in (380,508,635):
                models=all_models if (anchor,sc)==(128,508) else ('Swing30','H1','Mantener')
                rows+=row_set(g,m,a,quote(raw,anchor,sc),models,o,anchor,sc,verbose=(anchor,sc)==(128,508),fin=b)
    save('atribucion.csv',cycles);save('rondas.csv',rows);save('perfiles.csv',profiles)
    for m,a,b,o,p in rolling():
        mob+=row_set('moviles',m,a,p,all_models,o,fin=b)
    save('moviles.csv',mob)
    for i,(name,raw) in enumerate(official.items()):
        for size in (390,1024):
            for j in range(32):
                seed=23112600+10000*i+size+j
                p=np.array(resample_at_same_price(raw,seed,size),np.int64)
                boots+=row_set('remuestreo'+str(size),name,str(seed),p,('Swing30','H1','Mantener'),anchor=0,scale=0)
                bootstrap_stats.append(dict(bloque=size,mercado=name,semilla=seed,**metrics(p)))
    save('remuestreos.csv',boots);save('perfiles_remuestreo.csv',bootstrap_stats)
    for name,block in [('reserva',[r for r in rows if r['grupo']=='reserva' and r['ancla']==128 and r['escala']==508]),('moviles',mob),('remuestreo',boots)]:
        for model in all_models:
            b=[r for r in block if r['modelo']==model]
            if b:print(name,model,len(b),median(x['final'] for x in b),sum(x['final']>=23000 for x in b),sum(x['final']<10000 for x in b),max(x['caida_pct'] for x in b),flush=True)
if __name__=='__main__':main()
