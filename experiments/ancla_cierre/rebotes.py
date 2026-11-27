"""Compara una sola modificación de la salida normal, manteniendo la liquidación confirmada."""
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import sha256
from statistics import median

import numpy as np

from candidato import AnclaCierre
from medir import contabilizar, entradas
from preparar import OUT, guardar


class AnclaRebote(AnclaCierre):
    def decide(self, price):
        decision = super().decide(price)
        if decision or self.terminado or self.liquidando or self.accumulating or self.exiting:
            return decision
        if self.account.shares and price > 8:
            drift = max(-24, min(24, self.anchor - self.opening))
            distancia = 2 * (price - self.anchor) + drift
            if distancia >= 8:
                return 128 | min(63, self.account.shares)
        return decision


def casos():
    for clave, mercado, grupo, escala, raw in entradas():
        yield clave, mercado, grupo, escala, raw
    externa = OUT.parent / "giro32_mejora"
    with (externa / "reserva_fechas.csv").open(newline="") as f, np.load(
            externa / "reserva_nueva.npz", allow_pickle=False) as archivo:
        for fila in csv.DictReader(f):
            if fila["mercado"] in {"MSFT", "NVDA", "PYPL", "AMZN"}:
                raw = archivo[fila["clave"]][0].tobytes()
                assert len(raw) == 20000 and sha256(raw).hexdigest() == fila["sha_movil"]
                yield fila["clave"], fila["mercado"], "otros_mercados", "movil20", raw


def calcular(caso):
    clave, mercado, grupo, escala, precios = caso
    datos = []
    for clase, nombre in [(AnclaCierre,"confirmada"), (AnclaRebote,"rebote")]:
        trader = clase()
        ordenes = bytes(trader.receive(p) for p in precios)
        cash, q, n, dd = contabilizar(precios, ordenes)
        assert (cash, q, n) == (trader.account.cash, trader.account.shares, trader.account.orders)
        datos.append(dict(clave=clave, mercado=mercado, grupo=grupo, escala=escala, estrategia=nombre,
            patrimonio=cash+q*precios[-1], ordenes=n, caida_pct=dd, meta_en_caja=int(q==0 and cash>=23000),
            sha_ordenes=sha256(ordenes).hexdigest()))
    return datos


def main():
    with ProcessPoolExecutor(max_workers=4) as pool:
        filas = [r for duo in pool.map(calcular, casos(), chunksize=4) for r in duo]
    with (OUT / "rondas.csv").open(newline="") as previo:
        ref = {(r["clave"],r["escala"]):r for r in csv.DictReader(previo) if r["estrategia"]=="Ancla confirmada"}
    for r in filas:
        if r["estrategia"] == "confirmada" and r["grupo"] != "otros_mercados":
            anterior = ref[r["clave"],r["escala"]]
            assert anterior["sha_ordenes"] == r["sha_ordenes"] and int(anterior["patrimonio"]) == r["patrimonio"]
    guardar("rebotes_rondas.csv", filas)
    with (OUT / "fechas.csv").open(newline="") as f:
        poco_borde = {r["clave"] for r in csv.DictReader(f) if int(r["extremos_banda25"])<=1000}
    grupos = {
        "principal": lambda r: r["escala"]=="banda25",
        "poco_borde": lambda r: r["escala"]=="banda25" and r["clave"] in poco_borde,
        "cinco_reservadas": lambda r: r["escala"]=="banda25" and r["grupo"]=="reserva",
        "banda50": lambda r: r["escala"]=="banda50",
        "extremos100": lambda r: r["escala"]=="extremos100",
        "otros_mercados": lambda r: r["grupo"]=="otros_mercados",
    }
    resultados = []
    for grupo, pertenece in grupos.items():
        for estrategia in ("confirmada","rebote"):
            sub = [r for r in filas if pertenece(r) and r["estrategia"]==estrategia]
            resultados.append(dict(grupo=grupo, estrategia=estrategia, rondas=len(sub),
                meta=sum(r["patrimonio"]>=23000 for r in sub), perdidas=sum(r["patrimonio"]<10000 for r in sub),
                mediana=median(r["patrimonio"] for r in sub), minimo=min(r["patrimonio"] for r in sub),
                caida_mediana=median(r["caida_pct"] for r in sub), caida_max=max(r["caida_pct"] for r in sub),
                ordenes_mediana=median(r["ordenes"] for r in sub)))
    guardar("rebotes_resumen.csv", resultados)
    for r in resultados:
        print(r["grupo"], r["estrategia"], r["rondas"], r["meta"], r["perdidas"], r["mediana"])


if __name__ == "__main__":
    main()
