"""Reserva por calendario. Descarta toda sesión ya presente en las 127 ventanas."""
from argparse import ArgumentParser
from datetime import date
from pathlib import Path
import random
import numpy as np

from diagnostico import OUT, entradas
from historicos import N, MERCADOS, ESCALAS, tesla_ucsd
from datos import escribir_csv, leer, huella


def fuentes(carpeta, ucsd, tesla):
    import pandas as pd
    import pyarrow.parquet as pq
    from fuentes_feedback23 import fetch_sources
    from preparar import fuentes as fuentes_fijadas
    for m,nombre,df in fuentes_fijadas(carpeta,tesla):
        yield m,nombre,df.timestamp,df.close
    for m,nombre,_,t,p in fetch_sources(carpeta):
        if nombre in ("AAPL.parquet","NFLX.parquet"):
            yield m,nombre,t,p
    hist=OUT.parent/"mediana25_historica"
    for m in ("AAPL","NFLX","TSLA"):
        if m=="TSLA":
            f=tesla_ucsd(ucsd)
            nombre=ucsd.name
        else:
            archivo=hist/("ucsd_"+m+".csv.gz")
            f=pd.read_csv(archivo)
            nombre=archivo.name
        t=(pd.to_datetime(f.date)+pd.to_timedelta(569+f.minute,unit="min")).dt.tz_localize("America/New_York")
        yield m,nombre,t,f.close


def preparar(carpeta,ucsd,tesla):
    import pandas as pd
    import sys
    from diagnostico import ROOT
    sys.path.append(str(ROOT/"experiments/ancla_cierre"))
    from fuentes_feedback23 import sessions
    cal=sessions(date(2016,1,1),date(2026,11,24))
    dias=sorted(cal)
    fechas=np.array([d.isoformat() for d in dias])
    usados={m:np.zeros(len(dias),dtype=bool) for m in MERCADOS}
    for m,_ in entradas():
        usados[m["mercado"]] |= (fechas>=m["inicio"][:10]) & (fechas<=m["fin"][:10])
    rng=random.Random(2026112506)
    vectores,filas={},[]
    for m,nombre,t,p in fuentes(carpeta,ucsd,tesla):
        assert m in MERCADOS
        t=pd.DatetimeIndex(pd.to_datetime(t,utc=True)).tz_convert("America/New_York")
        p=np.asarray(p,dtype=float)
        reloj=t.hour*60+t.minute
        buenos=(reloj>=570)&(reloj<pd.Series(t.date).map(cal).to_numpy())&np.isfinite(p)&(p>0)
        idx=np.argsort(t.asi8[buenos])
        t,p=t[buenos][idx],p[buenos][idx]
        if not len(t):
            continue
        assert not t.has_duplicates
        ids=np.searchsorted(dias,t.date)
        c=np.bincount(ids,minlength=len(dias))
        limites=np.r_[0,np.cumsum(c)]
        for a in range(1,len(dias)-51):
            b=a+51
            if usados[m][a:b+1].any() or not c[a-1:b+1].all():
                continue
            primero=max(limites[a],limites[b]-N+1)
            ultimo=min(limites[a+1]-1,limites[b+1]-N)
            if primero>ultimo:
                continue
            s=rng.randint(int(primero),int(ultimo))
            tramo=p[s:s+N]
            ref=p[limites[a]-1]
            assert len(tramo)==N and len(set(ids[s:s+N]))==52 and ids[limites[a]-1]==a-1
            assert tramo.max()>tramo.min()
            precios=np.stack([np.clip(np.rint(x),1,255).astype(np.uint8) for x in
                (128+508*(tramo/ref-1),128+254*(tramo/ref-1),100+155*(tramo-tramo.min())/(tramo.max()-tramo.min()))])
            clave=m+"_"+t[s].strftime("%Y%m%d_%H%M")
            vectores[clave]=precios
            f=dict(clave=clave,mercado=m,fuente=nombre,inicio=t[s].isoformat(),fin=t[s+N-1].isoformat(),
                   fecha_ref=fechas[a-1],sesiones=52,ticks=N,sha_usd=huella(tramo.astype("<f8").tobytes()))
            f.update({"sha_"+esc:huella(v.tobytes()) for esc,v in zip(ESCALAS,precios)})
            filas.append(f)
            usados[m][a:b+1]=True
    np.savez_compressed(OUT/"reserva.npz",**vectores)
    escribir_csv(OUT/"fechas_adicionales.csv",filas)
    print("Ventanas nuevas", {m:sum(r["mercado"]==m for r in filas) for m in MERCADOS})


def entradas_nuevas():
    fechas=leer(OUT/"fechas_adicionales.csv")
    previas={(m["mercado"],m["inicio"][:10],m["fin"][:10]) for m,_ in entradas()}
    with np.load(OUT/"reserva.npz",allow_pickle=False) as datos:
        assert set(datos.files)=={r["clave"] for r in fechas}
        for r in fechas:
            m=r["mercado"]
            assert m in MERCADOS and int(r["sesiones"])==52 and int(r["ticks"])==N
            a,b=r["inicio"][:10],r["fin"][:10]
            assert all(m!=mm or a>bb or aa>b for mm,aa,bb in previas)
            previas.add((m,a,b))
            x=datos[r["clave"]]
            assert x.shape==(3,N) and x.dtype==np.uint8
            for esc,v in zip(ESCALAS,x):
                raw=v.tobytes()
                assert huella(raw)==r["sha_"+esc]
                yield dict(clave=r["clave"],mercado=m,inicio=r["inicio"],fin=r["fin"],escala=esc),raw


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("fuentes",type=Path)
    p.add_argument("ucsd",type=Path)
    p.add_argument("tesla",type=Path)
    args=p.parse_args()
    preparar(args.fuentes,args.ucsd,args.tesla)
