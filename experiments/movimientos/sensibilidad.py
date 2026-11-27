"""Comparaciones auxiliares de escala con el modelo y controles ya fijados."""
from estudio import OUT,lector,funcion,bloques,ref,cuenta,escribir_csv,indice_ternas,estadisticas,MER
from escalas import crudas
from itertools import product
import argparse,numpy as np
from pathlib import Path

def medir(rutas):
    F=lector('congelacion.json');model=lector('arbol.json');rows=[];sums=[]
    for e,m,raw,prev in crudas(rutas,paneles={z:OUT/z for z in ('J','K')}):
        for p0,g in product((112,165,212),('banda25','banda50','proporcional')):
            factor={'banda25':508/prev,'banda50':254/prev,'proporcional':p0/raw[0]}[g]
            p=np.clip(np.rint(p0+factor*(raw-raw[0])),1,255).astype(np.uint8)
            assert p[0]==p0
            x=bloques(p);base,_=ref(p)
            for nom in ['corredor',F['principal']]:
                nt=funcion(F['familias'][nom],p,x,model);w=int(cuenta(p,nt)[0])
                rows.append(dict(tanda=e,clave=m['clave'],mercado=m['mercado'],apertura=p0,escala=g,modelo=nom,
                                 patrimonio=w,SW1=base,minimo=int(p.min()),maximo=int(p.max())))
    for e,p0,g,k in product(('J','K'),(112,165,212),('banda25','banda50','proporcional'),('corredor',F['principal'])):
        q=[r for r in rows if (r['tanda'],r['apertura'],r['escala'],r['modelo'])==(e,p0,g,k)]
        w=np.array([r['patrimonio'] for r in q]);b=np.array([r['SW1'] for r in q]);I=indice_ternas([r['mercado'] for r in q])
        st=estadisticas(w,b,I);bu=estadisticas(b,b,I)
        sums.append(dict(tanda=e,apertura=p0,escala=g,modelo=k,mediana_pareada=st['mediana_pareada'],gana_pct=100*st['victorias']/len(I),
                         dif_q25=st['q25']-bu['q25'],rondas_floor=sum(r['minimo']==1 for r in q),media=w.mean(),media_SW1=b.mean()))
    escribir_csv(OUT/'sensibilidad_rondas.csv',rows);escribir_csv(OUT/'sensibilidad.csv',sums)
    for n in ('parada','corredor'):
        ls=[r for r in sums if r['modelo']==n];print(n,'ternas con mediana positiva',sum(r['mediana_pareada']>0 for r in ls),'de',len(ls),
              'cumple',sum(r['mediana_pareada']>=3000 and r['dif_q25']>=0 and r['gana_pct']>=60 for r in ls))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for key in ('panel','amd','tesla','meta'):a.add_argument('--'+key,type=Path,required=True)
    medir(vars(a.parse_args()))
