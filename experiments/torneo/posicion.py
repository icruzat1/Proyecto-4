"""Exposición de fondo, entradas tras saltos y pronósticos aprendidos durante la propia ronda."""
from itertools import product
import json
import numpy as np
from numba import njit

from motores import PRECIO, APERTURA, EDAD, E4, E16, E64, E256, E1024, R64, R512, SOB512, BAJ512, ejecutar
from seleccion import preparar, bases, prepararpuntos, puntuar
from muestras import OUT, escribir_csv


@njit(cache=True)
def fondo(x, regla, velocidad, umbral, base, proteccion):
    y=np.empty(len(x),np.int8)
    tactica=0; nucleo=0
    entrada=pico=0; duracion=0
    for t in range(len(x)):
        p=x[t,PRECIO]; apertura=p-x[t,APERTURA]
        rapido=x[t,E16 if velocidad==0 else E64]
        ancho=x[t,R512]
        if base==0: nucleo=0
        elif base==1: nucleo=2
        elif base==2: nucleo=4
        elif base==3:
            if t==0: nucleo=2
            if x[t,E1024]>64: nucleo=4
            elif x[t,E1024]<-64: nucleo=0
        else:
            if t==0: nucleo=4
            if p*8>apertura*9: nucleo=2
            elif p*8<apertura*7: nucleo=4
        if regla==0:  # Choque de precio, con salida al recuperar el centro reciente.
            if not tactica and rapido<=-umbral*16:
                tactica=1; entrada=p; pico=p; duracion=0
            elif tactica and (rapido>=umbral*8 or (rapido>=0 and p>=entrada+2)):
                tactica=0
        elif regla==1: # El retroceso se compra solo tras abandonar el mínimo.
            if not tactica and ancho>=umbral and x[t,SOB512]*3<=ancho and x[t,SOB512]>=max(1,ancho//12):
                tactica=1; entrada=p; pico=p; duracion=0
            elif tactica and (x[t,BAJ512]*4<=ancho or (pico-entrada>=umbral and pico-p>=max(2,umbral//2))):
                tactica=0
        elif regla==2: # Abre con una ruptura, liquida al volver bajo la tendencia lenta.
            if not tactica and rapido>=umbral*8 and x[t,E256]>=umbral*16:
                tactica=1; entrada=p; pico=p; duracion=0
            elif tactica and x[t,E256]<=-umbral*16: tactica=0
        else: # Conservar tras la primera compra hasta un retroceso amplio desde el pico.
            if not tactica and (rapido<=-umbral*16 or (x[t,E1024]>umbral*16 and rapido>0)):
                tactica=1; entrada=p; pico=p; duracion=0
            elif tactica and pico-p>=max(2*umbral,ancho//2): tactica=0
        if tactica:
            duracion+=1; pico=max(pico,p)
        obj=8 if tactica else nucleo
        if proteccion==1 and p*4<apertura*3 and x[t,E256]<-64: obj=min(obj,4)
        if proteccion==2 and p*2<apertura and x[t,E16]>0: obj=8
        y[t]=obj
    return y


@njit(cache=True)
def online(x,paso,modo,memoria,umbral,arranque):
    # Un grupo aprende la ganancia posterior a la ejecución real de un bloque.
    # Al decidir en t se utiliza un retorno cuya cotización final ya llegó.
    saldos=np.zeros(45,np.int64); cuentas=np.zeros(45,np.int64)
    y=np.full(len(x),-1,np.int8); anterior=-1; iniciado=-1; entrada=0; posicion=arranque
    for t in range(len(x)):
        p=x[t,PRECIO]
        if t%paso==1:
            if iniciado>=0:
                cambio=max(-32,min(32,p-entrada))
                s=saldos[iniciado]; n=cuentas[iniciado]
                if n>=memoria: s-=s//memoria
                saldos[iniciado]=s+cambio*16; cuentas[iniciado]=min(memoria,n+1)
            iniciado=anterior; entrada=p
        if t%paso: continue
        vel=x[t,E16 if modo%2==0 else E64]
        tendencia=x[t,E256 if modo<2 else E1024]
        magnitud=0 if vel<=-64 else 1 if vel<-8 else 4 if vel>=64 else 3 if vel>8 else 2
        grueso=0 if tendencia<-48 else 2 if tendencia>48 else 1
        if modo<2: zona=0 if x[t,APERTURA]<-16 else 2 if x[t,APERTURA]>16 else 1
        else: zona=0 if x[t,BAJ512]*3<x[t,R512] else 2 if x[t,SOB512]*3<x[t,R512] else 1
        estado=magnitud+5*grueso+15*zona
        s=saldos[estado]; n=cuentas[estado]
        if n>=3:
            if s>=umbral*n: posicion=8
            elif s<=-umbral*n: posicion=0
        anterior=estado; y[t]=posicion
    return y


def ajustar():
    m,p,x=preparar('desarrollo'); info=prepararpuntos(m,bases(m,p))
    resultados=[]
    grupos=[('fondo',product(range(4),range(2),(3,8,16),range(5),range(3))),
            ('online',product((8,32,128,512),range(4),(8,32),(2,8),(0,4)))]
    for fam,params in grupos:
        for pr in params:
            signos=[(fondo if fam=='fondo' else online)(xx,*pr) for xx in x]
            for tope in (63,504):
                w=np.array([ejecutar(px,sy,tope)[0] for px,sy in zip(p,signos)])
                nota,d,q,win,d50,q50,win50=puntuar(w,info)
                resultados.append(dict(familia=fam,config=list(pr),tope=tope,nota=round(nota,4),delta25=d,q25=q,
                                       win25=round(win,4),delta50=d50,q50=q50,win50=round(win50,4)))
    resultados.sort(key=lambda r:-r['nota'])
    escribir_csv(OUT/'ajuste_posicion.csv',resultados)
    mejores=[next(r for r in resultados if r['familia']==f) for f,_ in grupos]
    (OUT/'finalistas_posicion.json').write_text(json.dumps(mejores,indent=2)+'\n')
    print(mejores)


if __name__=='__main__': ajustar()
