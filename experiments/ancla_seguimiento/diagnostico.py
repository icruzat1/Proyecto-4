"""Cuantifica los costos y los intervalos que Ancla pasó en caja después de vender."""
from pathlib import Path
import sys
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"experiments/ancla_maestra"))
from sintesis import entradas
from datos import escribir_csv, leer
from ancla import AnclaTrader

OUT = ROOT/"evidence/competition/ancla_seguimiento"


def observar(raw, tarifa, tramos=False):
    bot = AnclaTrader(commission=tarifa)
    salida = None
    movimientos = []
    for i, precio in enumerate(raw):
        antes = bot.account.shares
        bot.receive(precio)
        if not tramos:
            continue
        if antes and not bot.account.shares:
            salida = (i,precio,antes)
        elif salida and bot.account.shares:
            j, venta, acciones = salida
            movimientos.append((j,i,venta,precio,acciones))
            salida = None
    if tramos and salida:
        j, venta, acciones = salida
        movimientos.append((j,len(raw)-1,venta,raw[-1],acciones))
    return bot.account.cash + bot.account.shares*raw[-1], bot.account.orders, movimientos


def main():
    referencia = {(r["clave"],r["escala"]):r for r in leer(OUT.parent/"ancla_maestra/rondas_cinco.csv") if r["regla"]=="SW1"}
    costes, ventas = [], []
    for m,raw in entradas():
        con, ordenes, tramos = observar(raw,5,True)
        sin, n0, _ = observar(raw,0)
        base=referencia[m["clave"],m["escala"]]
        assert (con, 5*ordenes)==(int(base["patrimonio"]),int(base["comision_total"]))
        costes.append(dict(**m, neto=con, bruto_mismas_ejecuciones=con+5*ordenes, tarifa=5*ordenes,
                           sin_comision=sin, ordenes_con=ordenes, ordenes_sin=n0, delta=sin-con))
        for j,k,p0,p1,q in tramos:
            ventas.append(dict(clave=m["clave"], mercado=m["mercado"], escala=m["escala"], tick_venta=j,
                               tick_reentrada_o_fin=k, precio_venta=p0, precio_siguiente=p1,
                               acciones_ultima_venta=q, variacion=p1-p0))
    escribir_csv(OUT/"comisiones.csv",costes)
    escribir_csv(OUT/"salidas_sw1.csv",ventas)
    z=[r for r in costes if r["escala"]=="banda25"]
    print("Comisión directa y diferencia sin costos",median(r["tarifa"] for r in z),median(r["delta"] for r in z))
    print("Pérdidas con comisión y sin comisión",sum(r["neto"]<10000 for r in z),sum(r["sin_comision"]<10000 for r in z))


if __name__ == "__main__":
    main()
