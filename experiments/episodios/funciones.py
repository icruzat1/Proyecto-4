"""Episodios de compra, carteras con asignación fraccionaria y cuenta del curso."""
from pathlib import Path
import sys

import numpy as np
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments" / "movimientos"))
from motor import cuenta
from continuidad import llena, estado, FRIO
from muestras import reserva, escribir_csv, indice_ternas, estadisticas, MERCADOS
from revisores import bot as bot_revisor, validar_cuenta

OUT = ROOT / "evidence" / "competition" / "episodios"
HIST = OUT.parent / "movimientos"
ESCALAS = ("banda25", "banda50")


def ventanas(panel):
    carpeta = (HIST if panel in ("D", "L", "M") else OUT) / panel
    return [(m, np.frombuffer(raw, dtype=np.uint8)) for m, raw in reserva(carpeta)
            if m["escala"] in ESCALAS]


@njit(cache=True)
def orden_hacia(caja, acciones, objetivo, precio):
    if acciones > objetivo:
        return 128 + min(63, acciones - objetivo)
    cantidad = min(63, objetivo - acciones, max(0, caja - 5) // precio)
    return 64 + cantidad if cantidad > 0 else 0


@njit(cache=True)
def senal_ancla(precios):
    ancla = apertura = np.int64(precios[0])
    residuo = 0
    salida = np.empty(len(precios), np.int16)
    for t in range(len(precios)):
        p = np.int64(precios[t])
        salida[t] = 2 * (p - ancla) + max(-24, min(24, ancla - apertura))
        residuo += p - ancla
        if residuo >= 128:
            ancla += 1
            residuo -= 128
        elif residuo <= -128:
            ancla -= 1
            residuo += 128
    return salida


@njit(cache=True)
def compras_por_nivel(precios, en_tercios):
    d = senal_ancla(precios)
    ordenes = np.zeros(len(precios), np.uint8)
    caja = inicio_caja = 10000
    acciones = objetivo = nivel = modo = orden = 0
    for t in range(len(precios)):
        precio = np.int64(precios[t])
        acciones_previas = acciones
        caja, acciones = llena(caja, acciones, orden, precio)
        orden = 0
        if acciones_previas > 0 and acciones == 0:
            nivel = objetivo = 0
            inicio_caja = caja
        if precio <= 8:
            modo = 1
            if caja >= precio + 5:
                orden = 127
        else:
            if modo == 1 and precio >= 24:
                modo = 2
            if modo == 2 and acciones == 0:
                modo = 0
            if modo == 2:
                orden = 128 + min(63, acciones)
            elif modo == 0 and d[t] <= -4:
                escalon = min(3, 1 + (-np.int64(d[t]) - 4) // 16)
                if escalon > nivel:
                    nivel = escalon
                    if en_tercios:
                        comprometido = max(0, inicio_caja - 3000) * nivel // 3
                        disponible = max(0, caja - (inicio_caja - comprometido) - 5)
                        objetivo = acciones + disponible // precio
                    else:
                        objetivo = nivel * 21
                k = min(63, max(0, objetivo - acciones), max(0, caja - 3005) // precio)
                if k > 0:
                    orden = 64 + k
            elif modo == 0 and d[t] >= 32 and acciones:
                orden = 128 + min(63, acciones)
        ordenes[t] = orden
    return ordenes


@njit(cache=True)
def cartera_fraccionaria(precios, mezcla):
    # Cinco cuentas virtuales del mismo peso inicial; cada una paga sus costes.
    metas = np.array([0, 4, 8, 12, 16]) if mezcla else np.array([8])
    cajas = np.full(len(metas), 10000, np.int64)
    acciones = np.zeros(len(metas), np.int64)
    pendientes = np.zeros(len(metas), np.int64)
    objetivos = np.zeros(len(metas), np.int64)
    cinta = np.zeros(len(precios), np.uint8)
    caja = 10000
    q = orden = objetivo_real = 0
    for t in range(len(precios)):
        p = np.int64(precios[t])
        caja, q = llena(caja, q, orden, p)
        patrimonio = caja + q * p
        patrimonio_total = posicion_total = 0
        for j in range(len(metas)):
            cajas[j], acciones[j] = llena(cajas[j], acciones[j], pendientes[j], p)
            valor = cajas[j] + p * acciones[j]
            if t == 0 or abs(16 * p * acciones[j] - metas[j] * valor) > valor:
                objetivos[j] = valor * metas[j] // (16 * p)
            pendientes[j] = orden_hacia(cajas[j], acciones[j], objetivos[j], p)
            patrimonio_total += valor
            # Las instrucciones de estas cuentas se conocen en t; las ejecuciones aún no.
            q_meta = objetivos[j]
            if q_meta > acciones[j]:
                q_meta = min(q_meta, acciones[j] + max(0, cajas[j] - 5) // p)
            posicion_total += p * q_meta
        deseado = (patrimonio * posicion_total) // max(1, patrimonio_total)
        if t == 0 or 16 * abs(deseado - q * p) > patrimonio:
            objetivo_real = deseado // p
        orden = orden_hacia(caja, q, objetivo_real, p)
        cinta[t] = orden
    return cinta
