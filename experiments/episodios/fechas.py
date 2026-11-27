"""Separa los cambios de fecha y de referencia monetaria entre N y P."""
import argparse
from pathlib import Path
import numpy as np
from funciones import OUT,MERCADOS,FRIO,estado,cartera_fraccionaria,cuenta,escribir_csv,indice_ternas
from escalas import crudas

def ventaja(raw, ref):
    p=np.clip(np.rint(128+508*(raw/ref-1)),1,255).astype(np.uint8)
    _,sw,_,_=estado(p,FRIO)
    v=int(cuenta(p,cartera_fraccionaria(p, False))[0])
    return v-sw

def comparar(rutas):
    registros={k:[] for k in ('N','P')}
    for z,m,x,ref,ts in crudas(rutas,con_reloj=True,paneles={k:OUT/k for k in registros}):
        registros[z].append((m,x,ref,ts))
    rows=[]
    for em in MERCADOS:
        g={k:sorted([r for r in a if r[0]['mercado']==em],key=lambda r:r[0]['inicio']) for k,a in registros.items()}
        for i,((a,x,ra,ta),(b,y,rb,tb)) in enumerate(zip(g['N'],g['P'])):
            vnn=ventaja(x,ra);vnp=ventaja(x,rb);vpn=ventaja(y,ra);vpp=ventaja(y,rb)
            ef_win=((vpn-vnn)+(vpp-vnp))/2;ef_ref=((vnp-vnn)+(vpp-vpn))/2
            assert ef_win+ef_ref==vpp-vnn
            rows.append(dict(mercado=em,tramo=i+1,inicio_N=a['inicio'],inicio_P=b['inicio'],cierre_ref_N=ra,cierre_ref_P=rb,
                    sesiones_comunes=len(set(ta.date)&set(tb.date)),identico_dia=int(a['inicio'][:10]==b['inicio'][:10]),
                    NN=vnn,NP=vnp,PN=vpn,PP=vpp,efecto_fechas=ef_win,efecto_referencia=ef_ref))
    escribir_csv(OUT/'fechas_referencia_rondas.csv',rows)
    I=indice_ternas([r['mercado'] for r in rows])
    datos=[]
    for forma in ('media_ronda','mediana_terna'):
        vals={}
        for k in ('NN','NP','PN','PP'):
            w=np.array([r[k] for r in rows]);vals[k]=float(w.mean() if forma=='media_ronda' else np.median(w[I].sum(axis=1)))
        n1,n2,n3,n4=[vals[k] for k in ('NN','NP','PN','PP')]
        ef_win=((n3-n1)+(n4-n2))/2;ef_ref=((n2-n1)+(n4-n3))/2
        assert abs(ef_win+ef_ref-(n4-n1))<1e-8
        datos.append(dict(resumen=forma,**vals,efecto_fechas=ef_win,efecto_referencia=ef_ref,pares=len(rows),
                            mismos_dias_iniciales=sum(r['identico_dia'] for r in rows),
                            sesiones_mismo_bloque=sum(r['sesiones_comunes'] for r in rows)))
    escribir_csv(OUT/'fechas_referencia_resumen.csv',datos)
    print(datos,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('panel','tesla','amd','meta'):p.add_argument('--'+k,type=Path,required=True)
    comparar(vars(p.parse_args()))
