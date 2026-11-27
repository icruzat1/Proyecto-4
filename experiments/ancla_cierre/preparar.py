"""Sorteo previo al cálculo de estrategias; los bytes y fechas quedan en evidencia."""
import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd

from candidato import ROOT

OUT = ROOT / 'evidence/competition/ancla_cierre'
BASE = OUT.parent
MERCADOS = ('AAPL','AMD','META','NFLX','TSLA')
N = 20000
SEMILLA = 2026112423
ESCALAS = ('banda25','banda50','extremos100')
SHA = {
    'panel.parquet': '9b60b62251d48fa7202910a945e06bbcffb7d24ecab5e882279962e89f79dd93',
    'hf_AMD.parquet': '3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60',
    'hf_META.parquet': '52906b63cf817d7565cd7df9887abd7608acd2d7da2d931d28d38684a9fed4c0',
    'TSLA_1m.csv': 'dcd56b3968c09730533510da9ec575d10eb145afb5e942de5dac3599d6e29add',
    'aapl.csv.gz':'74fdf11b3ba87e542d3712bf6745678840cae324d11dae39334f7cdf8715f03b',
    'feb_aapl.csv.gz':'fa97622b4062856c92fe7e066f1bfe67c786e918a82614bd74cace6cd6de7dd0',
}


def comprobar(f):
    if sha256(f.read_bytes()).hexdigest() != SHA[f.name]:
        raise ValueError('Fuente distinta de la fijada: '+f.name)
    return f


