"""Compara la cartera, las comisiones y la exposición de Ancla sobre los mismos bytes."""
from argparse import ArgumentParser
import csv
from statistics import median
import sys

from reglas_maestra import crear, NOMBRES, ROOT

sys.path.insert(0, str(ROOT / "experiments/ancla_entrada"))
from datos import controles, escribir_csv, panel
from reference import COMMISSION, INITIAL_CASH

OUT = ROOT / "evidence/competition/ancla_maestra"


def medir(raw, nombre, corte=None):
    trader = crear(nombre)
    a = trader.account
    pico = INITIAL_CASH
    caida = 0.0
    compras = ventas = pequenas = con_acciones = subidas = bajadas = 0
    anterior = raw[0]
    parcial = None
    for i, p in enumerate(raw):
        previas = a.shares
        movimiento = previas * (p - anterior)
        if movimiento > 0:
            subidas += movimiento
        elif movimiento < 0:
            bajadas += movimiento
        if previas:
            con_acciones += 1
        trader.receive(p)
        if a.shares > previas:
            compras += 1
            pequenas += a.shares - previas < 8
        elif a.shares < previas:
            ventas += 1
        patrimonio = a.cash + p * a.shares
        pico = max(pico, patrimonio)
        caida = max(caida, (pico-patrimonio)/pico)
        if i == corte:
            parcial = patrimonio
        anterior = p
    tarifas = COMMISSION * (compras + ventas)
    assert compras + ventas == a.orders
    assert INITIAL_CASH + subidas + bajadas - tarifas == patrimonio
    q, caja = divmod(INITIAL_CASH-COMMISSION, raw[0])
    return dict(patrimonio=patrimonio,parcial=parcial,caja=a.cash,acciones=a.shares,
                comprar_mantener=caja+q*raw[-1],compras=compras,ventas=ventas,
                compras_menores_8=pequenas,comision_compras=COMMISSION*compras,comision_total=tarifas,
                ganancia_en_alzas=subidas,perdida_en_bajas=bajadas,ticks_con_acciones=con_acciones,
                caida_pct=round(100*caida,2))


def comparar(filas, nombres=NOMBRES):
    resultado = []
    for escala in sorted({r["escala"] for r in filas}):
        grupo = [r for r in filas if r["escala"] == escala]
        base = {r["clave"]:r for r in grupo if r["regla"] == "SW1"}
        for nombre in nombres:
            casos = [r for r in grupo if r["regla"] == nombre]
            finales = [r["patrimonio"] for r in casos]
            cambios = [r["patrimonio"]-base[r["clave"]]["patrimonio"] for r in casos]
            resultado.append(dict(escala=escala,regla=nombre,rondas=len(casos),
                mediana=median(finales),delta_pareada=median(cambios),mejor=sum(d>0 for d in cambios),
                igual=cambios.count(0),peor=sum(d<0 for d in cambios),perdidas=sum(v<10000 for v in finales),
                al_menos_15610=sum(v>=15610 for v in finales),al_menos_23000=sum(v>=23000 for v in finales),
                caida_mediana_pct=median(r["caida_pct"] for r in casos),
                comision_compra_mediana=median(r["comision_compras"] for r in casos),
                comision_total_mediana=median(r["comision_total"] for r in casos),
                comision_total_max=max(r["comision_total"] for r in casos)))
    return resultado


def main(etapa):
    fuente = controles() if etapa == "control" else panel(etapa)
    with (OUT.parent / "ancla_cierre/rondas.csv").open(encoding="utf8") as f:
        previos = {(r["clave"],r["escala"]):r for r in csv.DictReader(f) if r["estrategia"]=="Ancla"}
    filas = []
    for m, raw in fuente:
        for nombre in NOMBRES:
            r = dict(**m, regla=nombre, **medir(raw,nombre))
            if nombre == "SW1" and etapa != "control":
                comp = previos[m["clave"],m["escala"]]
                assert r["patrimonio"] == int(comp["patrimonio"]) and r["comision_total"] == int(comp["comisiones"])
            filas.append(r)
    escribir_csv(OUT / (etapa+".csv"),filas)
    escribir_csv(OUT / ("resumen_"+etapa+".csv"),comparar(filas))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("etapa",choices=("diseno","evaluacion","control"))
    main(parser.parse_args().etapa)
