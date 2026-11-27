"""Sorteo ciego a resultados de minutos iniciales para rondas de 52 sesiones.
Uso: python experiments/senales/sortear.py /ruta/al/panel.parquet
El NPZ generado queda incluido para repetir toda la comparación sin el parquet.
"""
import argparse
from datetime import date
from hashlib import sha1, sha256
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from evaluar import OUT, ROOT, guardar
from fuentes_feedback23 import sessions

SEED = 520032
N = 20000
ACTIVOS = ('AMZN','MSFT','NVDA','PYPL')
BLOB = 'adb74908fce8c032150c46df6a2c443e36853abd'


def sortear(path):
    raw = path.read_bytes()
    assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==BLOB, 'Parquet diferente del insumo documentado.'
    del raw
    df = pq.read_table(path,columns=['symbol','timestamp','close']).to_pandas()
    cal = sessions(date(2022,1,1),date(2025,6,30))
    dayid = {d:i for i,d in enumerate(sorted(cal))}
    filas, arrays = [],{}
    for im,m in enumerate(ACTIVOS):
        f=df[df.symbol==m].copy()
        ts=f.timestamp.dt.tz_convert('America/New_York')
        d=ts.dt.date; h=ts.dt.hour*60+ts.dt.minute
        f['d']=d; f['ts']=ts
        f=f.loc[(h>=570)&(h<d.map(cal))].sort_values('ts')
        assert not f.ts.duplicated().any() and (f.close>0).all() and np.isfinite(f.close).all()
        odays, counts=np.unique(f.d.to_numpy(), return_counts=True)
        # No silently skipping exchange sessions or building a round from forward-filled prices.
        assert np.all(np.diff([dayid[d] for d in odays])==1)
        ids=np.repeat(np.arange(len(odays)),counts)
        inicios=np.r_[0,np.cumsum(counts)[:-1]]
        xs=f.close.to_numpy(dtype=float)
        minutos=list(f.ts.dt.strftime('%Y-%m-%d %H:%M'))
        pos=np.arange(len(xs)-N+1)
        ok=(ids[pos+N-1]-ids[pos]==51)&(ids[pos]>=20)
        for ie,(nombre,fecha_a,fecha_b,nro) in enumerate((
            ('A', date(2022,1,1),date(2023,12,31),6),
            ('B', date(2024,1,1),date(2025,6,27),4))):
            posibles = pos[ok & (odays[ids[pos]]>=fecha_a) & (odays[ids[pos+N-1]]<=fecha_b)]
            rng=np.random.Generator(np.random.PCG64(SEED+100*im+ie))
            # Sorteo uniforme entre minutos admisibles restantes. Rechazo del sorteo
            # completo (solo por calendario) si no deja sitio para el cupo por activo.
            for intento in range(1,1001):
                candidatos=posibles
                seleccion=[]
                for _ in range(nro):
                    if not len(candidatos): break
                    s=int(candidatos[int(rng.integers(len(candidatos)))])
                    i0,i1=ids[s],ids[s+N-1]
                    seleccion.append(s)
                    candidatos=candidatos[(ids[candidatos+N-1]<i0) | (ids[candidatos]>i1)]
                if len(seleccion)==nro: break
            assert len(seleccion)==nro
            anterior=-1
            for s in sorted(seleccion):
                i0=int(ids[s]); i1=int(ids[s+N-1])
                assert i0>anterior and i1-i0+1==52
                anterior=i1
                clave=m+'_'+minutos[s].replace(' ','_').replace(':','')
                r=xs[s:s+N]; ref=float(xs[inicios[i0-20]])
                # El conversor usa un precio ya conocido 20 sesiones antes; ninguna
                # estrategia recibe ese dato ni se calienta con una sola observación previa.
                a,b=(np.clip(np.rint(128+508*(r/base-1)),1,255).astype('uint8') for base in (ref,r[0]))
                arrays[clave]=np.stack((a,b))
                filas.append(dict(clave=clave,etapa=nombre,mercado=m,inicio=minutos[s],fin=minutos[s+N-1],
                    sesiones=52,ticks=N,minutos_admisibles=len(posibles),intento_calendario=intento,
                    minuto_sesion=int(s-inicios[i0]),fecha_ref=str(odays[i0-20]),precio_ref=ref,
                    precio_real_inicial=float(r[0]),primer_byte_movil=int(a[0]),primer_byte_centrada=int(b[0]),
                    ticks_borde_movil=int(((a==1)|(a==255)).sum()),ticks_borde_centrada=int(((b==1)|(b==255)).sum()),
                    sha_precios_crudos=sha256(r.astype('<f8').tobytes()).hexdigest(),
                    sha_movil=sha256(a.tobytes()).hexdigest(),sha_centrada=sha256(b.tobytes()).hexdigest()))
    OUT.mkdir(exist_ok=True,parents=True)
    guardar('sorteo_52.csv',filas)
    np.savez_compressed(OUT/'sorteo_52.npz',**arrays)
    print(len(filas),'rondas, activos:',ACTIVOS,'desde',min(r['inicio'] for r in filas),'hasta',max(r['fin'] for r in filas))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquet',type=Path)
    sortear(parser.parse_args().parquet)
