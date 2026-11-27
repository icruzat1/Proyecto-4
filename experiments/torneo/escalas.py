"""Sensibilidad a aperturas recuperadas de las fotografías. Solo datos numéricos identificados."""
import argparse
from datetime import date
from itertools import product
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from muestras import OUT, ETAPAS_T, MERCADOS, leer, escribir_csv, indice_ternas, estadisticas
from torneo import cargar, medir_px
from datos_reserva import FUENTES, sessions, huella_archivo


def aperturas():
    parejas={'Apple':(115,10262),'Tesla':(172,8115),'Meta':(181,10955)}
    return {k:[p for p in range(1,256) if 9995+(9995//p)*(z-p)==w] for k,(z,w) in parejas.items()}


def crudas(rutas,con_reloj=False,*,paneles=None):
    cal=sessions(date(2021,1,1),date(2026,11,25))
    for nombre,h in set(FUENTES.values()):
        archivo=rutas[nombre]
        with archivo.open('rb') as f:
            assert f.read(4)==b'PAR1'; f.seek(-4,2); assert f.read()==b'PAR1'
        assert huella_archivo(archivo)==h
    paneles = {e:ETAPAS_T[e] for e in ('G','H')} if paneles is None else paneles
    metas={e:leer(d/'sorteo25.csv') for e,d in paneles.items()}
    for empresa in MERCADOS:
        nombre,h=FUENTES[empresa]; ts='timestamp' if nombre=='panel' else 'ts'
        f=pq.read_table(rutas[nombre],columns=[ts,'symbol','close','volume'],filters=[('symbol','=',empresa)],
                        arrow_extensions_enabled=False,page_checksum_verification=True).to_pandas()
        t=pd.DatetimeIndex(pd.to_datetime(f[ts],utc=True)).tz_convert('America/New_York')
        reloj=t.hour*60+t.minute; p=f.close.to_numpy(dtype=float)
        ok=(reloj>=570)&(reloj<pd.Series(t.date).map(cal).to_numpy())&(p>0)&np.isfinite(p)&(f.volume.to_numpy()>0)
        t,p=t[ok],p[ok]; assert t.is_monotonic_increasing and not t.has_duplicates
        for e,ms in metas.items():
            for m in ms:
                if m['mercado']!=empresa: continue
                fragmento=slice(t.searchsorted(pd.Timestamp(m['inicio'])),t.searchsorted(pd.Timestamp(m['fin']),side='right'))
                x=p[fragmento]
                assert len(x)==20000 and hashlib.sha256(x.astype('<f8').tobytes()).hexdigest()==m['sha_usd']
                ref=float(m['cierre_previo_usd'])
                base=np.clip(np.rint(128+508*(x/ref-1)),1,255).astype(np.uint8)
                assert hashlib.sha256(base.tobytes()).hexdigest()==m['sha_banda25']
                yield (e,m,x,ref,t[fragmento]) if con_reloj else (e,m,x,ref)


def correr(rutas):
    a=aperturas(); print('Aperturas:',a,flush=True)
    assert a=={'Apple':[112],'Tesla':[212],'Meta':[165]}
    conf=cargar(); perfiles=[v for v in conf['perfiles'] if v['familia']==conf['principal']]
    rs=[]
    for e,m,x,ref in crudas(rutas):
        for inicio,gan in product((112,165,212),('banda25','banda50','proporcional')):
            pendiente={'banda25':508/ref,'banda50':254/ref,'proporcional':inicio/x[0]}[gan]
            z=inicio+pendiente*(x-x[0]); px=np.clip(np.rint(z),1,255).astype(np.uint8)
            assert px[0]==inicio
            ds=medir_px(px,perfiles,('SW1','caja_protegida','reservasw','amplitud'))
            for n,d in ds.items():
                rs.append(dict(tanda=e,mercado=m['mercado'],clave=m['clave'],apertura=inicio,transformacion=gan,
                               nombre=n,saturacion=int(((z<=1)|(z>=255)).sum()),minimo=int(px.min()),**d))
    escribir_csv(OUT/'sensibilidad_rondas.csv',rs); tabla=[]
    for e,p0,g in product(('G','H'),(112,165,212),('banda25','banda50','proporcional')):
        sel=[r for r in rs if r['tanda']==e and r['apertura']==p0 and r['transformacion']==g]
        b=[r for r in sel if r['nombre']=='SW1']; idx=indice_ternas([r['mercado'] for r in b])
        for nom in ('SW1','caja_protegida','reservasw','amplitud',conf['principal'],'mantener','efectivo'):
            c=[r for r in sel if r['nombre']==nom]
            assert len(c)==25 and [r['clave'] for r in c]==[r['clave'] for r in b]
            w=np.array([r['patrimonio'] for r in c]); stat=estadisticas(w,[r['patrimonio'] for r in b],idx)
            tabla.append(dict(tanda=e,apertura=p0,transformacion=g,nombre=nom,media_ronda=round(w.mean(),2),
                         mediana_ronda=np.median(w),piso=sum(r['minimo']==1 for r in c),**stat,
                         gana_pct=round(100*stat['victorias']/len(idx),2)))
    escribir_csv(OUT/'sensibilidad_escalas.csv',tabla)
    (OUT/'aperturas_fotos.json').write_text(json.dumps(a,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('panel','amd','meta','tesla'): p.add_argument('--'+k,required=True,type=Path)
    correr(vars(p.parse_args()))
