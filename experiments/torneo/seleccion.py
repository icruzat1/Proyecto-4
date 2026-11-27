"""Elige por el puntaje de tres rondas en el período de desarrollo."""
import json
import numpy as np

from muestras import OUT, ETAPAS_T, ESCALAS, CONTROLES, series, fabrica, simular, escribir_csv, firma, indice_ternas, estadisticas
from motores import rasgos, senales, ejecutar, perfiles, FAMILIA


def preparar(etapa):
    arr=series(etapa)
    m=[r[0] for r in arr]
    p=[r[1] for r in arr]
    x=[rasgos(v) for v in p]
    return m,p,x


def bases(m,p):
    return {n:np.asarray([simular(fabrica(n),v.tobytes())['patrimonio'] for v in p]) for n in CONTROLES}


def grupos(m):
    return [np.asarray([i for i,v in enumerate(m) if v['escala']==e and v['mercado']!=fuera])
            for e in ESCALAS for fuera in ('ninguno','NFLX','AAPL','TSLA','AMD','META')]


def prepararpuntos(m,b):
    sel=grupos(m); info=[]
    for ids in sel:
        terna=indice_ternas([m[i]['mercado'] for i in ids])
        g=ids[terna]
        controles=[b[n][g].sum(axis=1) for n in ('SW1','caja_protegida')]
        info.append((g,controles))
    return info


def puntuar(w,info):
    valores=[]; detalle=[]
    for g,controles in info:
        s=w[g].sum(axis=1)
        ref=[]
        for b in controles:
            dif=s-b
            d=float(np.median(dif))
            q=float(np.percentile(s,25)-np.percentile(b,25))
            win=float(np.mean(dif>0)+0.5*np.mean(dif==0))
            # Diferencia mediana, cuartil bajo absoluto y frecuencia emparejada.
            ref.append(.5*d+.5*q+6000*(win-.5))
            detalle.append((d,q,win))
        valores.append(np.mean(ref))
    return (.5*np.mean(valores)+.5*np.percentile(valores,20),
            *detalle[0], *detalle[12])


def medir_reglas(m,p,x,b):
    info=prepararpuntos(m,b)
    tabla=[]
    for f,a,d,c,modo,tope in perfiles():
        ws=np.array([ejecutar(pr,senales(xx,FAMILIA[f],a,d,c,modo),tope)[0] for pr,xx in zip(p,x)])
        nota,delta,q,win,delta50,q50,win50=puntuar(ws,info)
        tabla.append(dict(familia=f,a=a,b=d,c=c,modo=modo,tope=tope,nota=round(nota,4),delta25=delta,q25=q,
                          win25=round(win,4),delta50=delta50,q50=q50,win50=round(win50,4)))
    tabla.sort(key=lambda r:-r['nota'])
    escribir_csv(OUT/'ajuste_reglas.csv',tabla)
    mejores=[]
    for f in FAMILIA:
        mejores.append(next(r for r in tabla if r['familia']==f))
    return sorted(mejores,key=lambda r:-r['nota'])


if __name__=='__main__':
    m,p,x=preparar('desarrollo'); b=bases(m,p)
    res=medir_reglas(m,p,x,b)
    (OUT/'finalistas_reglas.json').write_text(json.dumps(res,indent=2)+'\n')
    print(res)
