"""Create nonoverlapping 20,000-observation charts using only calendar/coverage.
Usage: python strategy/fuentes_feedback23.py <directory_with_pinned_Parquets>.
Receipts with the Git blob IDs: evidence/competition/feedback_23k/fuentes.json.
"""
from datetime import date,timedelta
from pathlib import Path
import hashlib,json,random,sys
from dateutil.easter import easter
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from evaluar_feedback23 import OUT,N,save
DAY=timedelta(days=1)
def observe(d):
    return d-DAY if d.weekday()==5 else d+DAY if d.weekday()==6 else d
def nth(y,m,week,i):
    d=date(y,m,1);return d+timedelta(days=(week-d.weekday())%7+7*(i-1))
def sessions(a,b):
    cal={}
    for y in range(a.year,b.year+1):
        j=date(y,1,1); july=date(y,7,4);xmas=date(y,12,25);mem=date(y,5,31);thanks=nth(y,11,3,4)
        closed={j+DAY if j.weekday()==6 else j,nth(y,1,0,3),nth(y,2,0,3),easter(y)-2*DAY,
            mem-timedelta(days=mem.weekday()),observe(july),nth(y,9,0,1),thanks,observe(xmas)}
        if y>=2022:closed.add(observe(date(y,6,19)))
        if y==2018:closed.add(date(2018,12,5))
        if y==2025:closed.add(date(2025,1,9))
        early={thanks+DAY,date(y,12,24),july-DAY}
        x=max(date(y,1,1),a)
        while x<=min(date(y,12,31),b):
            if x.weekday()<5 and x not in closed:cal[x]=780 if x in early else 960
            x+=DAY
    return cal

def fetch_sources(folder):
    meta=json.loads((OUT/'fuentes.json').read_text())
    for repo,rev,source,size,blob,name in meta:
        file=folder/name
        raw=file.read_bytes()
        assert len(raw)==size and hashlib.sha1(f'blob {size}\0'.encode()+raw).hexdigest()==blob,name
        del raw
        if name=='panel.parquet':
            df=pq.read_table(file,columns=['symbol','timestamp','close']).to_pandas()
            for m in ('AAPL','NFLX'):
                f=df.loc[df.symbol==m,['timestamp','close']]
                yield m,name,blob,f.timestamp,f.close
        elif name=='AMD.parquet':
            f=pq.read_table(file,columns=['timestamp','close']).to_pandas().reset_index()
            yield 'AMD',name,blob,f.timestamp,f.close
        else:
            m=name.split('.')[0];df=pq.read_table(file,columns=['BarDateTime','LastTradePrice','TotalTrades']).to_pandas()
            df=df.loc[df.TotalTrades>0]
            if m in ('AAPL','NFLX'):df=df.loc[df.BarDateTime.dt.year==2021] # prefer the panel for 2022 onward
            yield 'META' if m=='FB' else m,name,blob,df.BarDateTime,df.LastTradePrice

def prepare(folder):
    cal=sessions(date(2021,1,1),date(2025,12,31));candidates={};coverage=[]
    for m,name,blob,ts,cl in fetch_sources(folder):
        tst=pd.to_datetime(ts,utc=True).dt.tz_convert('America/New_York')
        df=pd.DataFrame({'x':np.asarray(tst),'p':np.asarray(cl,dtype=float)})
        df=df.loc[np.isfinite(df.p)&(df.p>0)].copy()
        df['d']=df.x.dt.date;df['t']=df.x.dt.hour*60+df.x.dt.minute
        df=df.loc[(df.t>=570)&(df.t<df.d.map(cal))].sort_values('x')
        assert not df.x.duplicated().any(),(m,name,'duplicate')
        dd={day:np.array(g.p) for day,g in df.groupby('d')}
        dates=sorted(dd); n_available=len(dates)
        miss=[d for d in cal if dates[0]<=d<=dates[-1] and d not in dd]
        # Split at any whole missing exchange session; do not fill even 1 missing minute.
        segments=[[]]
        for d in cal:
            if dates[0]<=d<=dates[-1]:
                if d in dd:segments[-1].append(d)
                elif segments[-1]:segments.append([])
        rng=random.Random(231126+sum(map(ord,m+name))); z=[]
        for segment in segments:
            if len(segment)<52:continue
            pad=rng.randrange(1+min(51,len(segment)%52))
            for i in range(pad,len(segment)-51,52):
                ds=segment[i:i+52];raw=np.concatenate([dd[d] for d in ds])
                lo=max(1,len(raw)-N-len(dd[ds[-1]])+1);hi=min(len(raw)-N,len(dd[ds[0]])-1)
                if lo>hi:continue
                off=rng.randint(lo,hi)
                assert 0<off<len(dd[ds[0]]) and len(raw)-len(dd[ds[-1]])<off+N<=len(raw)
                chunk=raw[off:off+N]
                z.append(dict(mercado=m,inicio=str(ds[0]),fin=str(ds[-1]),offset=off,sesiones=52,
                      ticks=N,observados_52=len(raw),fuente=name,blob=blob,raw=chunk))
        candidates.setdefault(m,[]).extend(z)
        coverage.append(dict(mercado=m,fuente=name,desde=str(dates[0]),hasta=str(dates[-1]),sesiones=n_available,faltantes=len(miss),
                    ventanas_admisibles=len(z),huecos='|'.join(map(str,miss))))
    save('cobertura_nueva.csv',coverage)
    manifest=[];arrays={}
    for m in ('AAPL','AMD','META','NFLX'):
        z=sorted(candidates[m],key=lambda v:v['inicio'])
        for idx in np.linspace(0,len(z)-1,min(15,len(z)),dtype=int):
            row=z[idx].copy();raw=row.pop('raw');key=m+'_'+row['inicio']
            row['clave']=key; row['raw_sha256']=hashlib.sha256(raw.astype('<f8').tobytes()).hexdigest()
            manifest.append(row);arrays[key]=raw
        chosen=[r for r in manifest if r['mercado']==m]
        assert all(x['fin']<y['inicio'] for x,y in zip(chosen,chosen[1:]))
    save('bloques_nuevos.csv',manifest)
    save('bloques_iniciales43.csv',manifest)
    np.savez_compressed(OUT/'insumos_nuevos.npz',**arrays)
    print('calendar-only selection',[(m,len([r for r in manifest if r['mercado']==m])) for m in candidates],flush=True)
if __name__=='__main__':prepare(Path(sys.argv[1]))
