"""Cuánto de cada meta se alcanza en algún tick con las posiciones de Amplitud."""
from concurrent.futures import ProcessPoolExecutor

from probar_caja import FUENTES, fabrica
from evaluar_tramos import OUT, reserva, escribir_csv


def analizar(trabajo):
    tanda, m, precios = trabajo
    bot = fabrica("amplitud")
    maximo = 10000
    for p in precios:
        bot.receive(p)
        saldo = bot.account.cash + p * bot.account.shares
        maximo = max(maximo, saldo)
    return dict(tanda=tanda, clave=m["clave"], mercado=m["mercado"], maximo=maximo, cierre=saldo)


if __name__ == "__main__":
    tareas = [(e,m,p) for e,d in FUENTES.items() for m,p in reserva(d) if m["escala"]=="banda25"]
    with ProcessPoolExecutor(max_workers=4) as pool:
        filas = list(pool.map(analizar, tareas))
    escribir_csv(OUT/"techos_amplitud.csv", filas)
