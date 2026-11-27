"""Detecta la fase de los saltos usando solo el flujo SPI y coteja después contra la hora real."""
import argparse
from pathlib import Path
import numpy as np
from numba import njit
from muestras import OUT, escribir_csv, fabrica, indice_ternas, estadisticas
from escalas import crudas
from seguro import sombra
from continuidad import llena

@njit(cache=True)
def anticipar(px):
    marca=np.zeros(len(px),np.bool_); antes=np.zeros(len(px),np.bool_)
    fases=np.full(6,-1,np.int64); pesos=np.zeros(6,np.int64)
    best=0; centro=-1; k=0; puntuacion=0; salto=0; cual=0
    for t in range(1,len(px)):
        j=t%390
        if j==0:
            fases[k%6]=cual; pesos[k%6]=min(14,salto); k+=1; salto=0; cual=0
            puntuacion=0; centro=-1
            for a in range(6):
                if fases[a]<0: continue
                v=0; votos=0
                for b in range(6):
                    d=abs(fases[a]-fases[b]); d=min(d,390-d)
                    if fases[b]>=0 and d<=7 and pesos[b]>=2: v+=pesos[b]; votos+=1
                if votos>=2 and v>puntuacion: puntuacion=v; centro=fases[a]
        # Decidir antes de consumir el cambio del minuto siguiente. La máscara marca
        # dónde se desea estar comprado DESPUÉS de ejecutar la orden emitida ahora.
        if centro>=0:
            desfase=(j-centro+195)%390-195
            if -15<=desfase<=5: marca[t]=True
            if -15<=desfase<=-2: antes[t]=True
        d=abs(np.int64(px[t])-np.int64(px[t-1]))
        if d>salto:salto=d; cual=j
    return marca,antes


@njit(cache=True)
def operar(px,qsw,od,marca,modo):
    c=10000; q=odr=ordenes=0; vencido=0
    for t in range(len(px)):
        p=np.int64(px[t]); pre=q; c,q=llena(c,q,odr,p)
        if q!=pre: ordenes+=1
        objetivo=0; odr=0
        if modo==1:
            o=od[t]; objetivo=max(0,qsw[t]+((o&63) if o>>6==1 else -(o&63) if o>>6==2 else 0))
        if marca[t] and not (t and marca[t-1]):
            if modo==1: vencido=max(objetivo,(q+(c//p)+objetivo)//2)
            elif t>=330 and np.int64(px[t-330])-p>=max(2,int(px[0])//100): vencido=min(504,q+c//p)
            else: vencido=0
        if marca[t]: objetivo=max(objetivo,vencido)
        if q<objetivo:
            y=min(63,objetivo-q,max(0,c-5)//p)
            if y: odr=64+y
        elif q>objetivo: odr=128+min(63,q-objetivo)
    return c+q*p,ordenes


def ejecutar(rutas):
    a=[]; sumas=[]
    for e,m,x,ref,t in crudas(rutas,con_reloj=True):
        px=np.clip(np.rint(128+508*(x/ref-1)),1,255).astype(np.uint8)
        real=np.flatnonzero(np.array(t.date[1:])!=np.array(t.date[:-1]))+1
        assert len(real)==51
        cambio=np.abs(np.diff(px.astype(int))); grandes=np.argsort(-cambio,kind='stable')[:20]+1
        mask,ant=anticipar(px)
        # Una decisión en t-2 se ejecuta a t-1 y sus acciones participan en el salto al tick t.
        cover=np.zeros(len(px),bool);cover[2:]=mask[:-2]
        qs,sw,od=sombra(px);gratis=fabrica('SW1')
        gratis.account.commission=0
        for p in px: gratis.receive(int(p))
        sin_fee=gratis.account.cash+int(px[-1])*gratis.account.shares
        # Separar la suma pagada del efecto de repetir todas las decisiones sin comisión.
        con=fabrica('SW1')
        for p in px: con.receive(int(p))
        w0,n0=operar(px,qs,od,mask,0);w1,n1=operar(px,qs,od,mask,1)
        a.append(dict(tanda=e,mercado=m['mercado'],clave=m['clave'],sw1=int(sw[-1]),comisiones=con.account.orders*5,
               sin_comisiones=sin_fee,gratis_delta=sin_fee-int(sw[-1]),aperturas=51,aperturas_cubiertas=int(cover[real].sum()),
               ticks_cubiertos=int(cover.sum()),top20_en_apertura=int(np.isin(grandes,real).sum()),top20_cubiertos=int(cover[grandes].sum()),
               libre=w0,ordenes_libre=n0,sobre_ancla=w1,ordenes_sobre_ancla=n1))
    escribir_csv(OUT/'saltos_rondas.csv',a)
    for e in ('G','H'):
        sub=[r for r in a if r['tanda']==e];idx=indice_ternas([r['mercado'] for r in sub]); b=[r['sw1'] for r in sub]
        for modo in ('libre','sobre_ancla'):
            s=estadisticas([r[modo] for r in sub],b,idx)
            sumas.append(dict(tanda=e,regla=modo,**s,porcentaje_gana=round(100*s['victorias']/len(idx),2),
                 aperturas_detectadas=sum(r['aperturas_cubiertas'] for r in sub),
                 cobertura_ticks=round(sum(r['ticks_cubiertos'] for r in sub)/5000,2),
                 top20_apertura=sum(r['top20_en_apertura'] for r in sub),
                 mediana_efecto_comision=float(np.median([r['gratis_delta'] for r in sub]))))
    escribir_csv(OUT/'saltos_resumen.csv',sumas);print(sumas)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('panel','tesla','amd','meta'): p.add_argument('--'+k,required=True,type=Path)
    ejecutar(vars(p.parse_args()))
