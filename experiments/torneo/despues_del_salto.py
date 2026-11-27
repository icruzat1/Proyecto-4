"""Ensayo exploratorio fijo: actuar después de observar el salto y una confirmación, no adivinar su signo."""
import numpy as np
from numba import njit
from muestras import OUT,series,escribir_csv,indice_ternas,estadisticas
from seguro import sombra
from continuidad import llena

@njit(cache=True)
def actuar(px,qs,ws,od,modo):
    n=len(px); c=10000;q=orden=oper=0;evento=-1000;salto=0;origen=0;ajuste=0;fin=0;meta=0;entradas=0
    for t in range(n):
        p=np.int64(px[t]); q0=q;c,q=llena(c,q,orden,p);oper+=q0!=q
        w=c+q*p
        if t>0:
            dp=p-np.int64(px[t-1]); um=max(3,(np.int64(px[t-1])+31)//32)
            if abs(dp)>=um: evento=t;salto=dp;origen=p;ajuste=0
        if t==evento+8:
            # Continuación o giro: la dirección se conoce solo tras ocho nuevos precios.
            cont=p-origen; fuerza=max(1,abs(salto)//8)
            if modo==0 and cont*salto>0 and abs(cont)>=fuerza:
                ajuste=1 if salto>0 else -1
            elif modo==1 and cont*salto<0 and abs(cont)>=fuerza:
                ajuste=1 if cont>0 else -1
            if ajuste:
                limite=min(504,q+c//p);meta=limite if ajuste>0 else 0;fin=t+256;entradas+=1
        if ajuste and t>=fin:ajuste=0
        if ajuste: objetivo=meta
        elif q==qs[t] and w==ws[t]: orden=od[t];continue
        else:
            o=od[t];objetivo=max(0,qs[t]+((o&63) if o>>6==1 else -(o&63) if o>>6==2 else 0))
        orden=0;delta=objetivo-q
        if delta>0:
            k=min(63,delta,max(0,c-5)//p)
            if k:orden=64+k
        elif delta<0:orden=128+min(63,-delta)
    return w,oper,entradas

def evaluar():
    det=[];tot=[]
    for e in ('desarrollo','G','H'):
        for m,px in series(e):
            sh=sombra(px)
            for k,n in enumerate(('continuacion','giro')):
                w,o,a=actuar(px,*sh,k)
                det.append(dict(tanda=e,nombre=n,mercado=m['mercado'],clave=m['clave'],escala=m['escala'],sw1=sh[1][-1],
                                resultado=w,ordenes=o,ajustes=a))
        for esc in ('banda25','banda50'):
            for n in ('continuacion','giro'):
                rs=[r for r in det if r['tanda']==e and r['escala']==esc and r['nombre']==n];idx=indice_ternas([r['mercado'] for r in rs])
                a=estadisticas([r['resultado'] for r in rs],[r['sw1'] for r in rs],idx)
                tot.append(dict(tanda=e,escala=esc,regla=n,**a,gana_pct=round(100*a['victorias']/len(idx),2)))
    escribir_csv(OUT/'despues_del_salto_rondas.csv',det);escribir_csv(OUT/'despues_del_salto_resumen.csv',tot)
    for t in tot:
        if t['escala']=='banda25':print(t['tanda'],t['regla'],t['mediana_pareada'],t['gana_pct'])
if __name__=='__main__':evaluar()
