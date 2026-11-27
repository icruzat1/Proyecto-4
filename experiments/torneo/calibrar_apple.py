"""Empareja exclusivamente la observación de día 50. Evalúa el cierre independiente ya comunicado."""
import argparse
from datetime import date
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from continuidad import estado,FRIO
from datos_reserva import FUENTES,sessions,huella_archivo
from muestras import OUT,escribir_csv

def medir(archivo):
    assert huella_archivo(archivo)==FUENTES['AAPL'][1]
    f=pq.read_table(archivo,columns=['timestamp','symbol','close','volume'],filters=[('symbol','=','AAPL')],
                    arrow_extensions_enabled=False,page_checksum_verification=True).to_pandas()
    t=pd.DatetimeIndex(pd.to_datetime(f.timestamp,utc=True)).tz_convert('America/New_York')
    cal=sessions(date(2022,7,1),date(2022,10,10)); tds=pd.Series(t.date).map(cal).fillna(0).to_numpy()
    p=f.close.to_numpy(float); hora=t.hour*60+t.minute; ok=(hora>=570)&(hora<tds)&(p>0)&np.isfinite(p)&(f.volume.to_numpy()>0)
    t=t[ok];p=p[ok]; fechas=t.date
    reloj=np.flatnonzero((fechas==date(2022,9,23))&(t.hour==13)&(t.minute==56))[0]
    inicios=np.flatnonzero(fechas==date(2022,7,15))
    casos=[]
    for s in inicios:
        x=p[s:s+20000]; raw=x/x[0]-1
        if len(x)!=20000 or len(set(fechas[s:s+20000]))!=52:continue
        for tipo,c in [('reloj_de_ronda',19376),('hora_de_mercado',int(reloj-s))]:
            if not 0<c<19999: continue
            for pendiente in (128,254,381,508,635,762):
                for residuo in (0.,-.35,.35):
                    if np.rint(112+pendiente*raw[c]+residuo)!=115:continue
                    z=np.clip(np.rint(112+pendiente*raw+residuo),1,255).astype(np.uint8)
                    _,w,tape,v=estado(z,FRIO)
                    parcial=int(v[c,0]+v[c,1]*int(z[c]))
                    casos.append(dict(inicio=t[s].isoformat(),fecha_corte=t[s+c].isoformat(),reloj=tipo,tick_corte=c,
                       ganancia=pendiente,residuo=residuo,precio_corte=int(z[c]),parcial=parcial,desvio_corte=abs(parcial-9772),final_sim=w))
    # Desempate conocido antes de cotejar el cierre: menor error al corte; residuo cero,
    # opción de reloj de ronda, mayor cercanía a la pendiente nominal 508 y primer inicio.
    criterio=lambda r:(r['desvio_corte'],abs(r['residuo']),r['reloj']!='reloj_de_ronda',abs(r['ganancia']-508),r['inicio'])
    casos.sort(key=criterio); assert casos; s=casos[0].copy()
    iguales=[r for r in casos if r['desvio_corte']==s['desvio_corte']]
    resumen=dict(casos=len(casos),candidatas_mismo_error=len(iguales),seleccion_solo_parcial=s,final_observado=11275,
                 diferencia_cierre=s['final_sim']-11275,rango_final_empates=[min(r['final_sim'] for r in iguales),max(r['final_sim'] for r in iguales)],
                 min_abs_error_parcial=s['desvio_corte'])
    escribir_csv(OUT/'calibracion_apple_candidatos.csv',casos)
    (OUT/'calibracion_apple.json').write_text(json.dumps(resumen,indent=2)+'\n');print(resumen)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--panel',type=Path,required=True);medir(p.parse_args().panel)
