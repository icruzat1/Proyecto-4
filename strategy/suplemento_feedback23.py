"""Balance the untouched-date set without replacing any of the original 43 charts."""
import csv,json,random,hashlib,sys
from pathlib import Path
from datetime import date
import pandas as pd
import numpy as np
import pyarrow.parquet as pq
from fuentes_feedback23 import sessions,OUT,N,save
META={'AMD':'3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60',
      'META':'52906b63cf817d7565cd7df9887abd7608acd2d7da2d931d28d38684a9fed4c0'}
REV='eff0dac55d843b3b83caec819efa213021a3e3e5'

def crosscheck(m,folder,other):
    f=folder/('FB.parquet' if m=='META' else 'AMD.parquet')
    if m=='META':
        ref=pq.read_table(f,columns=['BarDateTime','LastTradePrice','TotalTrades']).to_pandas()
        ref=ref[ref.TotalTrades>0].set_index('BarDateTime').LastTradePrice.astype(float)
    else:
        ref=pq.read_table(f,columns=['timestamp','close']).to_pandas().close
    ref.index=pd.DatetimeIndex(ref.index).tz_convert('UTC')
    ref=ref[ref>0];p=pd.concat((other.rename('p'),ref.rename('ref')),axis=1,join='inner').sort_index()
    assert len(p)>20000
    ratio=p.p/p.ref
    ratio50=float(ratio.median());scaled=(ratio/ratio50-1).abs()*100
    assert 0.92<ratio50<1.08 and scaled.quantile(.99)<1
    return dict(mercado=m,minutos_comunes=len(p),desde=str(p.index.min()),hasta=str(p.index.max()),razon_mediana=round(ratio50,6),
                desvio_relativo_pct_p50=round(scaled.median(),5),desvio_relativo_pct_p99=round(scaled.quantile(.99),5))

def run(folder):
    original=list(csv.DictReader((OUT/'bloques_iniciales43.csv').open()))
    assert len(original)==43
    with np.load(OUT/'insumos_nuevos.npz',allow_pickle=False) as f: arr={r['clave']:f[r['clave']] for r in original}
    all_rows=original.copy();newcov=[];cross=[];src=[]
    cal=sessions(date(2018,1,1),date(2025,12,31))
    for m,sha in META.items():
        file=folder/f'hf_{m}.parquet';assert hashlib.sha256(file.read_bytes()).hexdigest()==sha
        src.append(dict(mercado=m,repo='syncster-data/historical-market-data',revision=REV,path=f'data/stocks/1m/{m[0]}/{m}.parquet',sha256=sha,bytes=file.stat().st_size))
        f=pq.read_table(file,columns=['ts','symbol','close','volume']).to_pandas()
        assert set(f.symbol)=={m} and not f.ts.duplicated().any()
        f=f.loc[(f.close>0)&np.isfinite(f.close)&(f.volume>0)&(f.ts.dt.year>=2018)&(f.ts.dt.year<=2025)].copy()
        loc=f.ts.dt.tz_convert('America/New_York');dt=loc.dt.date;minute=loc.dt.hour*60+loc.dt.minute
        f['d']=dt;f=f.loc[(minute>=570)&(minute<dt.map(cal))].sort_values('ts')
        cross.append(crosscheck(m,folder,f.set_index('ts').close))
        dd={d:g.close.to_numpy() for d,g in f.groupby('d')};own=[r for r in all_rows if r['mercado']==m]
        taken=[(date.fromisoformat(r['inicio']),date.fromisoformat(r['fin'])) for r in own]
        segments=[[]]
        for d in cal:
            if d in dd and not any(a<=d<=b for a,b in taken):segments[-1].append(d)
            elif segments[-1]:segments.append([])
        rng=random.Random(231135+sum(map(ord,m)));opts=[]
        for seg in segments:
            if len(seg)<52:continue
            z0=rng.randrange(1+len(seg)%52)
            for i in range(z0,len(seg)-51,52):
                ds=seg[i:i+52];v=np.concatenate([dd[d] for d in ds]);lo=max(1,len(v)-N-len(dd[ds[-1]])+1);hi=min(len(v)-N,len(dd[ds[0]])-1)
                if hi<lo:continue
                off=rng.randint(lo,hi);p=v[off:off+N]
                assert len(p)==N and 0<off<len(dd[ds[0]]) and len(v)-len(dd[ds[-1]])<off+N<=len(v)
                key=m+'_'+str(ds[0]);opts.append((dict(mercado=m,inicio=str(ds[0]),fin=str(ds[-1]),offset=off,sesiones=52,ticks=N,
                     observados_52=len(v),fuente=file.name,blob=sha,clave=key,raw_sha256=hashlib.sha256(p.astype('<f8').tobytes()).hexdigest()),p))
        need=15-len(own);pick=np.linspace(0,len(opts)-1,min(need,len(opts)),dtype=int)
        for j in pick:
            row,p=opts[j];all_rows.append(row);arr[row['clave']]=p
        newcov.append(dict(mercado=m,disponibles=len(opts),agregadas=len(pick),total=len(own)+len(pick)))
    all_rows.sort(key=lambda r:(r['mercado'],r['inicio']))
    for m in ('AAPL','AMD','META','NFLX'):
        own=[r for r in all_rows if r['mercado']==m];assert all(a['fin']<b['inicio'] for a,b in zip(own,own[1:]))
    (OUT/'fuentes_suplemento.json').write_text(json.dumps(src,indent=2)+'\n')
    save('verificacion_fuentes.csv',cross);save('cobertura_suplemento.csv',newcov);save('bloques_nuevos.csv',all_rows)
    np.savez_compressed(OUT/'insumos_nuevos.npz',**arr)
    print(newcov);print(cross);print('total',len(all_rows),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
