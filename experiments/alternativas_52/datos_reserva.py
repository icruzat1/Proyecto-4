"""Sortea cinco intervalos disjuntos por mercado sin mirar precios ni retornos."""
import argparse
from bisect import bisect_left
from datetime import date
from hashlib import sha1
import json
import random
from pathlib import Path

import numpy as np

from evaluacion import OUT, MERCADOS, ESCALAS
from datos import escribir_csv, huella, huella_archivo, leer
from fuentes_feedback23 import sessions

SEMILLA = 2026112501
N = 20000
FUENTES = {
    "AAPL": ("panel", "9b60b62251d48fa7202910a945e06bbcffb7d24ecab5e882279962e89f79dd93"),
    "NFLX": ("panel", "9b60b62251d48fa7202910a945e06bbcffb7d24ecab5e882279962e89f79dd93"),
    "AMD": ("amd", "3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60"),
    "META": ("meta", "52906b63cf817d7565cd7df9887abd7608acd2d7da2d931d28d38684a9fed4c0"),
    "TSLA": ("tesla", "c1dbed2c65cf508b9c5790391b35f5948725c8f2a937f0d73d4f06ddf6e87394"),
}


def cinco_disjuntas(inicios, rng):
    """Cuenta conjuntos admisibles para sortear uniformemente conjuntos de cinco."""
    saltos=[bisect_left(inicios,a+52) for a in inicios]
    n=len(inicios)
    maneras=[[1,0,0,0,0,0] for _ in range(n+1)]
    for i in reversed(range(n)):
        for k in range(1,6):
            maneras[i][k]=maneras[i+1][k]+maneras[saltos[i]][k-1]
    if not maneras[0][5]:
        raise ValueError("La fuente no contiene cinco intervalos sin solapamiento.")
    j,k=0,5
    elegidas=[]
    while k:
        incluir=maneras[saltos[j]][k-1]
        if rng.randrange(maneras[j][k])<incluir:
            elegidas.append(inicios[j])
            j=saltos[j]
            k-=1
        else:
            j+=1
    return elegidas


