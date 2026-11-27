"""Predicción causal del retorno entre dos precios ejecutables; validación por empresa excluida."""
from itertools import product
import json
import numpy as np
from numba import njit
from sklearn.tree import DecisionTreeRegressor

from seleccion import preparar, bases, prepararpuntos, puntuar
from muestras import OUT, MERCADOS, escribir_csv
from motores import ejecutar


def formato(tree):
    a=tree.tree_
    return dict(feat=a.feature.tolist(), umbral=np.floor(a.threshold).astype(int).tolist(),
                izq=a.children_left.tolist(), der=a.children_right.tolist(),
                valor=np.rint(a.value[:,0,0]).astype(int).tolist())


@njit(cache=True)
def pronostico(x, feat, umbral, izq, der, valores, paso):
    resultado=np.zeros(len(x),np.int32)
    for t in range(0,len(x),paso):
        i=0
        while izq[i]>=0:
            i=izq[i] if x[t,feat[i]]<=umbral[i] else der[i]
        resultado[t]=valores[i]
    return resultado


def predice(x,arbol,paso):
    return pronostico(x,*(np.array(arbol[k],dtype=np.int32) for k in ('feat','umbral','izq','der','valor')),paso)


@njit(cache=True)
def operar_prediccion(pred,paso,margen):
    y=np.full(len(pred),-1,np.int8)
    for t in range(0,len(y),paso):
        if pred[t]>=margen: y[t]=8
        elif pred[t]<=-margen: y[t]=0
    return y


def muestras_horizonte(x,p,h):
    xx=[]; yy=[]; id_muestra=[]
    for i,(f,z) in enumerate(zip(x,p)):
        # Señal en t, compra en t+1, venta en t+h+1. El futuro solo forma etiquetas.
        ts=np.arange(0,len(z)-h-1,max(4,h//8))
        compra=z[ts+1].astype(float); venta=z[ts+h+1].astype(float)
        y=np.clip(10000*(venta-compra)/np.maximum(16,compra),-1800,1800)
        xx.append(f[ts]); yy.append(y); id_muestra.append(np.full(len(ts),i))
    return np.concatenate(xx),np.concatenate(yy),np.concatenate(id_muestra)


def armar(x,y,prof):
    ar=DecisionTreeRegressor(max_depth=prof,min_samples_leaf=max(30,int(.025*len(y))),random_state=27)
    ar.fit(x,y)
    return formato(ar)


def ajustar():
    m,p,x=preparar('desarrollo')
    referencia=bases(m,p); info=prepararpuntos(m,referencia)
    empresas=np.array([v['mercado'] for v in m])
    tabla=[]; arboles={}
    for h in (16,64,256,1024):
        xx,yy,ind=muestras_horizonte(x,p,h); paso=max(4,h//8)
        for prof in (2,3,4):
            pred=[None]*len(p)
            for fuera in MERCADOS:
                entrenamiento=empresas[ind]!=fuera
                ar=armar(xx[entrenamiento],yy[entrenamiento],prof)
                for i in np.where(empresas==fuera)[0]: pred[i]=predice(x[i],ar,paso)
            arboles[h,prof]=armar(xx,yy,prof)
            for margen,tope in product((8,25,75,150),(63,504)):
                w=np.array([ejecutar(z,operar_prediccion(pr,paso,margen),tope)[0] for z,pr in zip(p,pred)])
                nota,d,q,win,d50,q50,win50=puntuar(w,info)
                tabla.append(dict(familia='arbol',h=h,prof=prof,margen=margen,tope=tope,nota=round(nota,4),
                                  delta25=d,q25=q,win25=round(win,4),delta50=d50,q50=q50,win50=round(win50,4)))
    tabla.sort(key=lambda a:-a['nota']); escribir_csv(OUT/'ajuste_arbol.csv',tabla)
    sel=tabla[0].copy(); sel['arbol']=arboles[sel['h'],sel['prof']]
    (OUT/'finalista_arbol.json').write_text(json.dumps(sel,indent=2)+'\n')
    print({k:v for k,v in sel.items() if k!='arbol'})


if __name__=='__main__': ajustar()
