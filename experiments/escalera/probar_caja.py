"""Reproduce cinco ventanas de 20.000 ticks por empresa con las reglas congeladas."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from caja import CajaProtegida
from competir import OUT, ETAPAS, CAUSALES, construir, reserva, simular, agrupar, escribir_csv
from confirmar_cartera import E
from confirmacion import motor
from replicar import R, SEMILLAS

EMPRESAS = ("NFLX", "AAPL", "TSLA", "AMD", "META")
NOMBRES = ("SW1", "amplitud", "cierre_16000_amplitud", "caja_protegida", "recarga", "reservasw")
FUENTES = {"D": ETAPAS["oficial"], "E": E, "F": OUT/"confirmacion_f",
           **{str(sem): R/str(sem) for sem in SEMILLAS}}


def fabrica(nombre):
    if nombre == "caja_protegida":
        return CajaProtegida()
    return motor(nombre) if nombre in ("recarga", "reservasw") else construir(nombre)


def medir(tarea):
    etiqueta, m, precios = tarea
    assert len(precios) == 20000 and min(precios) >= 1 and max(precios) <= 255
    salida = []
    for nombre in NOMBRES:
        bot = fabrica(nombre)
        datos = simular(bot, precios)
        salida.append(dict(etapa=etiqueta, nombre=nombre, clave=m["clave"], mercado=m["mercado"],
                           escala=m["escala"], inicio=m["inicio"], fin=m["fin"], minimo=min(precios),
                           nivel=getattr(bot, "nivel", 0), intentos_fallidos=getattr(bot, "fallos", 0), **datos))
    return salida


def evaluar(modo, procesos):
    tandas = [str(s) for s in SEMILLAS] if modo == "replicas" else [modo]
    trabajos = [(e, m, p) for e in tandas for m, p in reserva(FUENTES[e]) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas = [r for grupo in pool.map(medir, trabajos, chunksize=1) for r in grupo]
    empresas, totales = [], []
    for e in tandas:
        rs = [r for r in filas if r["etapa"] == e]
        emp, res = agrupar(rs)
        empresas.extend(dict(tanda=e, **r) for r in emp)
        totales.extend(dict(tanda=e, **r) for r in res)
    for k, datos in (("rondas", filas), ("empresas", empresas), ("resumen", totales)):
        escribir_csv(OUT/f"caja_{modo}_{k}.csv", datos)
    if modo != "replicas":
        for empresa in (*EMPRESAS, "TOTAL"):
            grupo = (r for r in (totales if empresa == "TOTAL" else empresas)
                     if r["escala"] == "banda25" and r.get("mercado", "TOTAL") == empresa)
            print(empresa, {r["nombre"]: r["media"] for r in grupo})
        for r in totales:
            if r["escala"] == "banda25":
                print(r["nombre"], r["media"], r["mediana"], r["meta15"], r["meta23"], r["bajo"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tanda", choices=("D", "E", "F", "replicas"))
    p.add_argument("--procesos", type=int, default=4)
    args = p.parse_args()
    evaluar(args.tanda, args.procesos)
