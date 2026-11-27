"""Selecciona solo en 2022–23 y después evalúa dos finalistas fijadas por huella."""
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np

from datos import (ANTERIOR, ESCALAS, OUT, controles, escribir_csv, escribir_texto, huella,
                   huella_archivo, leer, panel, serializar)
from reglas import AnclaCierre, AnclaEntrada, BASE, ROOT, catalogo
sys.path.insert(0, str(ROOT/"experiments/senales"))
from evaluar import contabilizar

REGLAS = catalogo()


def evaluar_caso(caso, nombres):
    meta, raw = caso
    filas = []
    for nombre in nombres:
        trader = AnclaCierre() if nombre == BASE.nombre else AnclaEntrada(REGLAS[nombre])
        tape = bytearray()
        maximo = 10000
        for precio in raw:
            tape.append(trader.receive(precio))
            maximo = max(maximo, trader.account.cash+trader.account.shares*precio)
        c,q,n,dd = contabilizar(raw, bytes(tape))
        assert (c,q,n) == (trader.account.cash,trader.account.shares,trader.account.orders)
        filas.append(dict(**meta, regla=nombre, familia=REGLAS[nombre].familia, patrimonio=c+q*raw[-1],
                          caja=c, acciones=q, ordenes=n, comisiones=n*5, caida_pct=dd, maximo=maximo,
                          asegurado=int(q==0 and c>=23000), sha_ordenes=huella(tape)))
    return filas