def preparar(args):
    import pandas as pd
    import pyarrow.parquet as pq
    hasta=getattr(args,"hasta",None) or date(2026,11,24)
    cal=sessions(date(args.desde.year-1,12,1),hasta)
    excluidos={empresa:[] for empresa in MERCADOS}
    for manifiesto in args.excluir:
        for fila in leer(manifiesto):
            excluidos[fila["mercado"]].append((date.fromisoformat(fila["inicio"][:10]),
                                               date.fromisoformat(fila["fin"][:10])))
    dias=sorted(cal)
    formas={}
    archivos=[]
    for nombre,esperada in set(FUENTES.values()):
        archivo=getattr(args,nombre)
        with archivo.open("rb") as f:
            if f.read(4)!=b"PAR1":
                raise ValueError("Firma Parquet inválida en "+archivo.name)
            f.seek(-4,2)
            if f.read(4)!=b"PAR1":
                raise ValueError("Firma Parquet inválida en "+archivo.name)
        if huella_archivo(archivo)!=esperada:
            raise ValueError("La huella del archivo no coincide: "+archivo.name)
        pf=pq.ParquetFile(archivo,arrow_extensions_enabled=False,page_checksum_verification=True)
        esquema={c.name:str(c.type) for c in pf.schema_arrow}
        tipo_ts="timestamp[ns, tz=UTC]" if nombre=="panel" else "timestamp[us, tz=UTC]"
        ts="timestamp" if nombre=="panel" else "ts"
        extras=("trade_count","vwap") if nombre=="panel" else ()
        forma={"symbol":"string" if nombre=="panel" else "large_string",ts:tipo_ts,
               **{s:"double" for s in ("open","high","low","close","volume",*extras)}}
        if esquema!=forma or set(pf.metadata.metadata or {})- {b"ARROW:schema",b"pandas"}:
            raise ValueError("Esquema o metadatos inesperados en "+archivo.name)
        formas[nombre]=set(esquema)
        if nombre=="panel":
            origen="https://github.com/SabineRiffel/Project-Trading/blob/d363f1d2e4fb3fc43880cc88609911199b142bf1/data/stock_data.parquet"
            contenido=archivo.read_bytes()
            blob=sha1(b"blob "+str(len(contenido)).encode()+b"\0"+contenido).hexdigest()
            if blob!="adb74908fce8c032150c46df6a2c443e36853abd":
                raise ValueError("Identificador Git del panel inesperado.")
        else:
            ticker=dict(tesla="TSLA",amd="AMD",meta="META")[nombre]
            origen=("https://huggingface.co/datasets/syncster-data/historical-market-data/blob/"
                    "eff0dac55d843b3b83caec819efa213021a3e3e5/data/stocks/1m/"
                    +ticker[0]+"/"+ticker+".parquet")
        archivos.append(dict(archivo=archivo.name,origen=origen,sha256=esperada,bytes=archivo.stat().st_size,
                             filas=pf.metadata.num_rows,esquema=esquema))


    vectores,fechas=[],[]
    for empresa in MERCADOS:
        nombre,firma=FUENTES[empresa]
        archivo=getattr(args,nombre)
        col="timestamp" if nombre=="panel" else "ts"
        assert {"symbol",col,"close","volume"}<=formas[nombre]
        f=pq.read_table(archivo,columns=[col,"symbol","close","volume"],
                        filters=[("symbol","=",empresa)],arrow_extensions_enabled=False,
                        page_checksum_verification=True).to_pandas()
        assert set(f.symbol.unique())=={empresa}
        t=pd.DatetimeIndex(pd.to_datetime(f[col],utc=True)).tz_convert("America/New_York")
        p=f.close.to_numpy(dtype=float)
        reloj=t.hour*60+t.minute
        valido=((reloj>=570)&(reloj<pd.Series(t.date).map(cal).to_numpy())&
                np.isfinite(p)&(p>0)&(f.volume.to_numpy()>0))
        t,p=t[valido],p[valido]
        assert t.is_monotonic_increasing and not t.has_duplicates
        ids=np.searchsorted(dias,t.date)
        cantidades=np.bincount(ids,minlength=len(dias))
        limites=np.r_[0,np.cumsum(cantidades)]
        candidatos={}
        for a in range(1,len(dias)-51):
            b=a+51
            if dias[a]<args.desde or not cantidades[a-1:b+1].all():
                continue
            if any(ini<=dias[b] and dias[a]<=fin for ini,fin in excluidos[empresa]):
                continue
            lo=int(max(limites[a],limites[b]-N+1))
            hi=int(min(limites[a+1]-1,limites[b+1]-N))
            if lo<=hi:
                candidatos[a]=(lo,hi)
        rng=random.Random(f"{args.semilla}/{empresa}")
        for a in cinco_disjuntas(sorted(candidatos),rng):
            s=rng.randint(*candidatos[a])
            x=p[s:s+N]
            assert len(x)==N and len(set(ids[s:s+N]))==52 and ids[s+N-1]==a+51
            ref=float(p[limites[a]-1])
            cambio=x/ref-1
            assert x.max()>x.min()
            escalas=(128+508*cambio,128+254*cambio,100+155*(x-x.min())/(x.max()-x.min()))
            mat=np.stack([np.clip(np.rint(z),1,255).astype(np.uint8) for z in escalas])
            clave=empresa+"_"+t[s].strftime("%Y%m%d_%H%M")
            vectores.append((clave,mat))
            fila=dict(clave=clave,mercado=empresa,inicio=t[s].isoformat(),fin=t[s+N-1].isoformat(),
                      fecha_ref=dias[a-1].isoformat(),cierre_previo_usd=ref,semilla=args.semilla,
                      sesiones=52,ticks=N,fechas_admisibles=len(candidatos),fuente=archivo.name,
                      sha_fuente=firma,sha_usd=huella(x.astype("<f8").tobytes()))
            fila.update({"sha_"+e:huella(v.tobytes()) for e,v in zip(ESCALAS,mat)})
            if args.excluir or args.desde!=date(2024,1,1):
                fila["desde"]=args.desde.isoformat()
                fila["manifiestos_excluidos"]=" ".join(huella_archivo(f) for f in args.excluir)
            if getattr(args,"hasta",None):
                fila["hasta"]=hasta.isoformat()
            fechas.append(fila)
    dest=args.destino
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/"sorteo25.csv").exists() and (dest/"sorteo25.npz").exists():
        if leer(dest/"sorteo25.csv")[0]["semilla"]!=str(args.semilla):
            raise ValueError("Elige otro directorio para un sorteo con otra semilla.")
    (dest/"procedencia.json").write_text(json.dumps(sorted(archivos,key=lambda a:a["archivo"]),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    escribir_csv(dest/"sorteo25.csv",fechas)
    np.savez_compressed(dest/"sorteo25.npz",**dict(vectores))
    assert len(list(reserva(dest)))==75
    print("25 fechas, 5 por empresa, 52 sesiones y 20.000 ticks en cada una.")


def reserva(destino=OUT):
    rows=leer(destino/"sorteo25.csv")
    assert len(rows)==len({r["clave"] for r in rows})==25
    for emp in MERCADOS:
        fechas=sorted((r["inicio"][:10],r["fin"][:10]) for r in rows if r["mercado"]==emp)
        assert len(fechas)==5 and all(a[1]<b[0] for a,b in zip(fechas,fechas[1:]))
    with np.load(destino/"sorteo25.npz",allow_pickle=False) as z:
        assert set(z.files)=={r["clave"] for r in rows}
        for r in rows:
            assert r["inicio"][:10]>=r.get("desde","2024-01-01")>="2022-01-01" and int(r["ticks"])==N and int(r["sesiones"])==52
            if r.get("hasta"):
                assert r["fin"][:10]<=r["hasta"]
            m=z[r["clave"]]
            assert m.shape==(3,N) and m.dtype==np.uint8
            for e,v in zip(ESCALAS,m):
                raw=v.tobytes()
                assert min(raw)>=1 and huella(raw)==r["sha_"+e]
                yield dict(r,escala=e),raw


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for clave in ("tesla","amd","meta","panel"):
        parser.add_argument("--"+clave,type=Path,required=True)
    parser.add_argument("--destino",type=Path,default=OUT)
    parser.add_argument("--semilla",type=int,default=SEMILLA)
    parser.add_argument("--desde",type=date.fromisoformat,default=date(2024,1,1))
    parser.add_argument("--hasta",type=date.fromisoformat,help="Último día admisible para cerrar el intervalo")
    parser.add_argument("--excluir",type=Path,action="append",default=[],help="Manifiesto de fechas previas por empresa")
    args=parser.parse_args()
    if args.desde<date(2022,1,1):
        parser.error("El primer día admisible es 2022-01-01.")
    if args.hasta and args.hasta < args.desde:
        parser.error("La fecha final debe ser igual o posterior al inicio.")
    preparar(args)
