"""Políticas causales. Cada orden se liquida en el tick que sigue, nunca en el mismo."""
import numpy as np
from numba import njit
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'torneo'))
from continuidad import llena

@njit(cache=True)
def ancla(px,reserva,corredor,distancia):
    # Misma EMA, primera referencia y modo profundo de SW1. Al vender, una fracción del
    # lote sigue el máximo observado. Puede detenerse sin esperar una nueva señal de SW1.
    n=len(px); tape=np.zeros(n,np.uint8); c=10000;q=orden=ac=modo=0
    origen=ema=np.int64(px[0]); pico=0; restante=-1; en_venta=False
    for t in range(n):
        p=np.int64(px[t]); c,q=llena(c,q,orden,p); orden=0
        if p<=8:
            modo=1; restante=-1; en_venta=False
            if c>=p+5:orden=127
        else:
            if modo==1 and p>=24:modo=2
            if modo==2 and not q:modo=0
            if modo==2:orden=128+min(63,q)
            elif modo==0:
                d=2*(p-ema)+max(-24,min(24,ema-origen))
                if d<=-4:
                    k=min(63,max(0,c-reserva-5)//p)
                    if k:orden=64+k
                    restante=-1;en_venta=False
                elif corredor==0:
                    if d>=32 and q:orden=128+min(63,q)
                elif q:
                    if d>=32 and (not en_venta):
                        en_venta=True;restante=(q*corredor)//4;pico=p
                    if en_venta:
                        pico=max(pico,p)
                        if pico-p>=max(2,distancia*pico//100):restante=0
                        if q>restante:orden=128+min(63,q-restante)
                else:
                    restante=-1;en_venta=False
        ac+=p-ema
        if ac>=128:ema+=1;ac-=128
        elif ac<=-128:ema-=1;ac+=128
        tape[t]=orden
    return tape

@njit(cache=True)
def bloques(px,paso=32):
    n=(len(px)+paso-1)//paso
    x=np.empty((n,23),np.int16); cierres=np.empty(n,np.int64)
    bajo=np.empty(n,np.int64);alto=bajo.copy()
    low=high=p0=np.int64(px[0]); uso=0
    for i in range(n):
        t=i*paso;p=np.int64(px[t]);cierres[i]=p
        mn=p;mx=p; cambio=0
        for k in range(max(0,t-paso+1),t+1):
            pk=np.int64(px[k]);mn=min(mn,pk);mx=max(mx,pk)
            if k:cambio+=abs(pk-np.int64(px[k-1]))
        bajo[i]=mn;alto[i]=mx;low=min(low,mn);high=max(high,mx)
        x[i,0]=p;x[i,1]=p-p0;x[i,2]=p-low;x[i,3]=high-p
        x[i,4]=min(32,i//12);x[i,5]=mx-mn;x[i,6]=min(cambio,511)
        for j,plazo in enumerate((6,24,96,240)):
            inicio=max(0,i-plazo+1);vmin=bajo[inicio:i+1].min();vmax=alto[inicio:i+1].max()
            ant=cierres[max(0,i-plazo)]
            x[i,7+4*j]=p-ant;x[i,8+4*j]=p-vmin
            x[i,9+4*j]=vmax-p;x[i,10+4*j]=(32*(p-vmin))//max(1,vmax-vmin)
    return x

@njit(cache=True)
def libros(x,base,amplitud,confirmar,variante):
    # Tres libros de inventario se vacían/llenan con distintas escalas de historia.
    qs=np.zeros(3,np.int64); minimo=np.full(3,255,np.int64)
    maximo=np.zeros(3,np.int64); activa=np.zeros(3,np.int64)
    y=np.zeros(len(x),np.int8)
    for i in range(len(x)):
        p=np.int64(x[i,0])
        for l in range(3):
            j=1+l; up=np.int64(x[i,8+4*j]);dn=np.int64(x[i,9+4*j]);r=up+dn
            paso=max(base,min(50,r//amplitud)); fuerza=np.int64(x[i,7+4*j])
            if activa[l]==0:
                # Un nuevo valle solo se arma tras una caída ya visible.
                if dn>=paso and 3*up<=2*r:
                    if qs[l]==0:minimo[l]=p
                    qs[l]=1;minimo[l]=min(minimo[l],p)
                if qs[l] and p>=minimo[l]+max(1,paso//confirmar):
                    if variante==0 or fuerza>=-paso or j==1:
                        activa[l]=1;qs[l]=0;maximo[l]=p
            else:
                maximo[l]=max(maximo[l],p)
                if maximo[l]-p>=paso and (variante!=2 or fuerza<=0):
                    activa[l]=0;qs[l]=0;minimo[l]=p
        y[i]=activa[0]*2+activa[1]*3+activa[2]*3
    return y

@njit(cache=True)
def etiquetas(px,umbral,paso=32):
    # DP de dos estados solo para etiquetas de entrenamiento; coste virtual proporcional
    # a una transición, rendimientos desde la primera ejecución posible hasta la siguiente.
    n=(len(px)+paso-1)//paso;y=np.zeros(n,np.float64); cash=long=0.
    for i in range(n-1,-1,-1):
        t=i*paso; a=min(t+1,len(px)-1); b=min(t+paso+1,len(px)-1)
        ret=np.log(float(px[b])/float(px[a])); adv=long+ret-cash
        y[i]=max(-3.,min(3.,adv/umbral))
        cash,long=max(cash,long+ret-umbral),max(cash-umbral,long+ret)
    return y

@njit(cache=True)
def por_prediccion(pred,intervalo,modo):
    y=np.zeros(len(pred),np.int8); pos=0
    for i,z in enumerate(pred):
        if z>=intervalo:pos=8
        elif z<=-intervalo:pos=0
        elif modo and abs(z)<intervalo/3:pos=4
        y[i]=pos
    return y

@njit(cache=True)
def ejecutar_obj(px,obj):
    # En cada cambio de estado se fija un número de acciones; se completa por lotes.
    n=len(px);c=10000;q=pending=prev=meta=0;tape=np.zeros(n,np.uint8)
    for t in range(n):
        p=np.int64(px[t]);c,q=llena(c,q,pending,p);pending=0; f=int(obj[t//32])
        if f!=prev:
            meta=(c+q*p)*f//(8*p);prev=f
        if q<meta:
            k=min(63,meta-q,max(0,c-5)//p)
            if k:pending=64+k
        elif q>meta:pending=128+min(63,q-meta)
        tape[t]=pending
    return tape

@njit(cache=True)
def cuenta(px,tape,tarifa=5):
    c=10000;q=anterior=n=qt=0;pico=10000;dd=0.;inv=0.;valmin=10000
    for i in range(len(px)):
        p=np.int64(px[i]);direccion=anterior>>6;k=anterior&63
        if direccion==1:
            k=min(k,max(0,c-tarifa)//p)
            if k:c-=k*p+tarifa;q+=k;n+=1;qt+=k
        elif direccion==2:
            k=min(k,q)
            if k and c+p*k>=tarifa:c+=k*p-tarifa;q-=k;n+=1;qt+=k
        assert c>=0 and q>=0
        valor=c+p*q;pico=max(pico,valor);dd=max(dd,(pico-valor)/pico)
        inv+=q*p/max(1,valor);valmin=min(valmin,valor);anterior=int(tape[i])
    return valor,n,tarifa*n,100*dd,100*inv/len(px),qt,valmin

@njit(cache=True)
def control(px,invertir):
    n=len(px);o=np.zeros(n,np.uint8);c=10000;q=ord=0
    for t in range(n):
        p=np.int64(px[t]);c,q=llena(c,q,ord,p)
        k=min(63,max(0,c-5)//p) if invertir else 0
        ord=64+k if k else 0;o[t]=ord
    return o
