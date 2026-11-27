"""Asignación por recorrido y decisión única al observar 1.950 precios."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from numba import njit
from funciones import OUT,HIST,ESCALAS,MERCADOS,FRIO,estado,llena,orden_hacia,ventanas,cuenta,validar_cuenta,escribir_csv,indice_ternas,estadisticas,cartera_fraccionaria

from efecto import mitad_directa
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.episodios.evaluar import puntuar
HERE=Path(__file__).resolve().parent
T_CORTE=1950
NOMBRES=("SW1","mitad_previa","mitad_directa","mitad_pasiva","seguir","contraria","eleccion_temprana")
FEATURES=("retorno_inicio_por_mil","rango_por_mil","ubicacion_en_rango","eficiencia","ventaja_previa","caida_desde_maximo")
CODIGO=("asignacion.py","desarrollo_movil.py","efecto.py","funciones.py","protocolo_asignacion.md")

def token(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def fuentes():
    return {p:token(HERE/p) for p in CODIGO}

@njit(cache=True)
def inclinacion(precios, sentido):
    """La posición deseada se decide con 12 variaciones de cierre ya observadas."""
    cierres=np.zeros(13,np.int64)
    bloques=0
    exposicion=8
    caja=10000
    q=orden=objetivo=0
    cinta=np.zeros(len(precios),np.uint8)
    for t in range(len(precios)):
        p=np.int64(precios[t])
        caja,q=llena(caja,q,orden,p)
        cambio_estado=False
        if t%128==0:
            cierres[bloques%13]=p
            if bloques>=12:
                origen=cierres[(bloques-12)%13]
                recorrido=0
                for j in range(bloques-11,bloques+1):
                    recorrido+=abs(cierres[j%13]-cierres[(j-1)%13])
                delta=p-origen
                nueva=exposicion
                if 2*abs(delta)>recorrido:
                    nueva=8+sentido*(4 if delta>0 else -4)
                elif 4*abs(delta)<=recorrido:
                    nueva=8
                cambio_estado=nueva!=exposicion
                exposicion=nueva
            bloques+=1
        w=caja+q*p
        if t==0 or cambio_estado or abs(16*q*p-exposicion*w)>w:
            objetivo=(exposicion*w)//(16*p)
        orden=orden_hacia(caja,q,objetivo,p)
        cinta[t]=orden
    return cinta

@njit(cache=True)
def cambiar(precios,base,aplicar):
    if not aplicar:return base.copy()
    cinta=base.copy()
    caja=10000
    q=pendiente=meta=0
    for t in range(len(precios)):
        p=np.int64(precios[t])
        caja,q=llena(caja,q,pendiente,p)
        if t<T_CORTE:
            pendiente=np.int64(base[t])
        else:
            w=caja+p*q
            if t==T_CORTE or abs(16*q*p-8*w)>w:
                meta=w//(2*p)
            pendiente=orden_hacia(caja,q,meta,p)
            cinta[t]=pendiente
    return cinta

def rasgos(p,base):
    q=p[:T_CORTE+1].astype(np.int64)
    assert len(q)==T_CORTE+1
    p0=q[0];cierre=q[-1];amplitud=max(1,int(np.ptp(q)))
    muestra=np.r_[q[::64],cierre]
    recorrido=max(1,int(np.sum(abs(np.diff(muestra)))))
    s0=cuenta(q,base[:len(q)])[0]
    s1=cuenta(q,mitad_directa(q))[0]
    return np.array([(cierre-p0)*1000//p0,amplitud*1000//p0,(cierre-q.min())*100//amplitud,
                     (cierre-p0)*100//recorrido,s1-s0,(q.max()-cierre)*1000//p0],dtype=np.int64)

def decide(modelo,x):
    if modelo["caso"]!="umbral":return modelo["caso"]=="siempre"
    return bool((x[modelo["rasgo"]]>=modelo["umbral"])==modelo["arriba"])

def entrenamiento():
    with (OUT/'desarrollo_movil.csv').open() as f:filas=list(csv.DictReader(f))
    datos=[]
    with np.load(OUT/'desarrollo_movil.npz',allow_pickle=False) as z:
        for m in filas:
            assert m['fin'][:10]<='2023-01-18'
            for esc,p in zip(ESCALAS,z[m['clave']]):
                _,sw,base,_=estado(p,FRIO)
                fin=cuenta(p,cambiar(p,base,True))[0]
                datos.append((m['mercado'],esc,rasgos(p,base),fin-sw))
    return datos

def ajustar(datos):
    X=np.stack([r[2] for r in datos]);y=np.clip(np.array([r[3] for r in datos]),-5000,5000)
    emp=np.array([r[0] for r in datos]);es=np.array([r[1] for r in datos])
    grupos=[(emp==e)&(es==s) for e in sorted(set(emp)) for s in ESCALAS]
    def nota(mask):
        valores=np.where(mask,y,0)
        puntos=[valores[g].mean() for g in grupos]
        return .5*np.mean(puntos)+.5*np.percentile(puntos,20)
    opciones=[(0.,{"caso":"nunca"}),(nota(np.ones(len(y),bool)),{"caso":"siempre"})]
    for k in range(X.shape[1]):
        for corte in np.unique(np.quantile(X[:,k],[.2,.35,.5,.65,.8]).astype(int)):
            altos=X[:,k]>=corte
            if min(sum(altos),sum(~altos))<12 or min(len(set(emp[altos])),len(set(emp[~altos])))<3:continue
            for pos in (True,False):
                obj={"caso":"umbral","rasgo":k,"nombre_rasgo":FEATURES[k],"umbral":int(corte),"arriba":pos}
                opciones.append((nota(altos==pos),obj))
    return max(opciones,key=lambda j:j[0])[1]

def cinta_regla(n,p,base,modelo):
    if n=="SW1":return base
    if n=="mitad_previa":return cartera_fraccionaria(p,False)
    if n=="mitad_directa":return mitad_directa(p)
    if n=="mitad_pasiva":return mitad_directa(p,False)
    if n=="eleccion_temprana":
        activa=len(p)>T_CORTE and decide(modelo,rasgos(p,base))
        return cambiar(p,base,activa)
    return inclinacion(p,1 if n=="seguir" else -1)

def seleccionar():
    datos=entrenamiento()
    modelos={e:ajustar([r for r in datos if r[0]!=e]) for e in MERCADOS}
    modelo=ajustar(datos);filas=[];resultados={n:[] for n in NOMBRES}
    for m,p in ventanas("D"):
        _,w,base,_=estado(p,FRIO);filas.append((m,p,w))
        for n in NOMBRES:resultados[n].append(int(cuenta(p,cinta_regla(n,p,base,modelos[m['mercado']]))[0]))
    notas={n:round(puntuar(filas,v),2) for n,v in resultados.items()}
    elegibles=["mitad_directa","seguir","contraria","eleccion_temprana"]
    conf=dict(regla=max(elegibles,key=notas.get),modelo=modelo,por_empresa_excluida=modelos,notas=notas,
              codigo=fuentes(),datos=token(OUT/'desarrollo_movil.npz'),numero_ventanas=len(datos)//2)
    (OUT/'asignacion_congelada.json').write_text(json.dumps(conf,indent=2)+'\n')
    print(conf['regla'],modelo,notas,flush=True)

def resumir(a,b,j,distintas=False):
    i=indice_ternas([a[k]['mercado'] for k in j],distintas=distintas)
    assert len(i)
    w=np.array([a[k]['patrimonio'] for k in j]);v=np.array([b[k]['patrimonio'] for k in j])
    st=estadisticas(w,v,i);sb=estadisticas(v,v,i)
    return dict(ventanas=len(j),**st,gana_pct=round(100*st['victorias']/len(i),2),dif_q25=st['q25']-sb['q25'])

def evaluar(z):
    conf=json.loads((OUT/'asignacion_congelada.json').read_text())
    assert conf['codigo']==fuentes() and conf['datos']==token(OUT/'desarrollo_movil.npz')
    Rs=[];stats=[];emps=[];verificadas=set();checks=0
    for m,p in ventanas(z):
        _,sw,base,_=estado(p,FRIO)
        control=m['escala']=='banda25' and m['mercado'] not in verificadas
        mantener=9995+(9995//int(p[0]))*(int(p[-1])-int(p[0]))
        for n in NOMBRES:
            cinta=cinta_regla(n,p,base,conf['modelo'])
            w,no,fee,dd,exp,vol,_=cuenta(p,cinta)
            Rs.append(dict(tanda=z,mercado=m['mercado'],escala=m['escala'],clave=m['clave'],inicio=m['inicio'],fin=m['fin'],
                       regla=n,patrimonio=int(w),operaciones=int(no),comisiones=int(fee),caida_pct=round(dd,3),exposicion_pct=round(exp,2),
                       acciones_negociadas=int(vol),toca_uno=int(min(p)==1),mantener=int(mantener)))
            if control:
                checks+=validar_cuenta(p,cinta)
                for fin in (1949,1951,9837):
                    pref=p[:fin];pv=base[:fin];assert np.array_equal(cinta[:fin],cinta_regla(n,pref,pv,conf['modelo']))
        if control:verificadas.add(m['mercado'])
    escribir_csv(OUT/('asignacion_'+z+'_rondas.csv'),Rs)
    for s in ESCALAS:
        for n in NOMBRES:
            a=[r for r in Rs if r['escala']==s and r['regla']==n]
            b=[r for r in Rs if r['escala']==s and r['regla']=='SW1']
            assert len(a)==25 and [r['clave'] for r in a]==[r['clave'] for r in b]
            d=[r['patrimonio']-v['patrimonio'] for r,v in zip(a,b)]
            for em in [*MERCADOS,'TODOS']:
                xx=[r for r in a if em=='TODOS' or r['mercado']==em]
                w=np.array([r['patrimonio'] for r in xx])
                emps.append(dict(tanda=z,escala=s,regla=n,mercado=em,ventanas=len(w),media=round(w.mean(),2),
                            mediana=float(np.median(w)),bajo10000=int(sum(w<10000)),sobre15610=int(sum(w>=15610)),sobre23000=int(sum(w>=23000))))
            todos=np.arange(25)
            for tag,j in [('todas',todos),('sin_mejor',np.delete(todos,np.argmax(d))),
                          ('sin_piso',np.flatnonzero([not r['toca_uno'] for r in a])),('tres_empresas',todos)]:
                stats.append(dict(tanda=z,escala=s,regla=n,filtro=tag,**resumir(a,b,j,tag=='tres_empresas')))
    escribir_csv(OUT/('asignacion_'+z+'_empresas.csv'),emps)
    escribir_csv(OUT/('asignacion_'+z+'_ternas.csv'),stats)
    print(z,checks,[(r['regla'],r['mediana_pareada'],r['gana_pct'],r['dif_q25']) for r in stats if r['escala']=='banda25' and r['filtro']=='todas'],flush=True)
if __name__=='__main__':
    pa=argparse.ArgumentParser();pa.add_argument('etapa',choices=('desarrollo','P','Q'));z=pa.parse_args().etapa
    if z=='desarrollo':seleccionar()
    else:evaluar(z)
