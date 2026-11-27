"""Mide cuándo la trayectoria de Ancla original llegó a la meta, antes de cualquier cambio."""
import csv
from hashlib import sha256

import numpy as np

from candidato import ROOT
from ancla import AnclaTrader

EVIDENCIA = ROOT / "evidence/competition/ancla_cierre"
ESCALAS = ("banda25", "banda50", "extremos100")


def main():
    with (EVIDENCIA / "fechas.csv").open(newline="") as manifest:
        ventanas = list(csv.DictReader(manifest))
    resultados = []
    with np.load(EVIDENCIA / "precios.npz", allow_pickle=False) as precios:
        for ventana in ventanas:
            for indice, escala in enumerate(ESCALAS):
                raw = precios[ventana["clave"]][indice].tobytes()
                assert sha256(raw).hexdigest() == ventana["sha_" + escala]
                trader = AnclaTrader()
                maximo = 10000
                primer_tick = None
                for tick, precio in enumerate(raw):
                    trader.receive(precio)
                    patrimonio = trader.account.cash + precio * trader.account.shares
                    maximo = max(maximo, patrimonio)
                    if primer_tick is None and patrimonio >= 23000:
                        primer_tick = tick
                resultados.append(dict(clave=ventana["clave"], mercado=ventana["mercado"],
                    grupo=ventana["grupo"], escala=escala, maximo_ancla=maximo,
                    primer_tick_23000=primer_tick, final_ancla=patrimonio))
    with (EVIDENCIA / "maximos_ancla.csv").open("w", newline="") as destino:
        writer = csv.DictWriter(destino, fieldnames=resultados[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(resultados)


if __name__ == "__main__":
    main()
