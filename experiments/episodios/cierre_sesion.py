"""Primera y última media hora. El reloj real es un instrumento diagnóstico."""
import argparse
from itertools import product
from pathlib import Path
import numpy as np
from numba import njit
from funciones import OUT,FRIO,estado,llena,cuenta,orden_hacia,escribir_csv,indice_ternas,estadisticas,validar_cuenta
from escalas import crudas
from saltos import anticipar

@njit(cache=True)
def senal_precios(p):
    marcas,_=anticipar(p)
    y=np.zeros(len(p),np.int8)
    ultima=-1000
    for t in range(1,len(p)):
        if marcas[t] and not marcas[t-1] and t-ultima>=300:
            ultima=t
            # La promesa se forma 15 precios antes de la apertura estimada.
            apertura=t+15
            if apertura+358>=len(p):continue
            dir=np.sign(np.int64(p[apertura+29])-np.int64(p[apertura-1]))
            y[apertura+358:min(len(p),apertura+388)]=dir
    return y


def con_horario(reloj):
    dias=np.array(reloj.date); minutos=np.asarray(reloj.hour*60+reloj.minute)
    grupos=np.split(np.arange(len(dias)),np.flatnonzero(dias[1:]!=dias[:-1])+1)
    casos=[]
    for g in grupos:
        i=int(g[0])
        if i<1:continue
        tabla={minutos[k]:int(k) for k in g}
        if not all(k in tabla for k in (570,599,928,929,958,959)):continue
        if tabla[570]!=i or tabla[929]!=tabla[928]+1 or tabla[959]!=tabla[958]+1:continue
        casos.append((i-1,tabla[599],tabla[928],tabla[958]))
    return casos

@njit(cache=True)
def libro(p,y,base,cart,usar_base):
    c=10000;q=pend=ajuste=prev=0
    cinta=np.zeros(len(p),np.uint8)
    for t in range(len(p)):
        precio=np.int64(p[t]);c,q=llena(c,q,pend,precio)
        sig=int(y[t]);qbase=np.int64(cart[t,1]) if usar_base else 0
        orden=np.int64(base[t]) if usar_base else 0
        if not sig:ajuste=0
        elif sig!=prev:
            caja_elegible=min(3000,c) if usar_base else c
            ajuste=min(63,max(0,caja_elegible-5)//precio) if sig>0 else -min(63,qbase)
        if not ajuste and q==qbase:
            pend=orden
        else:
            lado=orden>>6
            objetivo=qbase+(orden&63 if lado==1 else -(orden&63) if lado==2 else 0)
            pend=orden_hacia(c,q,max(0,objetivo+ajuste),precio)
        cinta[t]=pend;prev=sig
    return cinta


def medir(rutas):
    por_ronda=[];dias=[];audit=set()
    for z,m,raw,ref,reloj in crudas(rutas,con_reloj=True,paneles={e:OUT/e for e in ('P','Q')}):
        casos=con_horario(reloj)
        for es,mul in [('banda25',508),('banda50',254)]:
            p=np.clip(np.rint(128+mul*(raw/ref-1)),1,255).astype(np.uint8)
            _,sw,base,car=estado(p,FRIO)
            yreal=np.zeros(len(p),np.int8)
            for v,k,ent,sal in casos:
                signo=int(np.sign(int(p[k])-int(p[v])))
                yreal[ent:sal]=signo
                if es=='banda25':
                    dias.append(dict(tanda=z,mercado=m['mercado'],clave=m['clave'],dia=str(reloj[ent].date()),
                        inicio_usd=float(raw[k]/raw[v]-1),fin_usd=float(raw[sal+1]/raw[ent+1]-1),
                        inicio_byte=int(p[k])-int(p[v]),fin_byte=int(p[sal+1])-int(p[ent+1])))
            fallo=(z,m['mercado']) not in audit and es=='banda25'
            estim=senal_precios(p)
            for reloj_n,y in [('por_precios',estim),('hora_real',yreal)]:
                for modo in (True,False):
                    o=libro(p,y,base,car,modo);w,no,fee,dd,*_=cuenta(p,o)
                    por_ronda.append(dict(tanda=z,clave=m['clave'],mercado=m['mercado'],escala=es,reloj=reloj_n,cartera='sobre_SW1' if modo else 'solo_cierre',
                                      patrimonio=int(w),SW1=int(sw),operaciones=int(no),comisiones=int(fee),caida_pct=round(dd,3),
                                      minutos_signal=int(np.count_nonzero(y))))
                    if fallo and reloj_n=='por_precios':
                        validar_cuenta(p,o)
                        for top in (1254,6729,16481):
                            pred=senal_precios(p[:top]);assert np.array_equal(pred,y[:top])
                            assert np.array_equal(libro(p[:top],pred,base[:top],car[:top],modo),o[:top])
            if fallo:audit.add((z,m['mercado']))
    escribir_csv(OUT/'cierre_dias.csv',dias);escribir_csv(OUT/'cierre_rondas.csv',por_ronda)
    stats=[];rs=[]
    for z,es,clock,car in product(('P','Q'),('banda25','banda50'),('por_precios','hora_real'),('sobre_SW1','solo_cierre')):
        d=[r for r in por_ronda if (r['tanda'],r['escala'],r['reloj'],r['cartera'])==(z,es,clock,car)]
        I=indice_ternas([r['mercado'] for r in d]);w=[r['patrimonio'] for r in d];b=[r['SW1'] for r in d]
        st=estadisticas(w,b,I);bs=estadisticas(b,b,I)
        stats.append(dict(tanda=z,escala=es,reloj=clock,cartera=car,media=float(np.mean(w)),dif_q25=st['q25']-bs['q25'],mediana_pareada=st['mediana_pareada'],gana_pct=round(100*st['victorias']/len(I),2)))
    for z in ('P','Q'):
        d=[r for r in dias if r['tanda']==z];x=np.array([r['inicio_usd'] for r in d]);y=np.array([r['fin_usd'] for r in d])
        xx=np.array([r['inicio_byte'] for r in d]);yy=np.array([r['fin_byte'] for r in d]);var=(xx!=0)&(yy!=0)
        rs.append(dict(tanda=z,dias=len(d),correlacion_usd=float(np.corrcoef(x,y)[0,1]),bytes_con_direccion=int(sum(var)),
                       coincide_pct=round(100*float(np.mean(np.sign(xx[var])==np.sign(yy[var]))),2)))
    escribir_csv(OUT/'cierre_resumen.csv',stats);escribir_csv(OUT/'cierre_asociacion.csv',rs)
    print(rs,[(r['tanda'],r['reloj'],r['mediana_pareada']) for r in stats if r['escala']=='banda25' and r['cartera']=='sobre_SW1'],flush=True)
if __name__=='__main__':
    par=argparse.ArgumentParser()
    for key in ('panel','amd','meta','tesla'):par.add_argument('--'+key,type=Path,required=True)
    medir(vars(par.parse_args()))
