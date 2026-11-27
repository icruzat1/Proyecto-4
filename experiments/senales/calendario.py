"""Mismos 40 inicios; corta 52 días civiles después, a la misma hora de Nueva York.
Si se pasa --parquet, verifica y guarda los cortes. Sin él, los reproduce con
el manifiesto fechado y el NPZ incluidos. No presupone 20.000 ticks en 52 días.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha1, sha256
from pathlib import Path
import numpy as np
from evaluar import OUT, leer, guardar, probar_serie, resumir


def fechar(path):
    from datetime import date
    import pandas as pd
    import pyarrow.parquet as pq
    from fuentes_feedback23 import sessions
    from sortear import BLOB, ACTIVOS
    raw=path.read_bytes()
    assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==BLOB
    del raw
    df=pq.read_table(path,columns=['symbol','timestamp','close']).to_pandas()
    cal=sessions(date(2022,1,1),date(2025,6,30));previos=leer(OUT/'sorteo_52.csv');datos=[]
    for m in ACTIVOS:
        f=df[df.symbol==m].copy()
        t=f.timestamp.dt.tz_convert('America/New_York'); dates=t.dt.date
        h=t.dt.hour*60+t.dt.minute
        f=f.loc[(h>=570)&(h<dates.map(cal))].sort_values('timestamp')
        ts=pd.DatetimeIndex(f.timestamp).tz_convert('America/New_York')
        assert ts.is_unique and ts.is_monotonic_increasing
        prices=f.close.to_numpy(dtype=float)
        for r in previos:
            if r['mercado']!=m:continue
            inicio=pd.Timestamp(r['inicio'],tz='America/New_York')
            final=inicio+pd.DateOffset(days=52)
            s=ts.get_loc(inicio);e=ts.searchsorted(final,side='left')
            assert ts[s+19999].strftime('%Y-%m-%d %H:%M')==r['fin']
            assert sha256(prices[s:s+20000].astype('<f8').tobytes()).hexdigest()==r['sha_precios_crudos']
            assert ts[e-1]<final<=ts[e] and s<e<s+20000
            datos.append(dict(clave=r['clave'],etapa=r['etapa'],mercado=m,inicio=r['inicio'],
                fin_excluido_52_dias=final.strftime('%Y-%m-%d %H:%M'),ultimo_minuto=ts[e-1].strftime('%Y-%m-%d %H:%M'),
                dias_calendario=52,ticks=e-s,sesiones=len(np.unique(ts[s:e].date)),
                sha_crudo=sha256(prices[s:e].astype('<f8').tobytes()).hexdigest()))
    assert len(datos)==40
    guardar('sorteo_calendario.csv',datos)


def main(path, jobs):
    if path:fechar(path)
    ms=leer(OUT/'sorteo_calendario.csv')
    trabajos=[]
    with np.load(OUT/'sorteo_52.npz',allow_pickle=False) as ar:
        assert {r['clave'] for r in ms}==set(ar.files)
        for r in ms:
            n=int(r['ticks']); p=ar[r['clave']][0,:n].tobytes()
            assert len(p)==n and 0<n<20000
            trabajos.append(('calendario_'+r['etapa'],r['clave'],r['mercado'],r['inicio'],r['ultimo_minuto'],p))
    with ProcessPoolExecutor(max_workers=jobs) as ex: res=list(ex.map(probar_serie,trabajos,chunksize=2))
    filas=[r for rr,_ in res for r in rr]
    todos=filas+[dict(r,grupo='calendario_40') for r in filas]
    resumen,pares=resumir(todos)
    guardar('calendario_rondas.csv',filas);guardar('calendario_resumen.csv',resumen);guardar('calendario_pareadas.csv',pares)
    print('Sesiones',min(int(r['sesiones']) for r in ms),max(int(r['sesiones']) for r in ms),'ticks',min(int(r['ticks']) for r in ms),max(int(r['ticks']) for r in ms))
    for r in resumen:
        if r['grupo']=='calendario_40' and r['mercado']=='TOTAL':print(r['estrategia'],r['mediana'],r['pierde'],r['meta23'],round(r['mediana_caida'],2))
    for r in pares:
        if r['grupo']=='calendario_40' and r['mercado']=='TOTAL' and r['comparada'].endswith('filtro'):print(r['base'],r['gana'],r['empata'],r['pierde'],r['delta_pareada'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parquet',type=Path)
    ap.add_argument('--jobs',type=int,default=4)
    a=ap.parse_args();main(a.parquet,a.jobs)
