"""Fija la variante de amplitud en desarrollo; coteja paneles reservados y solapamiento."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from amplitud import NOMBRES, AnclaAmplitud
from evaluar_cosecha import OUT, leer, escribir_csv, reserva, crear, simular, agrupar, puntaje, CAUSALES

BASES=("SW1","retener_1_16","osc_64_8_16_0","rango256_coste","reserva_profunda")


def medir(trabajo):
    m, raw, nombres = trabajo
    resultado = []
    for n in nombres:
        bot = AnclaAmplitud(*NOMBRES[n]) if n in NOMBRES else crear(n)
        resultado.append(dict(clave=m["clave"],mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],
                              escala=m["escala"],piso_ticks=raw.count(1),techo_ticks=raw.count(255),
                              nombre=n,**simular(bot,raw)))
    return resultado


def main(etapa, procesos):
    if etapa=="desarrollo":
        nombres=("SW1",)+tuple(NOMBRES)
    else:
        nombres=BASES+(leer(OUT/"seleccion_amplitud.csv")[0]["nombre"],)
    trabajos=[(m,raw,nombres) for m,raw in reserva(OUT/etapa) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for grupo in pool.map(medir,trabajos) for r in grupo]
    emp,res=agrupar(filas)
    for archivo,datos in (("rondas",filas),("empresas",emp),("resumen",res)):
        escribir_csv(OUT/etapa/("amplitud_"+archivo+".csv"),datos)
    base={(r["clave"],r["escala"]):r["patrimonio"] for r in filas if r["nombre"]=="SW1"}
    if etapa=="desarrollo":
        ranking=[]
        for n in NOMBRES:
            puntos=[puntaje(r["patrimonio"],base[r["clave"],r["escala"]]) for r in filas if r["nombre"]==n]
            assert len(puntos)==50
            ranking.append(dict(nombre=n,puntos=mean(puntos)))
        ranking.sort(key=lambda r:-r["puntos"])
        escribir_csv(OUT/"seleccion_amplitud.csv",ranking)
        print(ranking)
    if etapa!="desarrollo":
        candidata=nombres[-1]
        aprox={(x["mercado"],x["nombre"]):x["media"] for x in emp if x["escala"]=="banda25"}
        print("Medias aritméticas netas por empresa, cinco rondas de 20.000 ticks")
        print("Mercado         Ancla SW1        Ancla por amplitud")
        for mercado in ("NFLX","AAPL","TSLA","AMD","META"):
            print(f"{mercado:<16}{aprox[mercado,'SW1']:>9.2f}{aprox[mercado,candidata]:>22.2f}")
        print("Estrategia, media, mediana, cierres >=15610, cierres >=23000, cierres <10000")
    for r in res:
        if r["escala"]=="banda25":
            print(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("desarrollo","validacion_a","validacion_b","contraste_c"))
    p.add_argument("--procesos",default=4,type=int)
    a=p.parse_args()
    main(a.etapa,a.procesos)
