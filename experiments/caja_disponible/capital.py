"""Protección del patrimonio y compra escalonada alrededor de un precio de referencia."""
import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
from numba import njit

from evaluacion_caja import (SALIDA,CARPETA,ESCALAS,formacion,puntaje,preparar,detalle,
                     resultados,cuenta,reserva,validar_cuenta,escribir_csv,huella,cartera_fraccionaria)
from funciones import llena, orden_hacia


@njit(cache=True)
def operar(pxs,modo,fr,multiplo,retenido):
    caja=10000
    q=pendiente=objetivo=0
    pico=10000
    referencia16=16*np.int64(pxs[0])
    cinta=np.zeros(len(pxs),np.uint8)
    for t in range(len(pxs)):
        p=np.int64(pxs[t]);caja,q=llena(caja,q,pendiente,p)
        valor=caja+q*p
        if modo==0:
            pico=max(pico,valor)
            piso=fr+(pico-10000)*retenido//4
            cantidad=max(0,min(valor,multiplo*(valor-piso)))//p
        else:
            if retenido and t>0 and t%256==0:
                referencia16+=p-(referencia16+8)//16
            ref=max(1,(referencia16+8)//16)
            ancho=max(1,ref*multiplo//4)
            # Al precio de referencia, la meta inicial equivale a fr/4 del capital inicial.
            cantidad=10000*fr*max(0,ancho+ref-p)//(4*ref*ancho)
            cantidad=min(cantidad,valor//p)
        if t==0 or 16*abs(cantidad-q)*p>valor:
            objetivo=cantidad
        pendiente=orden_hacia(caja,q,objetivo,p);cinta[t]=pendiente
    return cinta


def firma():
    return {n:huella(CARPETA/n) for n in ('capital.py','evaluacion_caja.py','protocolo_capital.md','cartera_ociosa.py')}


def config(r):return tuple(r[k] for k in ('modo','fr','multiplo','retenido'))


def seleccionar():
    fn=formacion();filas=[]
    opciones=[(0,f,m,l) for f,m,l in product((6000,7500,8750),(2,3),(0,2,3))]
    opciones.extend((1,f,m,l) for f,m,l in product((1,2,3),(1,2,4),(0,1)))
    for cfg in opciones:
        ws=[cuenta(x['p'],operar(x['p'],*cfg))[0] for x in fn]
        filas.append(dict(familia=('proteccion','inventario')[cfg[0]],modo=cfg[0],fr=cfg[1],multiplo=cfg[2],retenido=cfg[3],
                          puntaje=round(puntaje(fn,ws),4)))
    elegidos={n:max((r for r in filas if r['familia']==n),key=lambda r:r['puntaje']) for n in ('proteccion','inventario')}
    escribir_csv(SALIDA/'capital_formacion.csv',filas)
    f=dict(politicas=elegidos,principal=max(elegidos,key=lambda n:elegidos[n]['puntaje']),huellas=firma())
    (SALIDA/'capital_congelado.json').write_text(json.dumps(f,indent=2)+'\n',encoding='utf-8')
    print(elegidos,flush=True)


def cargar_capital():
    f=json.loads((SALIDA/'capital_congelado.json').read_text());assert f['huellas']==firma()
    return f


def evaluar(z):
    f=cargar_capital();filas=[];vistas=set();pasos=0
    for m,raw in reserva(SALIDA/z):
        if m['escala'] not in ESCALAS:continue
        p=np.frombuffer(raw,np.uint8);d=preparar(m,p)
        for n,t in [('SW1',d['cinta']),('mitad',cartera_fraccionaria(p,False))]:filas.append(detalle(d,n,t))
        for n,r in f['politicas'].items():
            cfg=config(r);t=operar(p,*cfg);filas.append(detalle(d,n,t))
            if m['mercado'] not in vistas:
                pasos+=validar_cuenta(p,t)
                for k in (983,6399,16001):assert np.array_equal(t[:k],operar(p[:k],*cfg))
        vistas.add(m['mercado'])
    rs=resultados('capital_'+z,filas)
    print(z,pasos,[(r['regla'],r['mediana_pareada'],r['gana_pct'],r['dif_q25']) for r in rs
                   if r['contra']=='SW1' and r['filtro']=='todas' and r['escala']=='banda25'],flush=True)


if __name__=='__main__':
    par=argparse.ArgumentParser();par.add_argument('etapa',choices=('formacion','R','S'));e=par.parse_args().etapa
    if e=='formacion':seleccionar()
    else:evaluar(e)