def guardar(n, datos):
    with (OUT/n).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(datos[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(datos)


def previas():
    p=OUT/'fechas_previas.csv'
    if p.exists():
        with p.open(newline='') as f:
            return list(csv.DictReader(f))
    rangos=set()
    for f in sorted(BASE.rglob('*.csv')):
        if OUT in f.parents:
            continue
        with f.open(encoding='utf-8-sig',newline='') as fd:
            it=csv.DictReader(fd)
            if not {'mercado','inicio','fin'}.issubset(it.fieldnames or []):
                continue
            for row in it:
                m,a,b=row['mercado'],row['inicio'][:10],row['fin'][:10]
                if m not in MERCADOS or len(a)!=10 or len(b)!=10 or not a[:4].isdigit() or b<'2022' or a>b:
                    continue
                date.fromisoformat(a)
                date.fromisoformat(b)
                rangos.add((m,a,b))
    # Episodios cuyo código de contraste identifica explícitamente empresa y fechas.
    rangos.update([('AMD','2022-01-03','2022-04-19'),('META','2022-02-23','2022-05-09')])
    rows=[dict(mercado=m,inicio=a,fin=b) for m,a,b in sorted(rangos)]
    guardar(p.name,rows)
    return rows


def fuentes(carpeta, tesla):
    import pyarrow.parquet as pq
    panel=pq.read_table(comprobar(carpeta/'panel.parquet'),
                        columns=['symbol','timestamp','close','volume']).to_pandas()
    for m in ('AAPL','NFLX'):
        f=panel.loc[(panel.symbol==m)&(panel.volume>0),['timestamp','close']]
        yield m,'panel.parquet',f
    for m in ('AMD','META'):
        name='hf_'+m+'.parquet'
        f=pq.read_table(comprobar(carpeta/name),columns=['ts','close','volume']).to_pandas()
        yield m,name,f.loc[f.volume>0,['ts','close']].rename(columns={'ts':'timestamp'})
    f=pd.read_csv(comprobar(tesla))
    yield 'TSLA',tesla.name,f.loc[f.volume>0,['datetime','close']].rename(columns={'datetime':'timestamp'})
    a=[pd.read_csv(comprobar(path)) for path in
       (BASE/'mediana25_historica/feb_aapl.csv.gz',BASE/'ventanas_52/aapl.csv.gz')]
    yield 'AAPL','feb_aapl.csv.gz + aapl.csv.gz',pd.concat(a,ignore_index=True).rename(columns={'utc':'timestamp'})


def bloques_nuevos(posibles, ids, rng):
    # Elegir el mejor número de intervalos tras reintentos: solo se observa el calendario.
    mejor=[]
    for _ in range(100):
        libres=posibles
        seleccion=[]
        while len(libres):
            s=int(libres[rng.integers(len(libres))])
            seleccion.append(s)
            libres=libres[(ids[libres+N-1]<ids[s]) | (ids[libres]>ids[s+N-1])]
        if len(seleccion)>len(mejor):
            mejor=seleccion
    return sorted(mejor)


def main(carpeta,tesla):
    from fuentes_feedback23 import sessions

    OUT.mkdir(parents=True,exist_ok=True)
    prev=previas()
    cal=sessions(date(2021,12,1),date(2026,11,24))
    dias=sorted(cal)
    mapa={d:i for i,d in enumerate(dias)}
    fechas=np.array([d.isoformat() for d in dias])
    trimestre=np.array([d.year*4+(d.month-1)//3 for d in dias])
    manifiesto, arrays, cobertura=[],{},[]
    for m,source,f in fuentes(carpeta,tesla):
        rng=np.random.Generator(np.random.PCG64(SEMILLA+MERCADOS.index(m)))
        t=pd.to_datetime(f.timestamp,utc=True).dt.tz_convert('America/New_York')
        datecol=t.dt.date
        minute=t.dt.hour*60+t.dt.minute
        mask=(minute>=570)&(minute<datecol.map(cal))&np.isfinite(f.close)&(f.close>0)
        idx=t[mask].reset_index(drop=True)
        assert len(idx) and idx.is_monotonic_increasing and not idx.duplicated().any(),(m,source)
        prices=f.close[mask].to_numpy(dtype=float)
        ids=datecol[mask].map(mapa).to_numpy(dtype=int)
        length=np.bincount(ids,minlength=len(dias))
        missing=np.r_[0,np.cumsum(length==0)]
        begins=np.searchsorted(ids,np.arange(len(dias)))
        blackout=np.zeros(len(dias),dtype=bool)
        for row in prev:
            if row['mercado']==m:
                blackout|=(fechas>=row['inicio'])&(fechas<=row['fin'])
        bad=np.r_[0,np.cumsum(blackout)]
        p=np.arange(len(ids)-N+1,dtype=int)
        first,last=ids[p],ids[p+N-1]
        ok=((last-first==51) & (first>0) & (length[np.maximum(first-1,0)]>0)
            & (missing[last+1]==missing[first]) & (fechas[first]>='2022-01-01'))
        p=p[ok]
        frescos=p[(fechas[ids[p]]>='2024-01-01')&(bad[ids[p+N-1]+1]==bad[ids[p]])]
        elegidos=[(s,'reserva') for s in bloques_nuevos(frescos,ids,rng)]
        ocupados=np.zeros(len(dias),dtype=bool)
        for s,_ in elegidos:
            ocupados[ids[s]:ids[s+N-1]+1]=True
        cargos=np.r_[0,np.cumsum(ocupados)]
        for q in np.unique(trimestre[ids[p]]):
            a,b=ids[p],ids[p+N-1]
            posibles=p[(trimestre[a]==q)&(trimestre[b]==q)&(cargos[b+1]==cargos[a])]
            if len(posibles):
                s=int(posibles[rng.integers(len(posibles))])
                grupo='2022-23' if fechas[ids[s]]<'2024' else 'posterior'
                elegidos.append((s,grupo))
        anterior=-1
        for s,grupo in sorted(elegidos):
            a,b=ids[s],ids[s+N-1]
            assert a>anterior and b-a==51 and len(set(ids[s:s+N]))==52
            anterior=b
            raw=prices[s:s+N]
            prevclose=prices[begins[a]-1]
            assert ids[begins[a]-1]==a-1
            mk=lambda vals:np.clip(np.rint(vals),1,255).astype(np.uint8)
            hi,lo=raw.max(),raw.min()
            retrospectiva=mk(100+155*(raw-lo)/(hi-lo)) if hi>lo else np.full(N,128,dtype=np.uint8)
            vec=np.stack((mk(128+508*(raw/prevclose-1)),mk(128+254*(raw/prevclose-1)),retrospectiva))
            key=m+'_'+idx.iloc[s].strftime('%Y%m%d_%H%M')
            assert key not in arrays
            arrays[key]=vec
            row=dict(clave=key,mercado=m,grupo=grupo,fuente=source,
                     inicio=idx.iloc[s].strftime('%Y-%m-%d %H:%M'),fin=idx.iloc[s+N-1].strftime('%Y-%m-%d %H:%M'),
                     sesiones=52,ticks=N,sesiones_previas=int(bad[b+1]-bad[a]),fecha_ref=fechas[a-1],
                     cierre_anterior=prevclose,primer_usd=raw[0],ultimo_usd=raw[-1],
                     sha_reales=sha256(raw.astype('<f8').tobytes()).hexdigest())
            for k,n in enumerate(ESCALAS):
                row['sha_'+n]=sha256(vec[k].tobytes()).hexdigest()
                row['extremos_'+n]=int(np.count_nonzero((vec[k]==1)|(vec[k]==255)))
            manifiesto.append(row)
        cobertura.append(dict(mercado=m,fuente=source,primer_minuto=str(idx.iloc[0]),ultimo_minuto=str(idx.iloc[-1]),
            minutos=len(idx),minutos_inicio_admisibles=len(p),minutos_inicio_reserva=len(frescos),
            rondas=len(elegidos),reservadas=sum(g=='reserva' for _,g in elegidos)))
    for m in MERCADOS:
        z=sorted((r for r in manifiesto if r['mercado']==m),key=lambda r:r['inicio'])
        assert z and all(a['fin'][:10]<b['inicio'][:10] for a,b in zip(z,z[1:])),m
    assert all(not r['sesiones_previas'] for r in manifiesto if r['grupo']=='reserva')
    guardar('fechas.csv',manifiesto)
    guardar('cobertura.csv',cobertura)
    np.savez_compressed(OUT/'precios.npz',**arrays)
    print(json.dumps(cobertura,ensure_ascii=False,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquets',type=Path)
    parser.add_argument('tesla',type=Path)
    args=parser.parse_args()
    main(args.parquets,args.tesla)
