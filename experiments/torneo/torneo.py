"""Bloquea la selección y reproduce las dos tandas en los escenarios de tres rondas."""
import argparse
import json
from itertools import product
from pathlib import Path
import numpy as np
from muestras import OUT, ETAPAS_T, MERCADOS, ESCALAS, CONTROLES, series, fabrica, simular, firma, escribir_csv, indice_ternas, estadisticas
from motores import rasgos, senales, ejecutar, FAMILIA
from aprender import operar_prediccion, predice
from posicion import fondo, online
from seguro import sombra, seguro

AQUI=Path(__file__).resolve().parent
BLOQUE=OUT/'congelado.json'
def fuente_bloqueada(k):
    if k!='seguro.py': return AQUI/k
    original=AQUI/'congelacion'/k
    # Corrección contable posterior al bloqueo: vender solo si se cubre la comisión.
    # Se conserva el fuente y la huella seleccionados antes de abrir G/H.
    ant='if k: caja+=p*k-5; q-=k; ops+=1'
    correcto='if k and caja+p*k>=5: caja+=p*k-5; q-=k; ops+=1'
    assert original.read_text().replace(ant,correcto)==(AQUI/k).read_text()
    return original

def congelar():
    fs=[]
    for nombre in ('finalistas_reglas','finalistas_posicion','finalista_arbol','finalista_seguro'):
        a=json.loads((OUT/(nombre+'.json')).read_text()); fs+=a if isinstance(a,list) else [a]
    fs.sort(key=lambda a:-a['nota'])
    d=dict(principal=fs[0]['familia'],perfiles=fs,archivos={k:firma(fuente_bloqueada(k)) for k in
               ('muestras.py','motores.py','seleccion.py','aprender.py','posicion.py','seguro.py','protocolo.md')},
               manifiestos={k:firma(v/'sorteo25.csv') for k,v in ETAPAS_T.items()})
    s=json.dumps(d,indent=2)+'\n'
    if BLOQUE.exists() and BLOQUE.read_text()!=s: raise ValueError('El bloqueo previo es distinto.')
    BLOQUE.write_text(s); print('Principal:',d['principal'],firma(BLOQUE))


def cargar():
    a=json.loads(BLOQUE.read_text())
    assert all(firma(fuente_bloqueada(k))==v for k,v in a['archivos'].items())
    assert all(firma(ETAPAS_T[k]/'sorteo25.csv')==v for k,v in a['manifiestos'].items())
    return a


def trial(px,x,v,sh=None):
    n=v['familia']
    if n=='seguro': return seguro(px,*(sombra(px) if sh is None else sh),*v['config'])
    if n=='arbol':
        paso=max(4,v['h']//8); y=operar_prediccion(predice(x,v['arbol'],paso),paso,v['margen'])
    elif n in FAMILIA: y=senales(x,FAMILIA[n],v['a'],v['b'],v['c'],v['modo'])
    else: y=(fondo if n=='fondo' else online)(x,*v['config'])
    return ejecutar(px,y,v['tope'])


def medir_px(px,perfiles,controles=CONTROLES):
    x=rasgos(px); resultado={}
    for n in controles:
        d=simular(fabrica(n),px.tobytes())
        resultado[n]=d
    q,c=divmod(9995,int(px[0])); historia=q*px.astype('int64')+c
    picos=np.maximum.accumulate(np.r_[10000,historia])[1:]; dd=100*np.max((picos-historia)/picos)
    mantener=int(historia[-1])
    resultado['mantener']=dict(patrimonio=mantener,ordenes=1,comisiones=5,comprar_mantener=mantener,caida_pct=round(dd,2))
    resultado['efectivo']=dict(patrimonio=10000,ordenes=0,comisiones=0,comprar_mantener=mantener,caida_pct=0.)
    for v in perfiles:
        w,ops,dd,inv,mn,tape,ws=trial(px,x,v)
        resultado[v['familia']]=dict(patrimonio=int(w),ordenes=int(ops),comisiones=int(ops)*5,comprar_mantener=mantener,caida_pct=round(float(dd),2))
    return resultado


def tablas(etapa,filas):
    s=[]; empresas=[]; tri=[]
    for e in sorted({r['escala'] for r in filas}):
        nombres=sorted({r['nombre'] for r in filas}); d={n:[r for r in filas if r['nombre']==n and r['escala']==e] for n in nombres}
        empresas0=[r['mercado'] for r in d['SW1']]
        claves=[r['clave'] for r in d['SW1']]
        ix0=indice_ternas(empresas0); ix1=indice_ternas(empresas0,True)
        for n in nombres:
            ls=d[n]; assert [r['clave'] for r in ls]==claves
            for em in (*MERCADOS,'TODOS'):
                rs=[r for r in ls if em=='TODOS' or r['mercado']==em]; w=np.array([r['patrimonio'] for r in rs])
                v=dict(etapa=etapa,escala=e,nombre=n,mercado=em,n=len(rs),media=round(w.mean(),2),
                       mediana=float(np.median(w)),q25=float(np.percentile(w,25)),minimo=int(w.min()),maximo=int(w.max()),
                       bajo10=int((w<10000).sum()),meta15=int((w>=15000).sum()),meta23=int((w>=23000).sum()),
                       media_comisiones=round(np.mean([r['comisiones'] for r in rs]),2),
                       mediana_caida=round(np.median([r['caida_pct'] for r in rs]),2))
                (s if em=='TODOS' else empresas).append(v)
            w=np.array([r['patrimonio'] for r in ls])
            for b in ('SW1','caja_protegida','mantener','efectivo'):
                base=np.array([r['patrimonio'] for r in d[b]])
                excl=int(np.argmax(w-base))
                no_piso=set(i for i,r in enumerate(ls) if r['minimo_precio']>1)
                sin_piso=np.array([ix for ix in ix0 if all(int(i) in no_piso for i in ix)],dtype=int)
                for tag,idx in [('todas',ix0),('distintas',ix1),('sin_mayor_ventaja',ix0[~(ix0==excl).any(axis=1)]),('sin_precio_uno',sin_piso)]:
                    if len(idx)==0: continue
                    stat=estadisticas(w,base,idx); control=estadisticas(base,base,idx)
                    tri.append(dict(etapa=etapa,escala=e,nombre=n,base=b,subgrupo=tag,
                                **stat,q25_base=control['q25'],porcentaje_gana=round(100*stat['victorias']/len(idx),2),
                                clave_excluida=(claves[excl] if tag=='sin_mayor_ventaja' else '')))
    for etiqueta,rs in [('rondas',filas),('empresas',empresas),('resumen',s),('ternas',tri)]: escribir_csv(OUT/f'{etapa}_{etiqueta}.csv',rs)


def probar(etapa):
    conf=cargar(); filas=[]
    for m,px in series(etapa):
        for nombre,v in medir_px(px,conf['perfiles']).items():
            filas.append(dict(etapa=etapa,nombre=nombre,clave=m['clave'],mercado=m['mercado'],escala=m['escala'],
                           inicio=m['inicio'],fin=m['fin'],minimo_precio=int(min(px)),maximo_precio=int(max(px)),**v))
    tablas(etapa,filas)
    print(etapa,len(filas),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('paso',choices=('congelar','G','H'))
    a=p.parse_args()
    if a.paso=='congelar': congelar()
    else: probar(a.paso)
