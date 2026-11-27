"""Referencia con futuro conocido. Nunca se importa desde el firmware o las políticas."""
import argparse
import numpy as np
from numba import njit
from muestras import OUT, series, fabrica, escribir_csv


@njit(cache=True)
def retrospectiva(px):
    # Mejor caja de un camino que acabó k pares completos y ya está plano.
    plana=np.full(4,-100000000,np.int64); plana[0]=10000
    # saldo restante al haber comprado exactamente q, después de k pares completos.
    largo=np.full((3,64),-100000000,np.int64)
    menor=256; tickmin=0; mejor=10000; i0=i1=0
    for t in range(1,len(px)):
        p=int(px[t])
        if menor<256:
            q=min(63,9995//menor)
            saldo=10000+(p-menor)*q-10
            if saldo>mejor: mejor=saldo; i0=tickmin; i1=t
        if p<menor: menor=p; tickmin=t
        # Orden descendente y venta antes de compra impiden dos operaciones por tick.
        for k in range(2,-1,-1):
            libre=plana[k]; mx=plana[k+1]
            for q in range(1,64):
                anterior=largo[k,q]
                mx=max(mx,anterior+q*p-5)
                resto=libre-q*p-5
                if resto>=0 and resto>anterior: largo[k,q]=resto
            plana[k+1]=mx
    assert max(plana[0],plana[1])==mejor
    return mejor,i0,i1,max(plana)


def contar(etapa):
    salida=[]
    for m,px in series(etapa):
        mejor,ini,fin,tres=retrospectiva(px)
        a=fabrica('SW1'); car=[]; qs=[]
        for p in px:
            p=int(p); a.receive(p); car.append(a.account.cash+p*a.account.shares); qs.append(a.account.shares)
        assert fin>ini
        # q[t] es la posición tras ejecutar al precio t y antes del cambio a t+1.
        qs=np.array(qs); pct=float(np.mean(qs[ini:fin]==0)*100)
        salida.append(dict(etapa=etapa,clave=m['clave'],mercado=m['mercado'],escala=m['escala'],
               uno=mejor,tres=tres,tick_compra=ini,tick_venta=fin,precio_compra=int(px[ini]),
               precio_venta=int(px[fin]),acciones_sw1_min=qs[ini],acciones_sw1_max=qs[fin],
               ganancia_sw1_tramo=car[fin]-car[ini],porcentaje_en_caja=round(pct,2),cierre_sw1=car[-1]))
    escribir_csv(OUT/f'oportunidades_{etapa}.csv',salida)
    for e in ('banda25','banda50'):
        s=[r for r in salida if r['escala']==e]
        print(etapa,e,{k:round(np.median([v[k] for v in s]),1) for k in ('uno','tres','ganancia_sw1_tramo','porcentaje_en_caja','cierre_sw1')})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__); cli.add_argument('tanda',choices=('desarrollo','G','H'))
    contar(cli.parse_args().tanda)
