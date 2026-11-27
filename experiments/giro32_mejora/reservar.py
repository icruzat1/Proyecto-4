"""Sorteo ciego: solo calendario, cobertura, exclusiones y semilla deciden los inicios."""
from datetime import date
from hashlib import sha1,sha256
from pathlib import Path
from collections import defaultdict
import sys
import pyarrow.parquet as pq
import pandas as pd
import numpy as np
from motor import ROOT,OUT,guardar
from fuentes_feedback23 import sessions
from evaluar import leer
from sortear import BLOB
BASE=OUT.parent
def sortear(folder):
    exclusiones=defaultdict(list)
    fuentesx=['feedback_23k/bloques_nuevos.csv','contraste_maestra23/reserva_fechas.csv','senales_paralelas/sorteo_52.csv','ventanas_52/rondas.csv']
    for e in fuentesx:
        for r in leer(BASE/e):
            a,b=r['inicio'][:10],r['fin'][:10]
            if (a,b) not in exclusiones[r['mercado']]:exclusiones[r['mercado']].append((a,b))
    import json
    rec={r['mercado']:r['sha256'] for r in json.loads((BASE/'feedback_23k/fuentes_suplemento.json').read_text())}
    pin=(folder/'panel.parquet').read_bytes()
    assert sha1(f'blob {len(pin)}\0'.encode()+pin).hexdigest()==BLOB
    panel=pq.read_table(folder/'panel.parquet',columns=['symbol','timestamp','close']).to_pandas()
    cal=sessions(date(2016,1,1),date(2026,10,23));days=sorted(cal);daynum={d:i for i,d in enumerate(days)};ds=np.array([d.isoformat() for d in days])
    arrays={};meta=[];counts={}
    for j,(m,cupo) in enumerate([('AMD',12),('META',12),('AMZN',2),('MSFT',2),('NVDA',2),('PYPL',2),('AAPL',2),('NFLX',2)]):
        if m in rec:
            path=folder/('hf_'+m+'.parquet')
            assert sha256(path.read_bytes()).hexdigest()==rec[m]
            f=pq.read_table(path,columns=['ts','close','volume']).to_pandas();f=f.loc[f.volume>0];ts=f.ts
            source=path.name
        else:
            f=panel[panel.symbol==m];ts=f.timestamp;source='panel.parquet'
        ts=ts.dt.tz_convert('America/New_York'); dates=ts.dt.date
        minute=ts.dt.hour*60+ts.dt.minute
        mask=((minute>=570)&(minute<dates.map(cal)) & np.isfinite(f.close)&(f.close>0)).to_numpy()
        t=ts[mask];xs=f.close.to_numpy(dtype=float)[mask];ids=dates.map(daynum).to_numpy()[mask].astype(int)
        assert t.is_monotonic_increasing and not t.duplicated().any()
        starts=np.searchsorted(ids,np.arange(len(days))); lengths=np.bincount(ids,minlength=len(days));p=np.arange(len(xs)-20000+1)
        sid=ids[p];eid=ids[p+19999];missing=np.r_[0,np.cumsum(lengths==0)]
        forbidden=np.zeros(len(days),bool)
        for a,b in exclusiones[m]:forbidden|=(ds>=a)&(ds<=b)
        avoid=np.r_[0,np.cumsum(forbidden)]
        ok=(eid-sid==51)&(missing[eid+1]==missing[sid])&(sid>=20)&(lengths[np.maximum(sid-20,0)]>0)&(avoid[eid+1]==avoid[sid])
        poss=p[ok];rng=np.random.Generator(np.random.PCG64(2026112432+100*j));best=[]
        for retry in range(100):
            elig=poss;sel=[]
            while len(sel)<cupo and len(elig):
                s=int(elig[int(rng.integers(len(elig)))]);sel.append(s)
                elig=elig[(ids[elig+19999]<ids[s])|(ids[elig]>ids[s+19999])]
            if len(sel)>len(best):best=sel
            if len(best)==cupo:break
        counts[m]=[len(best),len(poss)]
        for s in sorted(best):
            i0,i1=ids[s],ids[s+19999];x=xs[s:s+20000];ref=xs[starts[i0-20]]
            k=m+'_'+t.iloc[s].strftime('%Y-%m-%d_%H%M')
            aa,bb=[np.clip(np.rint(128+508*(x/b-1)),1,255).astype(np.uint8) for b in (ref,x[0])]
            arrays[k]=np.stack([aa,bb])
            meta.append(dict(clave=k,mercado=m,inicio=t.iloc[s].strftime('%Y-%m-%d %H:%M'),fin=t.iloc[s+19999].strftime('%Y-%m-%d %H:%M'),sesiones=i1-i0+1,ticks=len(x),fuente=source,fecha_ref=ds[i0-20],precio_ref=ref,primer_byte=int(aa[0]),ticks_borde=int(((aa==1)|(aa==255)).sum()),sha_movil=sha256(aa.tobytes()).hexdigest(),sha_centrada=sha256(bb.tobytes()).hexdigest(),sha_real=sha256(x.astype('<f8').tobytes()).hexdigest()))
    assert all(a['fin'][:10]<b['inicio'][:10] or a['inicio'][:10]>b['fin'][:10] for a in meta for b in meta if a['mercado']==b['mercado'] and a!=b)
    assert len(meta)>=24
    guardar('reserva_fechas.csv',meta);np.savez_compressed(OUT/'reserva_nueva.npz',**arrays)
    (OUT/'sorteo.json').write_text(json.dumps(dict(semilla=2026112432,activos_cupo_y_minutos={k:v for k,v in counts.items()},excluidos=fuentesx),indent=2)+'\n')
    print(counts)
if __name__=='__main__':sortear(Path(sys.argv[1]))
