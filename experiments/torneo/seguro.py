"""Dos libros causales: conserva SW1 en memoria incluso cuando reduce la exposición real."""
from itertools import product
import json
import numpy as np
from numba import njit
from muestras import OUT, fabrica, escribir_csv
from seleccion import preparar, bases, prepararpuntos, puntuar


def sombra(px):
    trader=fabrica('SW1'); q=np.zeros(len(px),np.int32); w=q.copy(); od=np.zeros(len(px),np.uint8)
    for t,pr in enumerate(px):
        p=int(pr); od[t]=trader.receive(p)
        q[t]=trader.account.shares; w[t]=trader.account.cash+p*q[t]
    return q,w,od


@njit(cache=True)
def seguro(px, qs, ws, od, perdida, conservar, recuperacion, reinvertir):
    caja=10000; q=ops=inv=0; etapa=0; superficie=10000; valle=10000; reloj=0
    pico=10000; minimo=10000; dd=0.
    n=len(px); tape=np.zeros(n,np.uint8); valores=np.empty(n,np.int64)
    for t in range(n):
        p=int(px[t]); k=(tape[t-1]&63) if t else 0; lado=(tape[t-1]>>6) if t else 0
        if lado==1:
            k=min(k,max(0,caja-5)//p)
            if k: caja-=p*k+5; q+=k; ops+=1
        elif lado==2:
            k=min(q,k)
            if k and caja+p*k>=5: caja+=p*k-5; q-=k; ops+=1
        w=caja+p*q; pico=max(pico,w); minimo=min(minimo,w); dd=max(dd,(pico-w)/pico)
        valores[t]=w
        if q: inv+=1
        sombra_actual=ws[t]
        if etapa==0:
            superficie=max(superficie,w)
            piso=10000-perdida
            if superficie>=11500: piso=max(piso,10000+(superficie-10000)*conservar//100)
            if w<=piso:
                etapa=1; valle=sombra_actual; reloj=0
        else:
            valle=min(valle,sombra_actual); reloj+=1
            if recuperacion and reloj>=256 and sombra_actual>=valle+recuperacion and (reinvertir!=2 or qs[t]>0):
                etapa=0; superficie=w
        # Usar solo la orden ya calculada por SW1 en t; no las acciones del tick t+1.
        orden=od[t]; k0=orden&63; lado0=orden>>6
        objetivo=qs[t]+(k0 if lado0==1 else -k0 if lado0==2 else 0)
        objetivo=max(0,objetivo)
        if etapa: objetivo=objetivo//2 if reinvertir==1 else 0
        d=objetivo-q
        if d>0:
            a=min(63,d,max(0,caja-5)//p)
            if a: tape[t]=64+a
        elif d<0: tape[t]=128+min(-d,63)
    return valores[-1],ops,100*dd,inv,minimo,tape,valores


def ajustar():
    m,p,x=preparar('desarrollo'); ref=bases(m,p); info=prepararpuntos(m,ref)
    s=[sombra(px) for px in p]; tabla=[]
    for conf in product((800,2000,5000,10000),(0,50,80),(0,500,1500,3500),(0,1,2)):
        w=np.array([seguro(px,*sh,*conf)[0] for px,sh in zip(p,s)])
        nota,d,q,win,d50,q50,win50=puntuar(w,info)
        tabla.append(dict(familia='seguro',config=list(conf),nota=round(nota,4),delta25=d,q25=q,
                          win25=round(win,4),delta50=d50,q50=q50,win50=round(win50,4)))
    tabla.sort(key=lambda v:-v['nota']); escribir_csv(OUT/'ajuste_seguro.csv',tabla)
    (OUT/'finalista_seguro.json').write_text(json.dumps(tabla[0],indent=2)+'\n')
    print(tabla[0])

if __name__=='__main__': ajustar()
