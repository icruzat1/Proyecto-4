"""Selección en históricos hasta enero de 2023 y evaluación emparejada en dos tandas."""
import argparse
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
from sklearn.tree import DecisionTreeRegressor

from cartera_ociosa import RAIZ, FRIO, estado, cuenta, cartera_fraccionaria, contexto, politica, ejemplos
from funciones import ESCALAS, MERCADOS, escribir_csv, indice_ternas, estadisticas, validar_cuenta
from datos_reserva import reserva

CARPETA = Path(__file__).resolve().parent
SALIDA = RAIZ/'evidence/competition/caja_disponible'
ANTERIOR = SALIDA.parent/'episodios'
VACIO = np.array([[-1, 0, -1, -1, 0]],np.int64)
PLAZOS = (512,2048)
GRUPOS = ('suelo','adicional','votos','espera')


def leer(ruta):
    with ruta.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def firmas():
    archivos = [CARPETA/'cartera_ociosa.py',CARPETA/'evaluacion_caja.py',CARPETA/'protocolo.md',
                ANTERIOR/'desarrollo_movil.npz', ANTERIOR/'desarrollo_movil.csv']
    return {p.name:huella(p) for p in archivos}


def preparar(meta, precios):
    _, patrimonio, cinta, cartera = estado(precios,FRIO)
    acciones, rasgos = contexto(precios,cartera,cinta)
    return dict(meta=meta, p=precios, patrimonio=patrimonio, cinta=cinta, cartera=cartera,
                acciones=acciones, rasgos=rasgos)


def formacion():
    datos=[]
    with np.load(ANTERIOR/'desarrollo_movil.npz',allow_pickle=False) as z:
        for meta in leer(ANTERIOR/'desarrollo_movil.csv'):
            assert '2022-01-01'<=meta['inicio'][:10]<=meta['fin'][:10]<='2023-01-18'
            for escala,p in zip(ESCALAS,z[meta['clave']]):
                datos.append(preparar(dict(meta,escala=escala),p))
    return datos


def entrenar(datos, plazo, fuera=''):
    xs, ys, pesos = [], [], []
    grupos = {}
    for d in datos:
        meta = d['meta']
        if meta['mercado']!=fuera:
            k=(meta['mercado'],meta['escala']);grupos[k]=grupos.get(k,0)+1
    for d in datos:
        m = d['meta']
        if m['mercado']==fuera:
            continue
        x,y = ejemplos(d['p'],d['acciones'],d['rasgos'],plazo)
        if len(y):
            xs.append(x); ys.append(y)
            pesos.append(np.full(len(y),1/(grupos[m['mercado'],m['escala']]*len(y))))
    reg=DecisionTreeRegressor(max_depth=3,min_samples_leaf=.035,min_weight_fraction_leaf=.035,random_state=324)
    reg.fit(np.vstack(xs),np.concatenate(ys),sample_weight=np.concatenate(pesos))
    a=reg.tree_
    return np.column_stack((a.feature,np.floor(a.threshold),a.children_left,a.children_right,
                            np.rint(a.value[:,0,0]))).astype(np.int64)


def opciones():
    for g,fr in product((0,1),(4,8,12)):
        yield (g,fr,0,0)
    for f,um in product((4,8),(8,16,24)):
        yield (2,f,um,0)
    for f,um,h in product((4,8,12),(0,40),PLAZOS):
        yield (3,f,um,h)


def ordenes(d,cfg,arbol=VACIO):
    return politica(d['p'],d['cartera'],d['cinta'],d['acciones'],d['rasgos'],*cfg,arbol)


def puntaje(datos, finales):
    diferencias = np.asarray(finales)-[d['patrimonio'] for d in datos]
    mercados=np.array([d['meta']['mercado'] for d in datos]);escalas=np.array([d['meta']['escala'] for d in datos])
    signos=np.array([int(d['p'][-1])>=int(d['p'][0]) for d in datos])
    grupos=[]
    for m,s in product(MERCADOS,ESCALAS):
        mask=(mercados==m)&(escalas==s)
        por_signo=[]
        for signo in (True,False):
            g=diferencias[mask&(signos==signo)]
            if len(g)>=2:
                por_signo.append(.75*np.median(g)+.25*np.percentile(g,25))
        grupos.append(float(np.mean(por_signo)))
    return float(.70*np.mean(grupos)+.30*np.percentile(grupos,20))


