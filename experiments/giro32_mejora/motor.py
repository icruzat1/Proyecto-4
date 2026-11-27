"""Giro parametrizado: el libro aplica la decisión anterior antes de decidir en el tick actual."""
from pathlib import Path
from numba import njit
import numpy as np,sys,csv,json
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/senales'))
from evaluar import series, contabilizar
OUT=ROOT/'evidence/competition/giro32_mejora'
ORIG=(8,3,16,-255,0,0)
NAMES=('rango','rebote','stop','ganancia_min','descuento','trailing')
def guardar(nombre,filas):
    with (OUT/nombre).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(filas[0]),lineterminator='\n');w.writeheader();w.writerows(filas)
@njit(cache=True)
def features(px):
    """Diferencia del bloque anterior, rango, distancia a mínimos/máximos, dirección del tick."""
    n=len(px);res=np.zeros((n,5),np.int16)
    lo=255;hi=0;pl=255;ph=0;last=0;ran=0;delta=0;op=0
    for i in range(n):
        x=int(px[i]); k=i%32
        if k==0:op=x
        lo=min(lo,x);hi=max(hi,x)
        res[i,0]=ran;res[i,1]=delta;res[i,2]=x-min(pl,lo);res[i,3]=max(ph,hi)-x;res[i,4]=(x>last)-(x<last)
        if k==31:
            ran=hi-lo;delta=2*(x-op);pl=lo;ph=hi;lo=255;hi=0
        last=x
    return res
@njit(cache=True)
def corrida(px,ft,c,tape):
    R,G,S,H,D,T=c
    cash=10000;q=d=ent=top=orders=0;peak=10000;dd=0.
    for i in range(len(px)):
        x=int(px[i])
        if d==127:
            n=min(63,max(0,cash-5)//x)
            if n: cash-=n*x+5;q=n;ent=x;top=x;orders+=1
        elif d>=129:
            if cash+q*x>=5:cash+=q*x-5;q=0;orders+=1
        d=0
        ran,delta,up,down,sign=ft[i,0],ft[i,1],ft[i,2],ft[i,3],ft[i,4]
        if q==0:
            if ran>=R and -delta>=ran and sign>0 and up>=G and down>=D:d=127
        else:
            top=max(top,x)
            if x<=ent-S or (T and top>=ent+24 and x<=top-T) or (x>=ent+H and ran>=R and delta>=ran and sign<0 and down>=G):
                d=128+q
        if len(tape):tape[i]=d
        e=cash+q*x;peak=max(peak,e);dd=max(dd,(peak-e)/peak)
    return cash+q*int(px[-1]),dd*100,orders,cash,q
@njit(cache=True)
def panel(precios,fts,configs):
    n=len(precios);out=np.zeros((len(configs),n,3));none=np.empty(0,np.uint8)
    for j in range(len(configs)):
        for i in range(n):
            e,dd,nord,_,__=corrida(precios[i],fts[i],configs[j],none)
            out[j,i,0]=e;out[j,i,1]=dd;out[j,i,2]=nord
    return out
def matrices(ss):
    p=np.stack([np.frombuffer(r[-1],dtype=np.uint8) for r in ss])
    return p,np.stack([features(x) for x in p])
