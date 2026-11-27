"""Desarrollo por empresas; congelación a disco antes de la apertura de J y K."""
import argparse,csv,json,hashlib
from pathlib import Path
from itertools import product
import numpy as np
from motor import *
from muestras import reserva as leer_reserva,indice_ternas,estadisticas,escribir_csv,firma
from continuidad import estado,FRIO
from sklearn.tree import DecisionTreeRegressor
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'evidence/competition/movimientos'
HERE=Path(__file__).resolve().parent
ESC=('banda25','banda50')
MER=('NFLX','AAPL','TSLA','AMD','META')
def cargar(z):
    return [(m,np.frombuffer(raw,dtype='u1')) for m,raw in leer_reserva(OUT/z) if m['escala'] in ESC]
def guardar(n,x):
    (OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def lector(n):return json.loads((OUT/n).read_text())
def arbol_fit(x,y,depth):
    tree=DecisionTreeRegressor(max_depth=depth,min_samples_leaf=max(100,len(y)//80),random_state=112).fit(x,y).tree_
    return dict(feature=tree.feature.tolist(),threshold=tree.threshold.tolist(),left=tree.children_left.tolist(),right=tree.children_right.tolist(),value=tree.value.reshape(-1).tolist())
def predict(tree,x):
    ids=np.zeros(len(x),dtype=np.int32);a={k:np.asarray(v) for k,v in tree.items()}
    while True:
        inner=np.where(a['left'][ids]>=0)[0]
        if not len(inner):break
        idx=ids[inner];ids[inner]=np.where(x[inner,a['feature'][idx]]<=a['threshold'][idx],a['left'][idx],a['right'][idx])
    return a['value'][ids]
def ref(px):
    _,w,tape,_=estado(px,FRIO)
    assert int(cuenta(px,tape)[0])==w
    assert np.array_equal(tape,ancla(px,3000,0,0))
    return int(w),tape
def puntaje(casos,w,base):
    los=[];detalle=[]
    for es in ESC:
        for sacar in ('todas',*MER):
            ix=np.asarray([i for i,(m,_) in enumerate(casos) if m['escala']==es and m['mercado']!=sacar])
            tri=indice_ternas([casos[i][0]['mercado'] for i in ix]);a=w[ix][tri].sum(axis=1);b=base[ix][tri].sum(axis=1);dif=a-b
            d=np.median(dif);q=np.percentile(a,25)-np.percentile(b,25);g=(np.mean(dif>0)+.5*np.mean(dif==0))
            los.append(.55*d+.45*q+2800*(g-.5));detalle.append((float(d),float(q),float(g)))
    return round(.5*np.mean(los)+.5*np.percentile(los,20),2),detalle[0],detalle[6]
def venc(t,z):return np.asarray([int(cuenta(p,s)[0]) for (_,p),s in zip(z,t)])
def sintesis(o,casos,base,tapes,tabla):
    ws=venc(tapes,casos);nota,b25,b50=puntaje(casos,ws,base)
    tabla.append(dict(familia=o['familia'],config=json.dumps(o['args']),valor=float(nota),
          delta25=b25[0],difq25=b25[1],gana25=b25[2],delta50=b50[0],difq50=b50[1],gana50=b50[2]))
    return float(nota),o
def funcion(o,p,x,tree=None):
    fam=o['familia'];pr=o['args']
    if fam=='corredor':return ancla(p,*pr)
    if fam=='libros':return ejecutar_obj(p,libros(x,*pr))
    if fam=='parada':return ejecutar_obj(p,por_prediccion(predict(tree,x),pr[2],pr[3]))
    raise ValueError(fam)
def dev():
    casos=cargar('D');xs=[bloques(p) for m,p in casos];base=np.asarray([ref(p)[0] for m,p in casos])
    mejores={};tabla=[]
    for fam,configs in [('corredor',product((0,1500,3000),(1,2,3,4),(3,8,16))),('libros',product((3,8,16),(2,4),(2,4),(0,1,2)))]:
        for arg in configs:
            o={'familia':fam,'args':arg};res=sintesis(o,casos,base,[funcion(o,p,x) for (_,p),x in zip(casos,xs)],tabla)
            if fam not in mejores or res[0]>mejores[fam][0]:mejores[fam]=res
    # Ventanas de arranque adicionales únicamente dentro de D; frente económico evaluado dejando
    # completamente fuera la empresa objetivo durante el aprendizaje de la señal.
    augment=[]
    for m,p in casos:
        for k in (0,4096,8192):
            seq=p[k:]; X=bloques(seq);augment.append((m['mercado'],X,seq))
    for umbral in (.045,.12):
        todos=np.concatenate([x for _,x,_ in augment]);Y=np.concatenate([etiquetas(p,umbral) for _,_,p in augment])
        grupo=np.concatenate([np.repeat(t,len(x)) for t,x,_ in augment])
        for depth in (2,4):
            preds=[None]*len(casos)
            for em in MER:
                ar=arbol_fit(todos[grupo!=em],Y[grupo!=em],depth)
                for i,((m,p),x) in enumerate(zip(casos,xs)):
                    if m['mercado']==em:preds[i]=predict(ar,x)
            for h,mid in product((.08,.22,.4),(0,1)):
                o={'familia':'parada','args':(umbral,depth,h,mid)}
                res=sintesis(o,casos,base,[ejecutar_obj(p,por_prediccion(pr,h,mid)) for (_,p),pr in zip(casos,preds)],tabla)
                if 'parada' not in mejores or res[0]>mejores['parada'][0]:mejores['parada']=res
    (umb,depth,_,_)=mejores['parada'][1]['args']
    x=np.concatenate([x for _,x,_ in augment]); y=np.concatenate([etiquetas(p,umb) for _,_,p in augment])
    model=arbol_fit(x,y,depth);guardar('arbol.json',model)
    escribir_csv(OUT/'desarrollo_candidatas.csv',tabla)
    freeze=dict(panel='D',principal=max(mejores,key=lambda f:mejores[f][0]),familias={k:v[1] for k,v in mejores.items()},
                valor_desarrollo={k:v[0] for k,v in mejores.items()},modelo=firma(OUT/'arbol.json'),motor=firma(HERE/'motor.py'),ensayo=firma(HERE/'estudio.py'),manifiesto=firma(OUT/'D/sorteo25.csv'))
    guardar('congelacion.json',freeze);print(json.dumps(freeze,ensure_ascii=False,indent=1),flush=True)
def evaluar(stage):
    F=lector('congelacion.json');ar=lector('arbol.json')
    assert F['modelo']==firma(OUT/'arbol.json') and F['motor']==firma(HERE/'motor.py') and F['ensayo']==firma(HERE/'estudio.py')
    res=[];casos=cargar(stage)
    for m,p in casos:
        x=bloques(p);_,st=ref(p); base=comun={}
        for nombre,t in [('SW1',st),('efectivo',control(p,False)),('mantener',control(p,True)),('sin_reserva',ancla(p,0,0,0))]+[(k,funcion(o,p,x,ar)) for k,o in F['familias'].items()]:
            w,n,fee,dd,expo,vol,low=cuenta(p,t)
            res.append(dict(tanda=stage,mercado=m['mercado'],clave=m['clave'],escala=m['escala'],inicio=m['inicio'],fin=m['fin'],estrategia=nombre,patrimonio=int(w),operaciones=int(n),comisiones=int(fee),caida_max_pct=round(dd,3),capital_medio_invertido_pct=round(expo,2),acciones_negociadas=int(vol),patrimonio_min=int(low),piso_uno=int(p.min()==1)))
    bm={(r['clave'],r['escala']):r['patrimonio'] for r in res if r['estrategia']=='mantener'}
    for r in res:r['comprar_y_mantener']=bm[r['clave'],r['escala']]
    escribir_csv(OUT/(stage+'_rondas.csv'),res);stats=[];emp=[]
    for es in ESC:
        grupo=[r for r in res if r['escala']==es]
        base=[r for r in grupo if r['estrategia']=='SW1'];ws=np.array([r['patrimonio'] for r in base])
        for nom in ['SW1','efectivo','mantener','sin_reserva',*F['familias']]:
            alt=[r for r in grupo if r['estrategia']==nom];w=np.array([r['patrimonio'] for r in alt]); dif=w-ws
            for mk in (*MER,'TODOS'):
                ks=[i for i,r in enumerate(alt) if mk=='TODOS' or r['mercado']==mk]
                emp.append(dict(tanda=stage,escala=es,estrategia=nom,mercado=mk,media=float(np.mean(w[ks])),mediana=float(np.median(w[ks])),bajo10000=int(sum(w[ks]<10000)),sobre15610=int(sum(w[ks]>=15610))))
            filt=np.array([r['piso_uno']==0 for r in alt])
            for name,g in [('todas',np.arange(len(w))),('sin_mejor_delta',np.delete(np.arange(len(w)),int(np.argmax(dif)))),('sin_piso_uno',np.flatnonzero(filt)),('distintas',np.arange(len(w)))]:
                I=indice_ternas([alt[i]['mercado'] for i in g],distintas=name=='distintas');st=estadisticas(w[g],ws[g],I);bs=estadisticas(ws[g],ws[g],I)
                stats.append(dict(tanda=stage,escala=es,estrategia=nom,grupo=name,ventanas=len(g),**st,gana_pct=round(100*st['victorias']/st['ternas'],2),dif_q25=float(st['q25']-bs['q25'])))
    escribir_csv(OUT/(stage+'_ternas.csv'),stats);escribir_csv(OUT/(stage+'_empresas.csv'),emp)
    print(stage,[(v['estrategia'],v['mediana_pareada'],v['gana_pct'],v['dif_q25']) for v in stats if v['escala']=='banda25' and v['grupo']=='todas'],flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('tarea',choices=('desarrollo','J','K'));a=parser.parse_args()
    if a.tarea=='desarrollo':dev()
    else:evaluar(a.tarea)
