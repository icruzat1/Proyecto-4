"""Compara S3 y S4 de la especificación de Pochoco Trader del 25 de noviembre.

Parámetros iniciales del documento, sin búsqueda. La maestra liquida la orden
anterior al precio recibido. S4 se compara también con su libro interno a
p+1/p-1, sin alterar el patrimonio real de la maestra. MARGEN se fija en 0.
En tendencia, toda venta por encima de media banda y hasta dos bandas pide
21 acciones. El stop emite una orden de 63 y reinicia el máximo como en el PDF.
"""
import sys
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ancla_entrada"))
from datos import ANTERIOR, ESCALAS, escribir_csv, leer, panel
from reference import Account, COMMISSION, INITIAL_CASH


def lote(fuerza, banda):
    if fuerza > 3 * banda:
        return 63
    if fuerza > 2 * banda:
        return 42
    return 21


def simular(precios, con_regimen, estimar_cartera=False):
    cuenta = Account()
    caja_interna, acciones_internas = INITIAL_CASH, 0
    anterior = precios[0]
    rapida = lenta = anterior << 8
    volatilidad = 256
    signo_anterior = correlacion = 0
    orden = espera = max_precio = 0
    max_patrimonio = INITIAL_CASH
    mayor_caida = 0.0
    resultado_precios = invertidos = 0
    regimenes = Counter()
    for n, precio in enumerate(precios, 1):
        cambio = precio - anterior
        resultado_precios += cambio * cuenta.shares
        cuenta.execute(orden, precio)
        if estimar_cartera:
            # Asiento de la orden anterior al precio que conocía al emitirla.
            cantidad = orden & 63
            if orden >> 6 == 1:
                caja_interna -= cantidad * (anterior + 1) + COMMISSION
                acciones_internas += cantidad
            elif orden >> 6 == 2:
                vendidas = min(cantidad, acciones_internas)
                caja_interna += vendidas * (anterior - 1) - COMMISSION
                acciones_internas -= vendidas
        else:
            caja_interna, acciones_internas = cuenta.cash, cuenta.shares
        patrimonio = cuenta.cash + cuenta.shares * precio
        assert patrimonio == INITIAL_CASH + resultado_precios - COMMISSION * cuenta.orders
        max_patrimonio = max(max_patrimonio, patrimonio)
        mayor_caida = max(mayor_caida, (max_patrimonio - patrimonio) / max_patrimonio)
        invertidos += cuenta.shares > 0
        orden = 0

        p_q8 = precio << 8
        signo = (cambio > 0) - (cambio < 0)
        rapida += (p_q8 - rapida) >> 2
        lenta += (p_q8 - lenta) >> 4
        volatilidad += ((abs(cambio) << 8) - volatilidad) >> 3
        correlacion += (((signo * signo_anterior) << 8) - correlacion) >> 4
        anterior, signo_anterior = precio, signo
        if n < 32:
            continue

        banda = max(volatilidad >> 1, 64)
        senal = rapida - lenta
        reversion = con_regimen and correlacion <= -32
        if reversion:
            regimenes["reversion"] += 1
            banda, senal = volatilidad, lenta - p_q8
        elif con_regimen and correlacion < 32:
            regimenes["neutro"] += 1
            banda *= 2
        elif con_regimen:
            regimenes["tendencia"] += 1

        if acciones_internas:
            max_precio = max(max_precio, p_q8)
            if max_precio - p_q8 > 3 * max(volatilidad, 128):
                orden, espera, max_precio = 128 | 63, 8, 0
                continue
        else:
            max_precio = 0

        espera = max(0, espera - 1)
        if senal > banda and espera == 0 and precio >= 8 and caja_interna >= precio + COMMISSION:
            orden = 64 | lote(senal, banda)
            if acciones_internas == 0:
                max_precio = p_q8
        elif acciones_internas and senal < (0 if reversion else -(banda >> 1)):
            orden = 128 | (63 if reversion else lote(-senal, banda))

    assert not con_regimen or sum(regimenes.values()) == len(precios) - 31
    return dict(patrimonio=patrimonio, ordenes=cuenta.orders, comisiones=COMMISSION * cuenta.orders,
                caida_pct=round(100 * mayor_caida, 4), ticks_con_acciones=invertidos,
                tendencia=regimenes["tendencia"], neutro=regimenes["neutro"],
                reversion=regimenes["reversion"])


def main():
    referencias = {(r["clave"], r["escala"], r["estrategia"]): r
                   for r in leer(ANTERIOR / "rondas.csv") if r["estrategia"] in ("Ancla", "Banco")}
    filas = []
    for caso, precios in panel("evaluacion"):
        for nombre in ("Ancla", "Banco"):
            ref = referencias[caso["clave"], caso["escala"], nombre]
            filas.append(dict(**caso, variante=nombre, patrimonio=int(ref["patrimonio"]),
                              ordenes=int(ref["ordenes"]), comisiones=int(ref["comisiones"]),
                              caida_pct=float(ref["caida_pct"]), ticks_con_acciones=None,
                              tendencia=None, neutro=None, reversion=None))
        for nombre in ("S3", "S4", "S4 estimada"):
            resultado = simular(precios, con_regimen=nombre != "S3", estimar_cartera=nombre == "S4 estimada")
            filas.append(dict(**caso, variante=nombre, **resultado))
    destino = ROOT / "evidence/competition/regimen_ema"
    escribir_csv(destino / "rondas.csv", filas)
    resumen = []
    for escala in ESCALAS:
        for nombre in ("Ancla", "Banco", "S3", "S4", "S4 estimada"):
            grupo = [r for r in filas if r["escala"] == escala and r["variante"] == nombre]
            finales = [r["patrimonio"] for r in grupo]
            resumen.append(dict(escala=escala, variante=nombre, rondas=len(grupo),
                                mediana=median(finales), bajo_10000=sum(v < 10000 for v in finales),
                                meta_23000=sum(v >= 23000 for v in finales),
                                mediana_ordenes=median(r["ordenes"] for r in grupo),
                                mediana_comisiones=median(r["comisiones"] for r in grupo),
                                mediana_caida_pct=median(r["caida_pct"] for r in grupo)))
    escribir_csv(destino / "resumen.csv", resumen)


if __name__ == "__main__":
    main()
