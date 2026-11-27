"""Reserva independiente. Usa únicamente el CSV de Tesla del ejemplo público de HistoricalData.net."""
from argparse import ArgumentParser
from datetime import date
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from datos import ANTERIOR, ESCALAS, OUT, escribir_csv, escribir_texto, huella, huella_archivo, leer, serializar
from estudiar import agrupar, evaluar_caso, finalistas, parear
from fuentes_feedback23 import sessions

SEED = 2026112424
ARCHIVO = "minute_by_symbol/TSLA_minute.csv"
FIRMA_CSV = "c837a8de97af8179e19b4ad31780a4c20691b390fc91bcd90c38137b8e3ce534"
FIRMA_ZIP = "3640e34b8de32d86a3e1fd83e68e99013e5c130f72ed3a93287a2b651b24f843"
FUENTE = "https://historicaldata.net/stocks.html?direct=1"


def series(ruta):
    if huella_archivo(ruta)!=FIRMA_ZIP:
        raise ValueError("Esta edición del ensayo requiere la muestra H2 2022 especificada.")
    with ZipFile(ruta) as z:
        manifest=json.loads(z.read("manifest.json"))
        registro=next(f for f in manifest["files"] if f["name"]==ARCHIVO)
        raw=z.read(ARCHIVO)
        assert len(raw)==registro["bytes"] and huella(raw)==FIRMA_CSV==registro["sha256"]
    df=pd.read_csv(io.BytesIO(raw),usecols=["timestamp","session","close","adj_close","volume","transactions"])
    df=df.loc[(df.session=="reg") & (df.transactions>0) & (df.volume>0)].copy()
    tiempos=pd.DatetimeIndex(pd.to_datetime(df.timestamp)).tz_localize("America/New_York")
    assert tiempos.is_monotonic_increasing and not tiempos.has_duplicates
    fechas=np.array(tiempos.date)
    cal=sessions(date(2022,7,1),date(2022,12,31))
    dias=sorted(cal)
    assert set(fechas)==set(dias)
    minuto=tiempos.hour*60+tiempos.minute
    assert np.all((minuto>=570) & (minuto<np.array([cal[d] for d in fechas])))
    idx={d:i for i,d in enumerate(dias)}
    ses=np.array([idx[d] for d in fechas])
    precios=df.adj_close.to_numpy(dtype=float)
    assert np.all(np.isfinite(precios) & (precios>0))
    antes=fechas<date(2022,8,25)
    assert np.max(np.abs(df.close.to_numpy()[antes]-3*precios[antes]))<0.001
    assert np.max(np.abs(df.close.to_numpy()[~antes]-precios[~antes]))<0.001

    previos=leer(ANTERIOR/"fechas_previas.csv")+leer(ANTERIOR/"fechas.csv")
    excluidos=[(r["inicio"][:10],r["fin"][:10]) for r in previos if r["mercado"]=="TSLA"]
    bloqueos=np.array([any(a<=d.isoformat()<=b for a,b in excluidos) for d in dias])
    acumulada=np.r_[0,np.cumsum(bloqueos)]
    empieza=np.searchsorted(ses,np.arange(len(dias)))
    candidatos=np.arange(len(precios)-20000+1)
    a=ses[candidatos]
    b=ses[candidatos+19999]
    filtro=(a>0)&(b-a==51)&(acumulada[b+1]==acumulada[a])
    rng=np.random.Generator(np.random.PCG64(SEED))
    datos=[]
    for trimestre in (3,4):
        d0=np.array([(d.month-1)//3+1 for d in dias])
        opciones=candidatos[filtro&(d0[a]==trimestre)&(d0[b]==trimestre)]
        if not len(opciones):
            continue
        s=int(rng.choice(opciones))
        fin=s+20000
        idx_ini=ses[s]
        ref=precios[empieza[idx_ini]-1]
        assert ses[empieza[idx_ini]-1]==idx_ini-1 and len(set(ses[s:fin]))==52
        tramo=precios[s:fin]
        clave="TSLA_H2_"+tiempos[s].strftime("%Y%m%d_%H%M")
        bajos,altos=np.min(tramo),np.max(tramo)
        escalas=[128+508*(tramo/ref-1),128+254*(tramo/ref-1),
                 100+155*(tramo-bajos)/(altos-bajos) if altos>bajos else np.full(len(tramo),128)]
        meta=dict(clave=clave,mercado="TSLA",inicio=tiempos[s].strftime("%Y-%m-%d %H:%M"),
            fin=tiempos[fin-1].strftime("%Y-%m-%d %H:%M"),sesiones=52,ticks=20000,
            fecha_ref=dias[idx_ini-1].isoformat(),candidatos=len(opciones),sha_ajustados=huella(tramo.astype("<f8").tobytes()))
        casos=[]
        for esc,vector in zip(ESCALAS,escalas):
            raw=np.clip(np.rint(vector),1,255).astype(np.uint8).tobytes()
            meta["sha_"+esc]=huella(raw)
            casos.append((dict(etapa="externa",clave=clave,mercado="TSLA",escala=esc,
                inicio=meta["inicio"],fin=meta["fin"],extremos=raw.count(1)+raw.count(255)),raw))
        datos.append((meta,casos))
    assert len(datos)==2 and datos[0][0]["fin"][:10]<datos[1][0]["inicio"][:10]
    return datos


def main(ruta):
    datos=series(ruta)
    escribir_csv(OUT/"externa_fechas.csv",[meta for meta,_ in datos])
    recibo=dict(fuente=FUENTE,zip_sha256=FIRMA_ZIP,csv=ARCHIVO,csv_sha256=FIRMA_CSV,
        fecha_sorteo="2026-11-24 America/Santiago",semilla=SEED,
        seleccion_sha256=huella_archivo(OUT/"seleccion.json"),fechas_sha256=huella_archivo(OUT/"externa_fechas.csv"),
        campo="adj_close",sesion="reg",zona="America/New_York")
    escribir_texto(OUT/"fuente_externa.json",serializar(recibo))
    nombres=finalistas()
    resultados=[r for _,casos in datos for caso in casos for r in evaluar_caso(caso,nombres)]
    escribir_csv(OUT/"externa_resultados.csv",resultados)
    escribir_csv(OUT/"resumen_externa.csv",agrupar(resultados))
    escribir_csv(OUT/"pares_externa.csv",parear(resultados))
    print([(meta["inicio"],meta["fin"]) for meta,_ in datos])
    print([(r["clave"],r["regla"],r["patrimonio"]) for r in resultados if r["escala"]=="banda25"])


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("zip",type=Path)
    main(parser.parse_args().zip)
