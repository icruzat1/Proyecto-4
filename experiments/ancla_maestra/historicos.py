"""Prepara o repite la comparación histórica de Ancla y sus dos reglas fijadas."""
from argparse import ArgumentParser
from datetime import date
from pathlib import Path
import random

import numpy as np

from medir import OUT, comparar, medir
from datos import (ESCALAS, controles, escribir_csv, escribir_texto, huella,
                   huella_archivo, leer, panel, serializar)
from reglas_maestra import crear

MERCADOS = ("NFLX", "AAPL", "TSLA", "AMD", "META")
REGLAS = ("SW1", "rebote", "tramos_rango")
SEMILLA = 20261125
N = 20000
GRUPOS = ("anteriores", "confirmacion", "tesla_2022")


def tesla_ucsd(archivo):
    from zipfile import ZipFile
    import pandas as pd
    if huella_archivo(archivo) != "e8e0b6d83dbc6fb345ddc6b2d4a2b3e9fe05a5117e4f6809f5245aad2155ebe0":
        raise ValueError("La huella del archivo UCSD difiere del manifiesto.")
    dias = []
    with ZipFile(archivo) as z:
        nombres = sorted(n for n in z.namelist() if n.startswith("nasdaq100/full/stock_data_GOOGLE/TSLA_") and n.endswith(".csv"))
        for nombre in nombres:
            with z.open(nombre) as entrada:
                dia = pd.read_csv(entrada, usecols=["0", "1", "5"]).apply(pd.to_numeric, errors="coerce")
            dia = dia[dia["0"].between(1,390) & dia["1"].gt(0) & dia["5"].gt(0)].copy()
            if dia["0"].duplicated().any():
                continue
            assert dia["0"].is_monotonic_increasing and (dia["0"] == dia["0"].astype(int)).all()
            dia["date"] = Path(nombre).stem.split("_")[-1]
            dias.append(dia.rename(columns={"0":"minute", "1":"close"}))
    return pd.concat(dias, ignore_index=True)


