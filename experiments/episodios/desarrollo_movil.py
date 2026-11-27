"""Ventanas reales espaciadas diez sesiones, solo para fijar el umbral en 2022."""
from datetime import date
from pathlib import Path
import argparse
from hashlib import sha256
import random
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from funciones import OUT,MERCADOS,escribir_csv
from datos_reserva import FUENTES,sessions,huella_archivo

def crear(rutas):
    calendario=sessions(date(2021,12,1),date(2023,1,18))
    dias=sorted(calendario)
    for nombre,huella in set(FUENTES.values()):
        assert huella_archivo(rutas[nombre])==huella
    datos={}; registros=[]
    for empresa in MERCADOS:
        nombre,_=FUENTES[empresa]
        ts="timestamp" if nombre=="panel" else "ts"
        f=pq.read_table(rutas[nombre],columns=["symbol",ts,"close","volume"],filters=[("symbol","=",empresa)],
                         arrow_extensions_enabled=False,page_checksum_verification=True).to_pandas()
        reloj=pd.DatetimeIndex(pd.to_datetime(f[ts],utc=True)).tz_convert("America/New_York")
        cot=f.close.to_numpy(float);minutos=reloj.hour*60+reloj.minute
        ok=(minutos>=570)&(minutos<pd.Series(reloj.date).map(calendario).fillna(0).to_numpy())&(f.volume.to_numpy()>0)&np.isfinite(cot)&(cot>0)
        reloj=reloj[ok];cot=cot[ok]
        assert reloj.is_monotonic_increasing and not reloj.has_duplicates
        ses=np.searchsorted(dias,reloj.date)
        counts=np.bincount(ses,minlength=len(dias)); edges=np.r_[0,np.cumsum(counts)]
        ultimo=-100
        for a in range(1,len(dias)-51):
            b=a+51
            if dias[a]<date(2022,1,1) or a-ultimo<10 or np.any(counts[a-1:b+1]==0):continue
            ini=max(edges[a], edges[b]-20000+1);fin=min(edges[a+1]-1,edges[b+1]-20000)
            if ini>fin:continue
            ultimo=a
            start=random.Random(str(dias[a])+empresa+"diseno").randint(int(ini),int(fin))
            p=cot[start:start+20000];precio_base=cot[edges[a]-1]
            assert len(p)==20000 and len(np.unique(ses[start:start+20000]))==52
            key=empresa+"_"+str(dias[a])
            datos[key]=np.stack([np.clip(np.rint(128+s*(p/precio_base-1)),1,255).astype('u1') for s in (508,254)])
            registros.append(dict(clave=key,mercado=empresa,inicio=reloj[start].isoformat(),fin=reloj[start+19999].isoformat(),ticks=len(p),sesiones=52,sha_usd=sha256(p.astype('<f8').tobytes()).hexdigest()))
    escribir_csv(OUT/'desarrollo_movil.csv',registros);np.savez_compressed(OUT/'desarrollo_movil.npz',**datos)
    print({e:sum(r['mercado']==e for r in registros) for e in MERCADOS})
if __name__=='__main__':
    par=argparse.ArgumentParser()
    for k in ('panel','tesla','amd','meta'):par.add_argument('--'+k,type=Path,required=True)
    crear(vars(par.parse_args()))
