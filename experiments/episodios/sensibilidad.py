"""Mismas fechas de P y Q con nueve conversiones causales desde los dólares originales."""
import argparse
import json
from itertools import product
from pathlib import Path
import numpy as np
from funciones import OUT,estado,FRIO,cuenta,escribir_csv,indice_ternas,estadisticas
from asignacion import cinta_regla
from escalas import crudas

def medir(rutas):
    f=json.loads((OUT/'asignacion_congelada.json').read_text())
    regs=[];res=[]
    for z,m,x,ref in crudas(rutas,paneles={k:OUT/k for k in ('P','Q')}):
        for p0,s in product((112,165,212),('banda25','banda50','proporcional')):
            factor={'banda25':508/ref,'banda50':254/ref,'proporcional':p0/x[0]}[s]
            px=np.clip(np.rint(p0+factor*(x-x[0])),1,255).astype(np.uint8)
            assert px[0]==p0
            _,sw,base,_=estado(px,FRIO)
            for n in dict.fromkeys((f['regla'],'mitad_directa','mitad_previa','contraria','eleccion_temprana')):
                o=cinta_regla(n,px,base,f['modelo']);w,op,fee,dd,*_=cuenta(px,o)
                regs.append(dict(tanda=z,mercado=m['mercado'],clave=m['clave'],apertura=p0,transformacion=s,regla=n,sw1=int(sw),
                            patrimonio=int(w),comisiones=int(fee),caida_pct=round(dd,3),piso=int(px.min()==1)))
    for z,ori,s,n in product(('P','Q'),(112,165,212),('banda25','banda50','proporcional'),dict.fromkeys(x['regla'] for x in regs)):
        rs=[row for row in regs if (row['tanda'],row['apertura'],row['transformacion'],row['regla'])==(z,ori,s,n)]
        assert len(rs)==25
        I=indice_ternas([row['mercado'] for row in rs]); w=[row['patrimonio'] for row in rs];v=[row['sw1'] for row in rs]
        st=estadisticas(w,v,I);r0=estadisticas(v,v,I)
        gana=100*st['victorias']/len(I);dq=st['q25']-r0['q25']
        res.append(dict(tanda=z,apertura=ori,transformacion=s,regla=n,media=float(np.mean(w)),media_SW1=float(np.mean(v)),mediana_pareada=st['mediana_pareada'],
                        gana_pct=round(gana,2),dif_q25=dq,pasa=int(st['mediana_pareada']>=3000 and gana>=60 and dq>=0),toca_uno=sum(row['piso'] for row in rs)))
    escribir_csv(OUT/'sensibilidad_asignacion.csv',res);escribir_csv(OUT/'sensibilidad_detalle.csv',regs)
    for n in dict.fromkeys(x['regla'] for x in regs):
        casos=[x for x in res if x['regla']==n];print(n,sum(x['pasa'] for x in casos),'de',len(casos),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('panel','tesla','amd','meta'):p.add_argument('--'+n,type=Path,required=True)
    medir(vars(p.parse_args()))
