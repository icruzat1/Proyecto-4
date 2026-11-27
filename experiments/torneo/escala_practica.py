"""Transformación de control de la práctica de Meta aplicada a históricos; no sirve para seleccionar."""
from muestras import ETAPAS_T, reserva
from torneo import cargar, medir_px, tablas
import numpy as np
def evaluar():
    conf=cargar()
    for e in ('G','H'):
        filas=[]
        for m,raw in reserva(ETAPAS_T[e]):
            if m['escala']!='extremos100': continue
            z=np.frombuffer(raw,np.uint8)
            for n,d in medir_px(z,conf['perfiles']).items():
                filas.append(dict(etapa=e+'_100',nombre=n,clave=m['clave'],mercado=m['mercado'],escala=m['escala'],
                      inicio=m['inicio'],fin=m['fin'],minimo_precio=int(z.min()),maximo_precio=int(z.max()),**d))
        tablas(e+'_100',filas)
if __name__=='__main__':evaluar()
