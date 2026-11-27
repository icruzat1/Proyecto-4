"""Señal aprendida solo con transiciones ya ejecutables dentro del período de formación."""
import numpy as np
from numba import njit
from funciones import llena, orden_hacia

ESTADOS = 2 * 2 * 5 * 2 * 4 * 2
PLAZOS = (8, 32, 128)
FILTROS = (10, 20, 40)


@njit(cache=True)
def patrones(precios):
    salida = np.full(len(precios), -1, np.int16)
    previo = np.int64(precios[0])
    signo = signo_previo = magnitud = edad = 0
    for t in range(1, len(precios)):
        p = np.int64(precios[t])
        paso = p - previo
        if paso:
            signo_previo = signo
            signo = 1 if paso > 0 else -1
            magnitud = abs(paso)
            edad = 0
        else:
            edad += 1
        previo = p
        if not signo_previo or not 9 <= p <= 247 or edad not in (0, 1, 2, 4, 8):
            continue
        banda = precios[max(0,t-31):t+1]
        minimo = np.int64(banda.min())
        maximo = np.int64(banda.max())
        amplitud = maximo - minimo
        if amplitud == 0:
            continue
        zona = min(3, 4*(p-minimo)//amplitud)
        edad_idx = 0 if edad==0 else 1 if edad==1 else 2 if edad==2 else 3 if edad==4 else 4
        idx = 2 * int(signo > 0) + int(signo_previo == signo)
        idx = idx * 5 + edad_idx
        idx = idx * 2 + int(magnitud > 1)
        idx = idx * 4 + zona
        salida[t] = idx * 2 + int(amplitud >= 5)
    return salida


def muestras_etiquetadas(precios, claves, plazo):
    p = precios.astype(np.int64)
    # La última orden de venta ejecutable se liquida en t+plazo+1.
    t = np.arange(len(p)-plazo-1)
    extremos = np.r_[0, np.cumsum((p<=8)|(p>=248))]
    validas = (claves[t]>=0) & (extremos[t+plazo+2] == extremos[t+1])
    t = t[validas]
    x = claves[t]
    retorno = np.clip(p[t+plazo+1] - p[t+1], -5, 5)
    return np.bincount(x, minlength=ESTADOS), np.bincount(x,weights=retorno,minlength=ESTADOS)


def estimacion(agregados):
    # Un voto por empresa. Una celda con pocas observaciones se contrae hacia retorno cero.
    votos = np.stack([s/(num+64.) for num,s in agregados])
    return np.rint(1024*votos.mean(axis=0)).astype(np.int32)


@njit(cache=True)
def operar(precios, claves, tabla, plazo, filtro, complemento, base, posiciones):
    cinta = np.zeros(len(precios), np.uint8)
    caja = 10000
    q = orden = extra = 0
    vencimiento = -1
    disponible_desde = 0
    for t in range(len(precios)):
        p = np.int64(precios[t])
        caja, q = llena(caja,q,orden,p)
        emision = np.int64(base[t]) if complemento else 0
        q_base = np.int64(posiciones[t,1]) if complemento else 0
        lado = emision >> 6
        if t == vencimiento or (complemento and lado):
            extra = 0
            vencimiento = -1
            disponible_desde = t+1
        if extra == 0 and t >= disponible_desde and not lado and claves[t] >= 0:
            presupuesto = min(caja, 3000) if complemento else caja
            lote = min(63, max(0, presupuesto-5)//p)
            if lote and np.int64(tabla[claves[t]])*lote >= 1024*filtro:
                extra = lote
                vencimiento = t + plazo
        if complemento and not extra and q == q_base:
            orden = emision
        else:
            deseado = q_base + extra
            if lado == 1:
                deseado += emision & 63
            elif lado == 2:
                deseado = max(0,deseado-(emision&63))
            orden = orden_hacia(caja,q,deseado,p)
        cinta[t] = orden
    return cinta
