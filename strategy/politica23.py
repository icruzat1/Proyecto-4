"""Alternative: estimate the value of changing position, including delayed fills."""
import csv,json
import numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from meta23_revision import external,audits,stats,OUT,dump,N
from medir_meta23 import rolling,measures
S=480

@njit(cache=True)
def states(p):
    a=np.zeros(len(p),np.int32);side=1;previous=1;age=0;ma=float(p[0]);vol=0.25
    for t,x in enumerate(p):
        d=x-p[max(0,t-1)]
        if d:
            previous=side;side=1 if d>0 else -1;age=0
        else:age+=1
        z=x-ma
        binz=0 if z< -2 else 1 if z< -.4 else 2 if z<.4 else 3 if z<2 else 4
        binage=0 if age==0 else 1 if age==1 else 2 if age==2 else 3 if age<5 else 4 if age<9 else 5
        binvol=0 if vol<.15 else 1 if vol<.30 else 2 if vol<.55 else 3
        a[t]=((((int(side>0)*2+int(previous==side))*6+binage)*5+binz)*4+binvol)
        vol+=(min(5,abs(d))-vol)/64
        ma+=(x-ma)/32
    return a


def fit(waves):
    n=np.zeros(S);reward=np.zeros(S);count=np.zeros(S*S)
    for *_,p in waves:
        for q in (p,256-p):  # directional symmetry, no bet on a ticker or an upward drift
            s=states(q);f=s[64:-2];b=s[65:-1]
            n+=np.bincount(f,minlength=S)
            count+=np.bincount(f*S+b,minlength=S*S)
            reward+=np.bincount(f,np.clip(q[66:]-q[65:-1],-3,3),minlength=S)
    return n,reward,coo_matrix(count.reshape(S,S)).tocsr()


def policy(data,cost,shrink,bias):
    n,r,M=data;v=np.zeros(S)
    for _ in range(100):
        edge=(r+0.98*(M@v))/(n+shrink)+bias
        w=np.clip(edge,-cost,cost)
        if abs(w-v).max()<1.e-8:break
        v=w
    return np.where(edge>cost,1,np.where(edge< -cost,-1,0)).astype(np.int8)


@njit(cache=True)
def execute(p,s,table,core,trace=False):
    tape=np.zeros(len(p) if trace else 0,np.uint8)
    cash=10000;shares=order=0;want=core
    for t,x in enumerate(p):
        if order>0:
            q=min(order,max(0,cash-5)//x)
            if q:cash-=q*x+5;shares+=q
        elif order<0:
            q=min(-order,shares)
            if q and cash+q*x>=5:cash+=q*x-5;shares-=q
        if t>=64:
            action=table[s[t]]
            if action:want=100 if action>0 else core
        target=max(0,(cash+shares*x-5)*want//100//x)
        gap=target-shares
        order=min(63,gap,max(0,cash-5)//x) if gap>0 and (not shares or gap>=8) else max(-63,gap) if gap<0 and (not want or gap<=-8) else 0
        if trace:tape[t]=64+order if order>0 else 128-order if order<0 else 0
    return cash+shares*p[-1],tape


def main():
    known,pub=audits()
    train=external()+pub  # 4 unrelated stocks plus the two development practices
    calibration=[r for r in known if r[0]=='ajuste']
    data=fit(train); dev=[(r[-1],states(r[-1])) for r in calibration]
    best=None;log=[]
    for c in (.025,.05,.075,.1,.15,.22,.32):
        for shrink in (64,512,2048):
            for bias in (0,.002,.006,.015):
                table=policy(data,c,shrink,bias)
                for core in (0,35):
                    z=[execute(p,s,table,core)[0] for p,s in dev];h,med,l,w=stats(z)
                    key=(h,med,-l,w)
                    log.append(dict(c=c,shrink=shrink,bias=bias,core=core,hits=h,mediana=med,bajo10=l,minimo=w))
                    if best is None or key>best[0]:
                        best=key,(c,shrink,bias,core),table
    key,cfg,table=best;dump('ajuste_politica.csv',log)
    (OUT/'politica.json').write_text(json.dumps(dict(parametros=cfg,tabla=table.tolist()))+'\n')
    print('POLITICA DEV',key,cfg,flush=True)
    rows=[]
    for g,m,a,b,o,p in [r for r in known if r[0]=='reserva']+pub:
        val,tape=execute(p,states(p),table,cfg[-1],True)
        for cut in (217,1875,9270):
            assert np.array_equal(tape[:cut],execute(p[:cut],states(p[:cut]),table,cfg[-1],True)[1])
        s=measures(p,tape);assert s['final']==val
        rows.append(dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,**s))
    dump('politica_rondas.csv',rows)
    row2=[]
    for m,a,b,o,p in rolling():
        row2.append(dict(mercado=m,inicio=a,fin=b,offset=o,final=execute(p,states(p),table,cfg[-1])[0]))
    dump('politica_moviles.csv',row2)
    print('POLITICA MOVILES',stats([r['final'] for r in row2]),'RESERVA',stats([r['final'] for r in rows if r['grupo']=='reserva']),'PUBLICAS',[r['final'] for r in rows if r['grupo']=='oficial'],flush=True)
if __name__=='__main__':main()
