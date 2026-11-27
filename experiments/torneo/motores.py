"""Rasgos causales y políticas de posición. Los precios externos entran de a uno."""
from itertools import product
import numpy as np
from numba import njit

# Orden y definición forman parte del contrato con el modelo entero y el firmware.
PRECIO, APERTURA, PASO, PREVIO, EDAD, ULTIMO = range(6)
L8, L64, L512, SOB64, BAJ64, SOB512, BAJ512, DESDE_MIN, DESDE_MAX = range(6,15)
E4, E16, E64, E256, E1024 = range(15,20)
R64, R512 = 20, 21
NOMBRES_RASGOS = ("precio","desde_apertura","cambio","cambio_anterior","ticks_igual","ultimo_cambio",
                   "cierre8","cierre64","cierre512","sobre_min64","bajo_max64","sobre_min512",
                   "bajo_max512","sobre_min_ronda","bajo_max_ronda","desv4","desv16","desv64",
                   "desv256","desv1024","rango64","rango512")
PERIODOS = (4,16,64,256,1024)


@njit(cache=True)
def rasgos(px):
    n=len(px)
    x=np.empty((n,22),np.int16)
    lo=hi=anterior=int(px[0]); previo=edad=ultimo=0
    cierres=np.full(3,anterior,np.int64)
    bajos=np.full(2,anterior,np.int64); altos=bajos.copy()
    antlo=bajos.copy(); anthi=altos.copy()
    sumas=np.array([16*anterior*k for k in PERIODOS],np.int64)
    for t in range(n):
        p=int(px[t]); cambio=p-anterior
        edad=min(255,edad+1) if not cambio and t else 0
        if cambio: ultimo=cambio
        x[t,0]=p; x[t,1]=p-int(px[0]); x[t,2]=cambio; x[t,3]=previo
        x[t,4]=edad; x[t,5]=ultimo
        for j in range(3):
            x[t,6+j]=p-cierres[j]
        for j in range(2):
            bajos[j]=min(bajos[j],p); altos[j]=max(altos[j],p)
            minimo=min(bajos[j],antlo[j]); maximo=max(altos[j],anthi[j])
            x[t,9+2*j]=p-minimo; x[t,10+2*j]=maximo-p
            x[t,20+j]=maximo-minimo
        lo=min(lo,p); hi=max(hi,p)
        x[t,13]=p-lo; x[t,14]=hi-p
        for j in range(5):
            L=PERIODOS[j]
            medio=sumas[j]//L
            x[t,15+j]=16*p-medio
            sumas[j]+=16*p-medio
        if (t+1)%8==0: cierres[0]=p
        if (t+1)%64==0:
            cierres[1]=p; antlo[0]=bajos[0]; anthi[0]=altos[0]; bajos[0]=altos[0]=p
        if (t+1)%512==0:
            cierres[2]=p; antlo[1]=bajos[1]; anthi[1]=altos[1]; bajos[1]=altos[1]=p
        previo=cambio; anterior=p
    return x


# Cada política comunica una posición en octavos, o -1 para conservar su objetivo.
@njit(cache=True)
def senales(x,familia,a,b,c,m):
    y=np.full(len(x),-1,np.int8)
    inv=0; local_min=0; local_max=0
    for t in range(len(x)):
        p=x[t,PRECIO]
        if familia==0:  # Desviación de corta duración respecto del centro filtrado.
            d=x[t,E4+a]; largo=x[t,E256]
            if m==0:
                if d<=-b: inv=8
                elif d>=b: inv=0
            elif m==1:
                if d<=-b: inv=8 if largo>=-80 else 4
                elif d>=b: inv=0
            elif m==2:  # Tendencia en lugar de reversión.
                if d>=b: inv=8
                elif d<=-b: inv=0
            else:  # Reversión solo después de un tick estable.
                if x[t,EDAD]>=1:
                    if d<=-b: inv=8
                    elif d>=b: inv=0
            y[t]=inv
        elif familia==1:  # Zonas móviles de inventario, con holgura entre compra y venta.
            if a==0: sobre=x[t,SOB64]; bajo=x[t,BAJ64]
            elif a==1: sobre=x[t,SOB512]; bajo=x[t,BAJ512]
            else: sobre=x[t,DESDE_MIN]; bajo=x[t,DESDE_MAX]
            ancho=sobre+bajo
            if ancho>=b:
                if 4*sobre<=ancho: inv=8
                elif 4*bajo<=ancho: inv=0
                elif m==1 and 3*abs(sobre-bajo)<=ancho: inv=4
                if m==2 and inv==8 and x[t,E1024]<-128: inv=4
                if m==3: # Variante tendencial: se sube al máximo, sale cerca del mínimo.
                    if 4*bajo<=ancho: inv=8
                    elif 4*sobre<=ancho: inv=0
            y[t]=inv
        elif familia==2:  # Una entrada por caída y una salida por retroceso desde el máximo.
            if t==0: local_min=local_max=p
            local_min=min(local_min,p); local_max=max(local_max,p)
            rango=x[t,R512]
            distancia=max(a,rango//b)
            if not inv:
                caida=local_max-local_min
                if caida>=distancia and p>=local_min+max(1,distancia//c):
                    inv=8; local_max=p
            else:
                if local_max-p>=distancia and (m==0 or x[t,E256]<0):
                    inv=0; local_min=local_max=p
            y[t]=inv
    return y


@njit(cache=True)
def ejecutar(px, objetivo, tope, retardo=1, tarifa=5):
    # Un cambio de objetivo fija la nueva cantidad de acciones. Se completa por lotes.
    caja=10000; q=pendiente=ordenes=anterior=meta=0
    pico=10000; caida=0.; expuesto=0; minimo=10000
    tam=len(px); tape=np.zeros(tam,np.uint8); valores=np.empty(tam,np.int64)
    for t in range(tam):
        p=int(px[t])
        if t>=retardo:
            orden=tape[t-retardo]
            k=orden&63
            if orden>>6==1:
                k=min(k,max(0,caja-tarifa)//p)
                if k: caja-=tarifa+k*p; q+=k; ordenes+=1
            elif orden>>6==2:
                k=min(q,k)
                if k and caja+k*p>=tarifa: caja+=k*p-tarifa; q-=k; ordenes+=1
        riqueza=caja+q*p; valores[t]=riqueza
        pico=max(pico,riqueza); caida=max(caida,(pico-riqueza)/pico); minimo=min(minimo,riqueza)
        if q: expuesto+=1
        fraccion=int(objetivo[t])
        if fraccion>=0 and fraccion!=anterior:
            meta=min(tope, (riqueza*fraccion)//(8*p)); anterior=fraccion
        if q<meta:
            k=min(63,meta-q,max(0,caja-tarifa)//p)
            if k: tape[t]=64+k
        elif q>meta:
            tape[t]=128+min(63,q-meta)
    return valores[-1],ordenes,100*caida,expuesto,minimo,tape,valores


def perfiles():
    for a,b,m,tope in product(range(5),(4,12,32,64,128),(0,1,2,3),(63,504)):
        yield ('pulso',a,b,0,m,tope)
    for a,b,m,tope in product(range(3),(3,8,16,32),(0,1,2,3),(63,504)):
        yield ('bandas',a,b,0,m,tope)
    for a,b,c,m,tope in product((3,8,16),(2,4,8),(2,4),(0,1),(63,504)):
        yield ('onda',a,b,c,m,tope)


FAMILIA={'pulso':0,'bandas':1,'onda':2}
