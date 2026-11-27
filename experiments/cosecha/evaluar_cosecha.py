"""Compara desarrollo y dos tandas cronológicas fijadas. Uso desde la raíz del repositorio."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from politicas import ROOT, CONTROLES, FAMILIAS, MODELOS, crear
from datos_reserva import reserva
from evaluacion import agrupar, escribir_csv, leer, simular

OUT = ROOT / "evidence/competition/cosecha"
CAUSALES = ("banda25", "banda50")


def evaluar(trabajo):
    m, raw, nombres = trabajo
    return [dict(clave=m["clave"], mercado=m["mercado"], inicio=m["inicio"], fin=m["fin"],
                 escala=m["escala"], piso_ticks=raw.count(1), techo_ticks=raw.count(255),
                 nombre=n, **simular(crear(n), raw)) for n in nombres]


def puntaje(w, ref):
    primas = sum(int(w>=meta)-int(ref>=meta) for meta in (15610, 23000))
    perdidas = int(w<10000)-int(ref<10000)
    return max(-5000, min(5000, w-ref)) + 1500*(primas-perdidas)


def clasificar(filas):
    bases = {(r["clave"],r["escala"]):r["patrimonio"] for r in filas if r["nombre"]=="SW1"}
    valores = {n:[] for n in MODELOS}
    for r in filas:
        if r["nombre"] in valores and r["escala"] in CAUSALES:
            valores[r["nombre"]].append(puntaje(r["patrimonio"], bases[r["clave"],r["escala"]]))
    ranking = []
    for familia, modelos in FAMILIAS.items():
        for n in modelos:
            assert len(valores[n])==50
            ranking.append(dict(familia=familia,nombre=n,puntos=round(mean(valores[n]),2)))
    ranking.sort(key=lambda r:-r["puntos"])
    elegidos = []
    for fila in ranking:
        if fila["familia"] not in {r["familia"] for r in elegidos}:
            elegidos.append(dict(fila,principal=int(not elegidos)))
    escribir_csv(OUT/"desarrollo/clasificacion.csv", ranking)
    escribir_csv(OUT/"seleccion.csv", elegidos)
    return elegidos


def main(etapa, procesos):
    if etapa=="desarrollo":
        nombres = CONTROLES+tuple(MODELOS)
    else:
        nombres = CONTROLES+tuple(r["nombre"] for r in leer(OUT/"seleccion.csv"))
    datos = [(m,raw,nombres) for m,raw in reserva(OUT/etapa) if etapa!="desarrollo" or m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for bloque in pool.map(evaluar,datos) for r in bloque]
    empresas,resumen=agrupar(filas)
    for raiz, tabla in (("rondas",filas),("empresas",empresas),("resumen",resumen)):
        escribir_csv(OUT/etapa/(raiz+".csv"),tabla)
    if etapa=="desarrollo":
        for r in clasificar(filas):
            print(r)
    else:
        for r in resumen:
            if r["escala"]=="banda25":
                print(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("desarrollo","validacion_a","validacion_b"))
    p.add_argument("--procesos",type=int,default=4)
    a=p.parse_args()
    main(a.etapa,a.procesos)
