"""Compara la cuenta real con la sombra interna cuando el operador reinicia solo la externa."""
from itertools import permutations
import json
import numpy as np
from numba import njit
from muestras import OUT, series, fabrica, escribir_csv

@njit(cache=True)
def llena(c,q,orden,p):
    k=orden&63
    if orden>>6==1:
        k=min(k,max(0,c-5)//p)
        if k:c-=p*k+5;q+=k
    elif orden>>6==2:
        k=min(q,k)
        if k and c+p*k>=5: c+=p*k-5;q-=k
    return c,q

@njit(cache=True)
def estado(precios,en):
    c,q,orden,apertura,ancla,res,modo=en
    real=10000; qr=0; n=len(precios); tape=np.empty(n,np.uint8); cartera=np.empty((n,2),np.int64)
    for i in range(n):
        p=np.int64(precios[i])
        if not apertura: apertura=ancla=p
        c,q=llena(c,q,orden,p); real,qr=llena(real,qr,orden,p)
        orden=0
        if p<=8:
            modo=1
            if c>=p+5: orden=127
        else:
            if modo==1 and p>=24: modo=2
            if modo==2 and not q:modo=0
            if modo==2: orden=128+min(63,q)
            elif modo==0:
                d=2*(p-ancla)+max(-24,min(24,ancla-apertura))
                if d<=-4:
                    qty=min(63,max(0,c-3005)//p)
                    if qty:orden=64+qty
                elif d>=32 and q: orden=128+min(63,q)
        res+=p-ancla
        if res>=128: ancla+=1;res-=128
        elif res<=-128: ancla-=1;res+=128
        tape[i]=orden;cartera[i,0]=c;cartera[i,1]=q
    return (c,q,orden,apertura,ancla,res,modo),real+qr*p,tape,cartera

FRIO=(10000,0,0,0,0,0,0)
def medir():
    salidas=[]; res={}
    for e in ('G','H'):
        casos=[(m,px) for m,px in series(e) if m['escala']=='banda25']; base=[]
        for m,px in casos:
            fin,w,tape,port=estado(px,FRIO); a=fabrica('SW1')
            for i,p in enumerate(px):
                b=a.receive(int(p))
                assert (int(tape[i]),int(port[i,0]),int(port[i,1]))==(b,a.account.cash,a.account.shares)
            base.append((fin,w))
        rng=np.random.default_rng(2026112633)
        # Tres empresas distintas. Muestra de 300 ternas ORDENADAS con semilla independiente del precio.
        tt=[c for c in permutations(range(25),3) if len({casos[i][0]['mercado'] for i in c})==3]
        ds=[]
        for h in sorted(rng.choice(len(tt),size=300,replace=False)):
            i,j,k=tt[h];fin0,w0=base[i]
            fin1,w1,_,_=estado(casos[j][1],fin0); _,w2,_,_=estado(casos[k][1],fin1)
            orig=sum(base[a][1] for a in (i,j,k)); stale=w0+w1+w2; ds.append(orig-stale)
            salidas.append(dict(tanda=e,primera=casos[i][0]['clave'],segunda=casos[j][0]['clave'],tercera=casos[k][0]['clave'],
                          con_reinicio=orig,sin_reinicio_local=stale,diferencia=orig-stale,segunda_frio=base[j][1],
                          segunda_caliente=w1,tercera_frio=base[k][1],tercera_caliente=w2))
        d=np.array(ds)
        res[e]=dict(n=len(d),ganan=int(sum(d>0)),empates=int(sum(d==0)),mediana=float(np.median(d)),
                  p10=float(np.percentile(d,10)),p90=float(np.percentile(d,90)),minimo=int(d.min()),maximo=int(d.max()))
    escribir_csv(OUT/'continuidad_ternas.csv',salidas);(OUT/'continuidad.json').write_text(json.dumps(res,indent=2)+'\n');print(res)
if __name__=='__main__': medir()
