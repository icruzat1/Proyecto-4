"""Compueba fechas, cortes causales, liquidación y contabilidad con el intérprete independiente."""
import json
import numpy as np
from muestras import ROOT,OUT,ETAPAS_T,series,leer,fabrica
from torneo import cargar,rasgos,trial
from saltos import anticipar
from puente import fichas
from reference import Account

def comprobar():
    c=cargar();cont=0;datos={}
    for em in ('AAPL','NFLX','AMD','META','TSLA'):
        v=sorted((r['inicio'][:10],r['fin'][:10],e) for e,d in ETAPAS_T.items() for r in leer(d/'sorteo25.csv') if r['mercado']==em)
        assert len(v)==15 and all(a[1]<b[0] for a,b in zip(v,v[1:]))
        datos[em]=[r[0] for r in v]
    oficiales={(r['clave'],r['escala'],r['nombre']):r for e in ('G','H') for r in leer(OUT/(e+'_rondas.csv'))}
    muestra=[par for e in ('G','H') for par in series(e)]
    for m,p in muestra:
        x=rasgos(p); z0=fichas(p,x); ant=anticipar(p)[0]
        for top in (917,5321,12450):
            a=rasgos(p[:top]); assert np.array_equal(a,x[:top]) and np.array_equal(anticipar(p[:top])[0],ant[:top])
            partial=fichas(p[:top],a)
            for k,s in enumerate(partial[2]):
                j=int(np.searchsorted(z0[2],s)); assert s==z0[2][j] and np.allclose(partial[0][k],z0[0][j])
        for perfil in c['perfiles']:
            w,n,dd,_,_,tape,val=trial(p,x,perfil); a=Account();anterior=0;peak=10000;draw=0.
            for i,pr in enumerate(p):
                pp=int(pr);a.execute(anterior,pp);ww=a.cash+pp*a.shares
                assert ww==val[i] and a.cash>=0 and a.shares>=0 and (tape[i]>>6)!=3
                peak=max(peak,ww);draw=max(draw,(peak-ww)/peak);anterior=int(tape[i])
            assert ww==w and n==a.orders and abs(dd-100*draw)<1e-7
            doc=oficiales[(m['clave'],m['escala'],perfil['familia'])]
            assert int(doc['patrimonio'])==ww and int(doc['ordenes'])==n and abs(float(doc['caida_pct'])-dd)<=0.0051
            mid=9533; t1=trial(p[:mid],x[:mid],perfil)[5]
            assert np.array_equal(t1,tape[:mid]);cont+=len(tape)
    salida=dict(ventanas_por_mercado_por_etapa=5,etapas_comprobadas=list(ETAPAS_T),fechas_disjuntas_por_mercado=True,
          controles_cartera_independiente=cont,politicas=len(c['perfiles']),causalidad_por_prefijos=True)
    (OUT/'auditoria.json').write_text(json.dumps(salida,indent=2)+'\n');print(salida)
if __name__=='__main__':comprobar()
