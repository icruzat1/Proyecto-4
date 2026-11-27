"""Contrasta formas de precio leídas a mano, sin ajustar ninguna estrategia a las fotos."""
import argparse
from datetime import date
import hashlib
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from muestras import OUT, escribir_csv
from datos_reserva import FUENTES, sessions, huella_archivo

# Ordenadas en píxeles aproximadas a x equidistante; la cámara y el trazo limitan precisión.
FOTOS={
'AAPL': ('2022-07',50,13*60+56,112,115,[713,725,673,653,660,682,640,556,576,532,542,550,520,495,464,451,456,497,515,499,550,575,620,610,640,654,570,638,660,672,620,646,701]),
'TSLA': ('2022-01',48,15*60+29,212,172,[472,415,368,433,443,437,530,552,501,625,550,567,566,561,548,555,596,562,561,618,651,712,655,611,625,637,647,636,656,697,688,634,580]),
'META': ('2022-02',52,14*60+50,165,181,[583,521,527,545,543,591,573,578,593,599,544,521,503,507,488,464,454,470,440,475,471,493,497,514,502,575,614,618,535,537,523,525,538])}
def correl(x,y):
    if len(x)<3 or np.std(x)==0 or np.std(y)==0:return 0.
    return float(np.corrcoef(x,y)[0,1])
def estudio(rutas):
    cal=sessions(date(2021,12,1),date(2023,2,1)); rows=[]; trazas=[]
    for ticker,(month,dia,hora,inicial,actual,yy) in FOTOS.items():
        name,huella=FUENTES[ticker]; archivo=rutas[name]; assert huella_archivo(archivo)==huella
        col='timestamp' if name=='panel' else 'ts'
        f=pq.read_table(archivo,columns=[col,'symbol','close','volume'],filters=[('symbol','=',ticker)],
              arrow_extensions_enabled=False,page_checksum_verification=True).to_pandas()
        t=pd.DatetimeIndex(pd.to_datetime(f[col],utc=True)).tz_convert('America/New_York')
        hora_t=t.hour*60+t.minute; p=f.close.to_numpy(float); v=f.volume.to_numpy()
        ok=(hora_t>=570)&(hora_t<pd.Series(t.date).map(cal).fillna(0).to_numpy())&(v>0)&(p>0)&np.isfinite(p)
        t=t[ok]; p=p[ok]; dates=t.date; mt=(t.hour*60+t.minute).to_numpy(); assert not t.has_duplicates
        dias,idx=np.unique(dates,return_index=True); finales=np.r_[idx[1:],len(p)]; obs=-np.array(yy,dtype=float)
        casos=[]; par=np.arange(0,33,2); impar=np.arange(1,33,2)
        for j in range(len(dias)-dia):
            if not str(dias[j]).startswith(month):continue
            fin_d=j+dia-1
            for ini_h in (570,600,660,720,780,840,900):
                i=idx[j]+int(np.argmin(abs(mt[idx[j]:finales[j]]-ini_h)))
                for off in (-30,0,30):
                    fin=idx[fin_d]+int(np.argmin(abs(mt[idx[fin_d]:finales[fin_d]]-hora-off)))
                    ts=np.rint(np.linspace(i,fin,33)).astype(int)
                    q=(p[ts]-p[i])/p[i]; c=correl(q[par],obs[par]); ov=correl(q[impar],obs[impar])
                    casos.append((c,ov,correl(q,obs),q,i,fin,j))
        c,ov,total,q,i,fin,j=max(casos,key=lambda v:v[0])
        # Control de identificación por fecha: mayor correlación par entre las otras semanas del mes.
        otras=[v for v in casos if abs(j-v[-1])>=5]; altern=max(v[0] for v in otras) if otras else 0
        pendiente=(actual-inicial)/q[-1] if q[-1] else None
        for k in range(33):
            trazas.append(dict(mercado=ticker,punto=k,muestra='ajuste' if k%2==0 else 'contraste',
                               foto=float((obs[k]-obs.mean())/obs.std()),historico=float((q[k]-q.mean())/q.std())))
        rows.append(dict(mercado=ticker,fecha_inicio_candidata=t[i].isoformat(),fecha_fin_candidata=t[fin].isoformat(),
              ticks=fin-i+1,puntos=33,r_ajuste_pares=round(c,3),r_control_impares=round(ov,3),
              r_todos=round(total,3),r_otra_semana=round(altern,3),precio_crudo_inicial=p[i],precio_crudo_cartel=p[fin],
              byte_inicial=inicial,byte_cartel=actual,pendiente_dos_puntos=round(pendiente,1) if pendiente is not None else ''))
    escribir_csv(OUT/'contraste_fotos_puntos.csv',trazas)
    escribir_csv(OUT/'contraste_fotos.csv',rows); print(json.dumps(rows,indent=1,default=str))
if __name__=='__main__':
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    for k in ('panel','tesla','meta'): parser.add_argument('--'+k,required=True,type=Path)
    estudio(vars(parser.parse_args()))
