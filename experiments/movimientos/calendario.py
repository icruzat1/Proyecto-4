"""Encuentra cortes suficientes usando solo cantidad de observaciones y calendario, no rentabilidad."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'experiments/torneo'))
from muestras import OUT,escribir_csv
from datos_reserva import sessions
from datetime import date
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

def limites(path):
    cal=sessions(date(2021,12,1),date(2025,6,27));dias=sorted(cal)
    dt=np.array(dias)
    for em in ['NFLX','AAPL']:
        tab=pq.read_table(path,columns=['timestamp','volume'],filters=[('symbol','=',em)],arrow_extensions_enabled=False,
                  page_checksum_verification=True).to_pandas()
        t=pd.DatetimeIndex(pd.to_datetime(tab.timestamp,utc=True)).tz_convert('America/New_York');mins=t.hour*60+t.minute
        ok=(mins>=570)&(mins<pd.Series(t.date).map(cal).fillna(0).to_numpy())&(tab.volume.to_numpy()>0)
        counts=np.bincount(np.searchsorted(dt,t[ok].date),minlength=len(dias));integ=np.r_[0,np.cumsum(counts)]
        adm=[]
        for a in range(1,len(dt)-51):
            b=a+51
            if dt[a].year<2022 or not counts[a-1:b+1].all():continue
            lo=max(integ[a],integ[b]-19999);hi=min(integ[a+1]-1,integ[b+1]-20000)
            if lo<=hi: adm.append(a)
        frontera=len(dt)
        for bloque in ['K','J']:
            eleg=[]
            for x in reversed(adm):
                if x+51<frontera: eleg.append(x);frontera=x
                if len(eleg)==5: break
            print(em,bloque,'inicio más tardío',dt[eleg[-1]],'fin',dt[eleg[0]+51],flush=True)
if __name__=='__main__': limites(sys.argv[1])
