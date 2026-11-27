"""Compara Ancla en los cinco mercados del curso, emparejando fechas y precios."""
from collections import Counter, defaultdict
from statistics import mean, median

from historicos import GRUPOS, MERCADOS, OUT, reserva
from medir import medir
from datos import ESCALAS, escribir_csv, leer, panel

REGLAS = ("SW1", "tramos_rango", "segundo_confirmado", "lote8", "proteccion", "rebote", "salida", "inicio25")
ETAPAS = ("diseno", "evaluacion", *GRUPOS)
PANELES = ("total", "desde_2024", "antes_2024", "solo_2022")


def entradas():
    fechas = {}
    for etapa in ETAPAS:
        secuencias = panel(etapa) if etapa in ("diseno", "evaluacion") else reserva(etapa)
        for meta, raw in secuencias:
            if meta["mercado"] not in MERCADOS:
                raise ValueError("Activo fuera de competencia: " + meta["mercado"])
            caso = fechas.setdefault(meta["clave"], (meta["mercado"], meta["inicio"], meta["fin"], {}))
            assert caso[:3] == (meta["mercado"], meta["inicio"], meta["fin"])
            assert len(raw) == 20000 and meta["escala"] not in caso[3]
            caso[3][meta["escala"]] = (meta, raw)
    if {a for a, _, _, _ in fechas.values()} != set(MERCADOS):
        raise ValueError("Falta un activo del curso.")
    for mercado in MERCADOS:
        intervalos = sorted((i[:10], f[:10]) for m, i, f, _ in fechas.values() if m == mercado)
        assert all(a[1] < b[0] for a, b in zip(intervalos, intervalos[1:]))
    for _, _, _, datos in fechas.values():
        assert set(datos) == set(ESCALAS)
        extremos = datos["extremos100"][1]
        a, b, c = extremos[0], extremos[len(extremos)//2-1], extremos[-1]
        signos = ("sube" if b>a else "baja" if b<a else "igual",
                  "sube" if c>b else "baja" if c<b else "igual")
        for meta, raw in datos.values():
            yield (dict(**meta, mitad1=signos[0], mitad2=signos[1]), raw)


def simular(caso):
    meta, raw = caso
    return [dict(**meta, regla=nombre, **medir(raw, nombre)) for nombre in REGLAS]


def estadisticas(casos, base):
    saldos = [r["patrimonio"] for r in casos]
    deltas = [r["patrimonio"] - base[r["clave"], r["escala"]]["patrimonio"] for r in casos]
    return dict(rondas=len(casos), mediana=median(saldos), mediana_mantener=median(r["comprar_mantener"] for r in casos),
                bajo_10000=sum(p<10000 for p in saldos), sobre_15610=sum(p>=15610 for p in saldos),
                sobre_23000=sum(p>=23000 for p in saldos), mejor=sum(d>0 for d in deltas),
                igual=deltas.count(0), peor=sum(d<0 for d in deltas), delta_mediana=median(deltas),
                ordenes_mediana=median(r["compras"]+r["ventas"] for r in casos),
                comision_mediana=median(r["comision_total"] for r in casos),
                caida_mediana=round(median(r["caida_pct"] for r in casos),2))


def resumir(filas):
    base = {(r["clave"], r["escala"]):r for r in filas if r["regla"]=="SW1"}
    grupos = defaultdict(list)
    trayectorias = defaultdict(list)
    for r in filas:
        periodo = "desde_2024" if r["inicio"][:10] >= "2024-01-01" else "antes_2024"
        paneles = ["total", periodo]
        if r["inicio"][:4] == "2022":
            paneles.append("solo_2022")
        for panel_ in paneles:
            grupos[panel_, r["mercado"], r["escala"], r["regla"]].append(r)
        trayectorias[r["escala"], r["mitad1"], r["mitad2"], r["regla"]].append(r)

    resumen, equilibrado = [], []
    for panel_ in PANELES:
        for escala in ESCALAS:
            for regla in REGLAS:
                celdas = []
                for mercado in MERCADOS:
                    m = estadisticas(grupos[panel_, mercado, escala, regla], base)
                    resumen.append(dict(panel=panel_, mercado=mercado, escala=escala, regla=regla, **m))
                    celdas.append(m)
                promedio = {k+"_pct": round(100*mean(m[k]/m["rondas"] for m in celdas), 2)
                            for k in ("bajo_10000", "sobre_15610", "sobre_23000", "mejor", "igual", "peor")}
                equilibrado.append(dict(panel=panel_, escala=escala, regla=regla,
                    rondas=sum(m["rondas"] for m in celdas),
                    media_medianas=round(mean(m["mediana"] for m in celdas), 1),
                    media_medianas_delta=round(mean(m["delta_mediana"] for m in celdas), 1),
                    **promedio))
    escribir_csv(OUT/"por_empresa_cinco.csv", resumen)
    escribir_csv(OUT/"equilibrado_cinco.csv", equilibrado)
    por_trayectoria = [dict(escala=e, mitad1=a, mitad2=b, regla=g, **estadisticas(casos,base))
                       for (e,a,b,g),casos in sorted(trayectorias.items())]
    escribir_csv(OUT/"trayectorias_cinco.csv", por_trayectoria)


def main():
    filas = [r for caso in entradas() for r in simular(caso)]
    identidades = {(r["clave"],r["escala"],r["regla"]) for r in filas}
    assert len(filas) == len(identidades)
    for etapa in ("diseno", "evaluacion", "anteriores", "confirmacion"):
        archivo = leer(OUT/("confirmado_"+etapa+".csv"))
        previos = {(r["clave"],r["escala"],r["regla"]):r for r in archivo}
        actual = [r for r in filas if (r["clave"],r["escala"],r["regla"]) in previos]
        assert len(actual) == len(previos)
        for r in actual:
            ant = previos[r["clave"],r["escala"],r["regla"]]
            assert all(r[k] == int(ant[k]) for k in ("patrimonio","comision_total"))
    escribir_csv(OUT/"rondas_cinco.csv", filas)
    resumir(filas)
    print(dict(Counter(r["mercado"] for r in filas if r["regla"]=="SW1" and r["escala"]=="banda25")))


if __name__ == "__main__":
    main()
