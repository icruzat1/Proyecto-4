"""Exposición inicial y rebalanceos: mismo capital y mismas reglas de liquidación."""
from pathlib import Path
import numpy as np
from numba import njit
from funciones import *

@njit(cache=True)
def mitad_directa(p, rebalancear=True):
    caja=10000
    acciones=pendiente=acciones_objetivo=0
    ordenes=np.zeros(len(p),np.uint8)
    for t in range(len(p)):
        precio=np.int64(p[t])
        caja,acciones=llena(caja,acciones,pendiente,precio)
        valor=caja+precio*acciones
        if t==0 or (rebalancear and abs(16*precio*acciones-8*valor)>valor):
            acciones_objetivo=valor//(2*precio)
        pendiente=orden_hacia(caja,acciones,acciones_objetivo,precio)
        ordenes[t]=pendiente
    return ordenes


def resumen():
    detalle=[]
    for panel in ('N','O'):
        for m,p in ventanas(panel):
            c=cartera_fraccionaria(p,False)
            d=mitad_directa(p)
            h=mitad_directa(p,False)
            _,sw,_,_=estado(p,FRIO)
            w,no,cu,*_=cuenta(p,c)
            dire,nd,cd,*_=cuenta(p,d)
            hold,nh,ch,*_=cuenta(p,h)
            detalle.append(dict(tanda=panel,escala=m['escala'],mercado=m['mercado'],clave=m['clave'],SW1=sw,
                        mitad=int(w),version_directa=int(dire),mitad_al_inicio=int(hold),delta_rebalanceo=int(w-hold),
                        misma_cinta=int(np.array_equal(c,d)),cantidad_ordenes=int(no),comisiones=int(cu),comisiones_pasiva=int(ch)))
    escribir_csv(OUT/'efecto_rebalanceo.csv',detalle)
    datos=[]
    for z in ('N','O'):
        for es in ESCALAS:
            a=[r for r in detalle if r['tanda']==z and r['escala']==es]
            I=indice_ternas([r['mercado'] for r in a]); sw=np.array([r['SW1'] for r in a])
            alter=np.array([r['mitad'] for r in a]); h=np.array([r['mitad_al_inicio'] for r in a])
            st=estadisticas(alter,h,I);sd=estadisticas(h,sw,I)
            resultado=dict(tanda=z,escala=es,media_mitad=float(alter.mean()),media_pasiva=float(h.mean()),
                            mediana_dif_rebalanceo_ronda=float(np.median(alter-h)),
                            mediana_dif_rebalanceo_terna=st['mediana_pareada'],
                            victorias_frente_pasiva=st['victorias'],w_pasiva_SW1=sd['mediana_pareada'],
                            max_delta_implementacion=max(abs(r['mitad']-r['version_directa']) for r in a),
                            mismos_bytes=sum(r['misma_cinta'] for r in a))
            datos.append(resultado);print(resultado)
    escribir_csv(OUT/'efecto_resumen.csv',datos)
if __name__=='__main__':resumen()