def seleccionar():
    datos=formacion()
    modelos={(h,e):entrenar(datos,h,e) for h,e in product(PLAZOS,('',*MERCADOS))}
    tabla=[]
    for cfg in opciones():
        modo,fr,um,h=cfg
        finales=[]
        for d in datos:
            tree=modelos[h,d['meta']['mercado']] if modo==3 else VACIO
            finales.append(cuenta(d['p'],ordenes(d,cfg,tree))[0])
        tabla.append(dict(familia=GRUPOS[modo],modo=modo,fraccion=fr,umbral=um,plazo=h,
                          puntaje=round(puntaje(datos,finales),4),media=float(np.mean(finales))))
    ganadores={g:max((x for x in tabla if x['familia']==g),key=lambda x:x['puntaje']) for g in GRUPOS}
    principal=max(ganadores,key=lambda g:ganadores[g]['puntaje'])
    fijo=dict(principal=principal,politicas=ganadores,arboles={str(h):modelos[h,''].tolist() for h in PLAZOS},
              criterios='Empresas, escalas y signo del retorno equilibrados. 75 % mediana y 25 % cuartil inferior por grupo. 70 % media y 30 % percentil 20 entre grupos.',
              numero_ventanas=len(datos)//2,huellas=firmas())
    escribir_csv(SALIDA/'formacion.csv',tabla)
    (SALIDA/'congelado.json').write_text(json.dumps(fijo,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(principal,[(k,v['fraccion'],v['umbral'],v['plazo'],v['puntaje']) for k,v in ganadores.items()],flush=True)


def estrategias(d,fijo):
    yield 'SW1',d['cinta']
    yield 'mitad',cartera_fraccionaria(d['p'],False)
    assert np.array_equal(ordenes(d,(0,0,0,0)),d['cinta'])
    for nombre,r in fijo['politicas'].items():
        cfg=tuple(r[c] for c in ('modo','fraccion','umbral','plazo'))
        tree=np.asarray(fijo['arboles'][str(r['plazo'])],np.int64) if r['modo']==3 else VACIO
        yield nombre,ordenes(d,cfg,tree)


def detalle(d,n,tape):
    m=d['meta']; p=d['p']; w,ops,fee,dd,ex,vol,_=cuenta(p,tape)
    mantener=9995+(9995//int(p[0]))*(int(p[-1])-int(p[0]))
    return dict(mercado=m['mercado'],escala=m['escala'],clave=m['clave'],inicio=m['inicio'],fin=m['fin'],
                regla=n,patrimonio=int(w),operaciones=int(ops),comisiones=int(fee),caida_pct=round(dd,3),
                exposicion_pct=round(ex,2),acciones_negociadas=int(vol),mantener=mantener,toca_uno=int(min(p)==1))


def resultados(z, filas):
    empresas,ternas=[],[]
    for s in dict.fromkeys(x['escala'] for x in filas):
        for n in dict.fromkeys(x['regla'] for x in filas):
            a=[x for x in filas if x['escala']==s and x['regla']==n]
            w=np.array([v['patrimonio'] for v in a]); mercados=np.array([v['mercado'] for v in a])
            assert len(a)==25 and all(sum(mercados==m)==5 for m in MERCADOS)
            for e in ('TODOS',*MERCADOS):
                idx=np.ones(len(a),bool) if e=='TODOS' else mercados==e
                xx=w[idx];qs=[a[i] for i in np.flatnonzero(idx)]
                empresas.append(dict(tanda=z,escala=s,regla=n,mercado=e,ventanas=len(xx),media=round(np.mean(xx),2),
                                     mediana=float(np.median(xx)),bajo10000=int(sum(xx<10000)),sobre15610=int(sum(xx>=15610)),
                                     sobre23000=int(sum(xx>=23000)),comision_media=round(np.mean([r['comisiones'] for r in qs]),2)))
            for rival in ('SW1','mitad'):
                b=[x for x in filas if x['escala']==s and x['regla']==rival]
                assert [x['clave'] for x in a]==[x['clave'] for x in b]
                wb=np.array([v['patrimonio'] for v in b]); dif=w-wb; ids=np.arange(len(a))
                conjuntos={'todas':ids,'sin_mejor':np.delete(ids,np.argmax(dif)),
                           'sin_precio_uno':np.array([i for i in ids if not a[i]['toca_uno']]),'tres_empresas':ids}
                for filtro,j in conjuntos.items():
                    if len(j)<3:continue
                    ind=indice_ternas(mercados[j],distintas=filtro=='tres_empresas')
                    res=estadisticas(w[j],wb[j],ind)
                    base_q=np.percentile(wb[j][ind].sum(axis=1),25)
                    ternas.append(dict(tanda=z,escala=s,regla=n,contra=rival,filtro=filtro,ventanas=len(j),**res,
                                       gana_pct=round(100*res['victorias']/res['ternas'],2),dif_q25=res['q25']-base_q))
    escribir_csv(SALIDA/(z+'_rondas.csv'),filas);escribir_csv(SALIDA/(z+'_empresas.csv'),empresas)
    escribir_csv(SALIDA/(z+'_ternas.csv'),ternas)
    return ternas


def cargar():
    fijo=json.loads((SALIDA/'congelado.json').read_text())
    assert fijo['huellas']==firmas()
    return fijo


def evaluar(z):
    fijo=cargar();filas=[];vistos=set();pasos=0
    for m,raw in reserva(SALIDA/z):
        if m['escala'] not in ESCALAS: continue
        d=preparar(m,np.frombuffer(raw,np.uint8)); control=m['mercado'] not in vistos
        prefijos=[983,6399,16001] if control else []
        cortes={k:dict(estrategias(preparar(m,d['p'][:k]),fijo)) for k in prefijos}
        for n,tape in estrategias(d,fijo):
            filas.append(detalle(d,n,tape))
            if control:
                pasos+=validar_cuenta(d['p'],tape)
                for k in prefijos:assert np.array_equal(tape[:k],cortes[k][n])
        if control:vistos.add(m['mercado'])
    rs=resultados(z,filas)
    print(z,'pasos verificados',pasos,[(r['regla'],r['mediana_pareada'],r['gana_pct'],r['dif_q25'])
          for r in rs if r['contra']=='SW1' and r['filtro']=='todas' and r['escala']=='banda25'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('etapa',choices=('formacion','R','S'));etapa=p.parse_args().etapa
    if etapa=='formacion':seleccionar()
    else:evaluar(etapa)