def preparar(ruta, grupo="confirmacion", ucsd=None):
    import pandas as pd
    from fuentes_feedback23 import sessions
    if grupo not in ("anteriores", "confirmacion"):
        raise ValueError(grupo)
    mercados = (("AMD", "META") if grupo == "anteriores"
                else ("AMD", "META", "AAPL", "NFLX", "TSLA"))
    arrays, fechas, omitidos = {}, [], []
    fuentes = {}
    for n, mercado in enumerate(mercados):
        rng = random.Random(SEMILLA + n)
        if grupo=="confirmacion" and mercado in ("AAPL","NFLX","TSLA"):
            hashes={"AAPL":"748d500e54e214e706bdc65ea758296c6df3475f75a2fbfca6a7d7071449e5ec",
                    "NFLX":"0e3dbb5528b8c60801d571df1329ff52e0064f4c9d8b9a53c6c1cd9bf9363c92"}
            if mercado == "TSLA":
                archivo = ucsd or ruta/"nasdaq100.zip"
                tabla = tesla_ucsd(archivo)
                fuentes[archivo.name] = huella_archivo(archivo)
            else:
                archivo = OUT.parent/"mediana25_historica"/("ucsd_"+mercado+".csv.gz")
                if huella_archivo(archivo) != hashes[mercado]:
                    raise ValueError("Fuente distinta para "+mercado)
                fuentes[archivo.name] = hashes[mercado]
                tabla = pd.read_csv(archivo)
            momento=pd.to_datetime(tabla.date)+pd.to_timedelta(569+tabla.minute,unit="min")
            tabla["timestamp"]=momento.dt.tz_localize("America/New_York")
            operaciones=np.ones(len(tabla),dtype=bool)  # CSV por activo, o volumen positivo ya filtrado en el ZIP.
            cal=sessions(date(2016,7,26),date(2017,4,28))
        else:
            hashes = {"AMD":"3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60",
                      "META":"52906b63cf817d7565cd7df9887abd7608acd2d7da2d931d28d38684a9fed4c0"}
            archivo = ruta / ("hf_"+mercado+".parquet")
            if huella_archivo(archivo)!=hashes[mercado]:
                raise ValueError("Fuente distinta para "+mercado)
            fuentes[archivo.name] = hashes[mercado]
            tabla = pd.read_parquet(archivo, columns=["ts","volume","close"]).rename(columns={"ts":"timestamp"})
            operaciones=tabla.volume.to_numpy()>0
            cal=(sessions(date(2016,1,1),date(2016,12,31)) if grupo=="confirmacion"
                 else sessions(date(2017,1,1),date(2021,12,31)))
        dias = sorted(cal)
        t = pd.DatetimeIndex(pd.to_datetime(tabla.timestamp, utc=True)).tz_convert("America/New_York")
        valores = tabla.close.to_numpy(dtype=float)
        reloj = t.hour*60 + t.minute
        ok = (operaciones & np.isfinite(valores) & (valores>0)
              & (reloj>=570) & (reloj<pd.Series(t.date).map(cal).to_numpy()))
        t, valores = t[ok], valores[ok]
        assert len(t) and t.is_monotonic_increasing and not t.has_duplicates
        ids = np.searchsorted(dias, t.date)
        por_dia = np.bincount(ids, minlength=len(dias))
        limites = np.r_[0, np.cumsum(por_dia)]
        for a in range(1, len(dias)-51, 52):
            b = a + 51
            inicio = max(limites[a], limites[b]-N+1)
            ultimo = min(limites[a+1]-1, limites[b+1]-N)
            if not np.all(por_dia[a-1:b+1]) or inicio>ultimo:
                omitidos.append(dict(mercado=mercado,inicio=str(dias[a]),fin=str(dias[b])))
                continue
            s = rng.randint(int(inicio),int(ultimo))
            tramo = valores[s:s+N]
            assert ids[s]==a and ids[s+N-1]==b and len(np.unique(ids[s:s+N]))==52
            ref = valores[limites[a]-1]
            bajo, alto = tramo.min(), tramo.max()
            assert alto>bajo and ref>0
            escalas = [128+508*(tramo/ref-1), 128+254*(tramo/ref-1),
                       100+155*(tramo-bajo)/(alto-bajo)]
            clave = mercado+"_"+t[s].strftime("%Y%m%d_%H%M")
            matriz = np.stack([np.clip(np.rint(e),1,255).astype(np.uint8) for e in escalas])
            arrays[clave] = matriz
            fila = dict(mercado=mercado,clave=clave,inicio=t[s].isoformat(),fin=t[s+N-1].isoformat(),
                        referencia=str(dias[a-1]),sesiones=52,ticks=N,primer_usd=float(tramo[0]),
                        mitad_usd=float(tramo[N//2-1]),ultimo_usd=float(tramo[-1]),
                        sha_usd=huella(tramo.astype("<f8").tobytes()))
            fila.update({"sha_"+esc:huella(precios.tobytes()) for esc,precios in zip(ESCALAS,matriz)})
            fechas.append(fila)
    assert {r["mercado"] for r in fechas}==set(mercados)
    procedencia = dict(fuente="syncster-data/historical-market-data",
                       revision="eff0dac55d843b3b83caec819efa213021a3e3e5", archivos=fuentes)
    if grupo == "confirmacion":
        procedencia["fuente_UCSD"] = "NASDAQ100, stock_data_GOOGLE, AAPL, NFLX y TSLA, minutos 1–390"
        previos = leer(OUT.parent/"ancla_cierre/fechas.csv") + leer(OUT/"fechas_anteriores.csv")
        assert all(not any(r["mercado"] == v["mercado"] and r["inicio"][:10] <= v["fin"][:10]
            and v["inicio"][:10] <= r["fin"][:10] for v in previos) for r in fechas)
    np.savez_compressed(OUT/(grupo+"_mercados.npz"), **arrays)
    escribir_csv(OUT/("fechas_"+grupo+".csv"), fechas)
    escribir_texto(OUT/("fuente_"+grupo+".json"),serializar(dict(**procedencia,semilla=SEMILLA,
                   zona="America/New_York",omitidos=omitidos)))
    print("Ventanas por empresa", {m:sum(r["mercado"]==m for r in fechas) for m in mercados}, flush=True)


def preparar_tesla(archivo):
    from tesla import series
    ventanas = series(archivo)
    fechas = [v for v, _ in ventanas]
    referencia = leer(OUT.parent/"ancla_entrada/externa_fechas.csv")
    assert [[f["clave"], *(f["sha_"+e] for e in ESCALAS)] for f in fechas] == [
        [f["clave"], *(f["sha_"+e] for e in ESCALAS)] for f in referencia]
    vectores = {meta["clave"]: np.stack([np.frombuffer(raw, dtype=np.uint8) for _, raw in casos])
                for meta, casos in ventanas}
    np.savez_compressed(OUT/"tesla_2022_mercados.npz", **vectores)
    escribir_csv(OUT/"fechas_tesla_2022.csv", fechas)


def reserva(grupo="confirmacion"):
    if grupo not in GRUPOS:
        raise ValueError(grupo)
    fechas = leer(OUT/("fechas_"+grupo+".csv"))
    if not fechas or any(r["mercado"] not in MERCADOS for r in fechas):
        raise ValueError("El archivo contiene un mercado ajeno a la competencia.")
    for mercado in sorted({r["mercado"] for r in fechas}):
        ventanas = sorted((r for r in fechas if r["mercado"]==mercado),key=lambda r:r["inicio"])
        assert ventanas and all(a["fin"][:10]<b["inicio"][:10] for a,b in zip(ventanas,ventanas[1:]))
    with np.load(OUT/(grupo+"_mercados.npz"), allow_pickle=False) as archivo:
        assert set(archivo.files)=={r["clave"] for r in fechas}
        for r in fechas:
            matriz=archivo[r["clave"]]
            assert matriz.dtype==np.uint8 and matriz.shape==(len(ESCALAS),N)
            for esc,vector in zip(ESCALAS,matriz):
                raw=vector.tobytes()
                assert min(raw)>=1 and huella(raw)==r["sha_"+esc]
                yield dict(etapa=grupo,mercado=r["mercado"],clave=r["clave"],escala=esc,
                           inicio=r["inicio"],fin=r["fin"],extremos=raw.count(1)+raw.count(255)),raw


def agrupados(filas, nombres=REGLAS):
    activos=sorted({r["mercado"] for r in filas})
    grupos=[("todas",filas), ("poco_recorte",[r for r in filas if r["extremos"]<=N//20])]
    grupos.extend((m,[r for r in filas if r["mercado"]==m]) for m in activos)
    resumen=[]
    for nombre, grupo in grupos:
        for r in comparar(grupo, nombres):
            casos=[f for f in grupo if f["escala"]==r["escala"] and f["regla"]==r["regla"]]
            saldos=[f["patrimonio"] for f in casos]
            resumen.append(dict(grupo=nombre, **r, saldo_minimo=min(saldos),
                                percentil10=round(float(np.percentile(saldos,10)),1),
                                supera_mantener=sum(f["patrimonio"]>f["comprar_mantener"] for f in casos)))
    return resumen


def evaluar(etapa):
    insumos=reserva(etapa) if etapa in GRUPOS else panel(etapa)
    filas=[dict(**m,regla=regla,**medir(raw,regla)) for m,raw in insumos for regla in REGLAS]
    if etapa not in GRUPOS:
        previos={(r["clave"],r["escala"],r["regla"]):r for r in leer(OUT/(etapa+".csv"))}
        for r in filas:
            if r["regla"] in ("SW1","rebote"):
                anterior=previos[r["clave"],r["escala"],r["regla"]]
                assert r["patrimonio"]==int(anterior["patrimonio"]) and r["comision_total"]==int(anterior["comision_total"])
    escribir_csv(OUT/("rango_"+etapa+".csv"),filas)
    escribir_csv(OUT/("resumen_rango_"+etapa+".csv"),agrupados(filas))


def control():
    resultados, meta = [], []
    for m,raw in controles():
        for regla in REGLAS:
            resultados.append(dict(**m, regla=regla, **medir(raw,regla)))
            if m["clave"]=="practica_meta":
                estrategia=crear(regla)
                for i,p in enumerate(raw):
                    previas=estrategia.account.shares
                    estrategia.receive(p)
                    if i in (17199,17200,19860,19999):
                        a=estrategia.account
                        meta.append(dict(regla=regla,tick=i,precio=p,acciones_previas=previas,
                                         acciones=a.shares,caja=a.cash,patrimonio=a.cash+p*a.shares,
                                         comisiones=5*a.orders))
    controles_fijos={"SW1":(11917,10774),"rebote":(10900,11330),"tramos_rango":(11104,12394)}
    for regla, esperados in controles_fijos.items():
        saldo={r["clave"]:r["patrimonio"] for r in resultados if r["regla"]==regla}
        assert (saldo["practica"],saldo["practica_meta"])==esperados
    escribir_csv(OUT/"rango_controles.csv",resultados)
    escribir_csv(OUT/"meta_por_tick.csv",meta)


if __name__=="__main__":
    ap=ArgumentParser(description=__doc__)
    comandos=ap.add_subparsers(dest="tarea", required=True)
    preparar_cli=comandos.add_parser("preparar")
    preparar_cli.add_argument("etapa", choices=GRUPOS)
    preparar_cli.add_argument("fuente", type=Path)
    preparar_cli.add_argument("--ucsd", type=Path, help="Archivo original nasdaq100.zip con los minutos de TSLA.")
    comandos.add_parser("evaluar").add_argument("etapa",choices=("diseno","evaluacion",*GRUPOS))
    comandos.add_parser("controles")
    args=ap.parse_args()
    if args.tarea=="preparar":
        if args.etapa=="tesla_2022":
            preparar_tesla(args.fuente)
        else:
            preparar(args.fuente, args.etapa, args.ucsd)
    elif args.tarea=="controles":
        control()
    else:
        evaluar(args.etapa)
