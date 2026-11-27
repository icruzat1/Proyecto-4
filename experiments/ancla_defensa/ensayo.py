"""Elige en el tramo anterior a 2024 y repite la regla fija sobre las demás fechas."""
from argparse import ArgumentParser
from collections import defaultdict
from statistics import mean, median

from atribuir import OUT, conocidas, escribir_csv, leer, simular
from defensa import AnclaDefensa, REGLAS
from seguimiento import fabricar
from historicos import MERCADOS, ESCALAS

BASES = ("SW1", "seis_alza")


def resumir(filas):
    grupos = defaultdict(list)
    for r in filas:
        grupos[r["grupo"], r["escala"], r["regla"], r["mercado"]].append(r)
    empresas = []
    por_panel = defaultdict(list)
    for (grupo, escala, regla, mercado), rs in grupos.items():
        saldos = [r["patrimonio"] for r in rs]
        row = dict(grupo=grupo, escala=escala, regla=regla, mercado=mercado, n=len(rs),
                   mediana=median(saldos), pierden=sum(v<10000 for v in saldos),
                   meta15=sum(v>=15610 for v in saldos), meta23=sum(v>=23000 for v in saldos),
                   caida=median(r["caida_pct"] for r in rs),
                   ordenes=median(r["ordenes"] for r in rs))
        empresas.append(row)
        por_panel[grupo, escala, regla].append(row)
    panel = []
    for (grupo, escala, regla), emp in por_panel.items():
        rs = [r for r in filas if (r["grupo"],r["escala"],r["regla"]) == (grupo,escala,regla)]
        obj = dict(grupo=grupo,escala=escala,regla=regla,n=len(rs),empresas=len(emp),
                   mediana=median(r["patrimonio"] for r in rs),caida=median(r["caida_pct"] for r in rs),
                   mediana_equilibrada=round(mean(a["mediana"] for a in emp),2))
        for k in ("pierden","meta15","meta23"):
            obj[k] = sum(a[k] for a in emp)
            obj[k+"_pct"] = round(100*mean(a[k]/a["n"] for a in emp),4)
        obj["criterio"] = round(obj["meta15_pct"]+obj["meta23_pct"]-obj["pierden_pct"],4)
        panel.append(obj)
    return empresas, panel


def ejecutar(etapa):
    if etapa == "anterior":
        nombres = BASES + REGLAS
    else:
        elegida = leer(OUT/"seleccion.csv")[0]["regla"]
        nombres = BASES + (elegida,)
    if etapa == "nueva":
        from reserva_defensa import fechas_nuevas
        casos = (("nueva", m, raw) for m, raw in fechas_nuevas())
    else:
        casos = conocidas()
    filas = []
    for grupo, m, raw in casos:
        if grupo != etapa:
            continue
        for nombre in nombres:
            bot = fabricar(nombre) if nombre in BASES else AnclaDefensa(nombre)
            filas.append(dict(grupo=grupo,clave=m["clave"],mercado=m["mercado"],
                              inicio=m["inicio"],fin=m["fin"],escala=m["escala"],
                              regla=nombre,**simular(bot,raw)))
    empresas, panel = resumir(filas)
    assert len({(r["clave"],r["escala"],r["regla"]) for r in filas}) == len(filas)
    if etapa == "anterior":
        elegibles = [r for r in panel if r["escala"]=="banda25" and r["regla"] in REGLAS]
        assert all(r["empresas"]==len(MERCADOS) for r in elegibles)
        ganadora = max(elegibles,key=lambda r:(r["criterio"],r["mediana_equilibrada"],-REGLAS.index(r["regla"])))
        escribir_csv(OUT/"seleccion.csv",[ganadora])
    for tabla, datos in (("rondas",filas),("empresas",empresas),("resumen",panel)):
        escribir_csv(OUT/(tabla+"_"+etapa+".csv"),datos)
    print([(r["regla"],r["n"],r["pierden"],r["meta15"],r["meta23"],r["criterio"])
           for r in panel if r["escala"]=="banda25"], flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("anterior","posterior","adicional","nueva"))
    ejecutar(p.parse_args().etapa)