def evaluar(casos, nombres, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return [r for grupo in pool.map(partial(evaluar_caso,nombres=nombres), casos, chunksize=2) for r in grupo]


def comprobar_base(filas):
    anteriores = {(r["clave"],r["escala"]):r for r in leer(ANTERIOR/"rondas.csv")
                  if r["estrategia"]=="Ancla confirmada"}
    for r in filas:
        if r["regla"] != BASE.nombre:
            continue
        original=anteriores[r["clave"],r["escala"]]
        assert (r["sha_ordenes"],r["patrimonio"],r["ordenes"]) == (
            original["sha_ordenes"],int(original["patrimonio"]),int(original["ordenes"]))


def estadisticas(valores):
    finales=[v["patrimonio"] for v in valores]
    return dict(rondas=len(valores), metas=sum(n>=23000 for n in finales),
                perdidas=sum(n<10000 for n in finales), mediana=median(finales),
                p10=round(float(np.percentile(finales,10)),1), minimo=min(finales),
                caida_med=round(median(v["caida_pct"] for v in valores),3),
                caida_max=round(max(v["caida_pct"] for v in valores),3),
                ordenes_med=median(v["ordenes"] for v in valores))


def agrupar(filas):
    grupos=defaultdict(list)
    for r in filas:
        for etiqueta in {"todos", r["mercado"]}:
            grupos[r["escala"],etiqueta,r["regla"]].append(r)
        if r["extremos"]<=1000:
            grupos[r["escala"],"hasta5pct",r["regla"]].append(r)
    return [dict(escala=esc,grupo=grupo,regla=nombre,**estadisticas(valores))
            for (esc,grupo,nombre),valores in sorted(grupos.items())]


def elegir(resumen):
    tabla={(r["escala"],r["regla"]):r for r in resumen if r["grupo"]=="todos"}
    def puntuar(nombre):
        a,b,c=[tabla[e,nombre] for e in ESCALAS]
        originales=[tabla[e,BASE.nombre] for e in ESCALAS]
        admisible=(a["metas"]>=originales[0]["metas"] and a["perdidas"]<=originales[0]["perdidas"]
                   and all(r["perdidas"]<=o["perdidas"]+2 for r,o in zip((b,c),originales[1:])))
        # sorted ascendente, con nombre como desempate estable.
        orden=(not admisible,-min(a["metas"],b["metas"],c["metas"]),-a["metas"],
               -(b["metas"]+c["metas"]),a["perdidas"],-a["p10"],-a["mediana"],nombre)
        return orden
    elegidas={}
    for familia in ("entrada","ciclo"):
        nombres=[r.nombre for r in REGLAS.values() if r.familia==familia]
        ganador=min(nombres,key=puntuar)
        elegidas[familia]=dict(nombre=ganador,admisible_diseno=not puntuar(ganador)[0])
    return elegidas


def firmas():
    archivos=[Path(__file__),Path(__file__).with_name("reglas.py"),Path(__file__).with_name("datos.py"),
              Path(__file__).with_name("protocolo.md"),ROOT/"strategy/ancla.py",ROOT/"strategy/reference.py",
              ROOT/"experiments/ancla_cierre/candidato.py",ROOT/"experiments/senales/evaluar.py",
              ANTERIOR/"fechas.csv",ANTERIOR/"precios.npz",OUT/"diseno.csv"]
    return {p.relative_to(ROOT).as_posix():huella_archivo(p) for p in archivos}


def disenar(workers):
    filas=evaluar(panel("diseno"),tuple(REGLAS),workers)
    assert len(filas)==32*3*25
    comprobar_base(filas)
    resumen=agrupar(filas)
    escribir_csv(OUT/"diseno.csv",filas)
    escribir_csv(OUT/"resumen_diseno.csv",resumen)
    seleccion=dict(corte="2024-01-01",elegidas=elegir(resumen),firmas=firmas())
    texto=serializar(seleccion)
    ruta=OUT/"seleccion.json"
    if ruta.exists() and ruta.read_text(encoding="utf-8")!=texto:
        raise RuntimeError("La elección fijada difiere de la nueva ejecución. Revise las entradas.")
    escribir_texto(ruta,texto)
    print(serializar(seleccion["elegidas"]),flush=True)


def finalistas():
    seleccion=json.loads((OUT/"seleccion.json").read_text(encoding="utf-8"))
    assert firmas()==seleccion["firmas"]
    elegidas=[e["nombre"] for e in seleccion["elegidas"].values()]
    controles_regla=set()
    for n in elegidas:
        r=REGLAS[n]
        if r.rebote:
            controles_regla.add(f"G{r.rebote}")
        if r.rebote and r.octavos:
            controles_regla.add(f"T{r.reserva}-{r.octavos}")
    return [BASE.nombre, *dict.fromkeys(elegidas+sorted(controles_regla))]


def parear(filas):
    base={(v["escala"],v["clave"]):v for v in filas if v["regla"]==BASE.nombre}
    celdas=defaultdict(list)
    for f in filas:
        if f["regla"]==BASE.nombre:
            continue
        orig=base[f["escala"],f["clave"]]
        for grupo in {"todos",f["mercado"]}:
            celdas[f["escala"],grupo,f["regla"]].append((f["patrimonio"],orig["patrimonio"]))
        if f["extremos"]<=1000:
            celdas[f["escala"],"hasta5pct",f["regla"]].append((f["patrimonio"],orig["patrimonio"]))
    datos=[]
    for (esc,grupo,nombre),parejas in sorted(celdas.items()):
        datos.append(dict(escala=esc,grupo=grupo,regla=nombre,rondas=len(parejas),
            mejora=sum(x>y for x,y in parejas),empata=sum(x==y for x,y in parejas),
            empeora=sum(x<y for x,y in parejas),nuevas_metas=sum(x>=23000>y for x,y in parejas),
            metas_perdidas=sum(y>=23000>x for x,y in parejas),perdidas_evitadas=sum(y<10000<=x for x,y in parejas),
            nuevas_perdidas=sum(x<10000<=y for x,y in parejas),mediana_dif=median(x-y for x,y in parejas)))
    return datos


def validar(workers):
    nombres=finalistas()
    filas=evaluar(panel("evaluacion"),nombres,workers)
    assert len(filas)==35*3*len(nombres)
    comprobar_base(filas)
    controles_fijos=evaluar(controles(),nombres,workers)
    comprobar_base(controles_fijos)
    escribir_csv(OUT/"evaluacion.csv",filas)
    escribir_csv(OUT/"resumen_evaluacion.csv",agrupar(filas))
    escribir_csv(OUT/"pares_evaluacion.csv",parear(filas))
    escribir_csv(OUT/"controles.csv",controles_fijos)
    print([(r["regla"],r["metas"],r["perdidas"],r["mediana"]) for r in agrupar(filas)
           if r["escala"]=="banda25" and r["grupo"]=="todos"], flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("fase",choices=("disenar","validar"))
    parser.add_argument("--procesos",type=int,default=4)
    args=parser.parse_args()
    if args.procesos<1:
        parser.error("--procesos debe ser al menos 1")
    (disenar if args.fase=="disenar" else validar)(args.procesos)
