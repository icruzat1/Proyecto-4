"""Decisiones causales para la caja disponible, con una sola cuenta operada."""
import sys
from pathlib import Path

import numpy as np
from numba import njit

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'experiments/episodios'))
from funciones import FRIO, estado, llena, orden_hacia, cuenta, cartera_fraccionaria

BLOQUE = 64
HORIZONTES = (1, 2, 4, 8, 16, 64)
RASGOS = (('apertura', 'recorrido_corto', 'recorrido_largo', 'lugar_en_rango', 'espera') +
          tuple('direccion_' + str(h * BLOQUE) for h in HORIZONTES) + ('voto_aprendido',))


@njit(cache=True)
def contexto(precios, cartera, cinta):
    """Un registro cada 64 ticks. Toda etiqueta que afecta los votos ya se ha ejecutado."""
    n = len(precios)
    cierres = precios[::BLOQUE].astype(np.int64)
    trayecto = np.zeros(len(cierres), np.int64)
    rasgos = np.zeros((len(cierres), 12), np.int64)
    votos = np.zeros((len(cierres), 6), np.int64)
    aciertos = np.zeros(6, np.int64)
    magnitudes = np.zeros(6, np.int64)
    proyeccion = np.empty(n, np.int64)
    espera = 0
    for t in range(n):
        p = np.int64(precios[t])
        _, proyectadas = llena(cartera[t, 0], cartera[t, 1], int(cinta[t]), p)
        proyeccion[t] = proyectadas
        espera = espera + 1 if proyectadas == 0 else 0
        if t % BLOQUE:
            continue
        b = t // BLOQUE
        if b:
            trayecto[b] = trayecto[b-1] + abs(p-cierres[b-1])
        izq = max(0, b-16)
        vz = cierres[izq:b+1]
        minimo, maximo = vz.min(), vz.max()
        rasgos[b, 0] = 100 * (p-cierres[0]) // cierres[0]
        rasgos[b, 1] = 1000 * (trayecto[b]-trayecto[max(0,b-4)]) // (p*max(1,min(b,4)))
        rasgos[b, 2] = 1000 * (trayecto[b]-trayecto[izq]) // (p*max(1,min(b,16)))
        rasgos[b, 3] = 100 * (p-minimo) // max(1,maximo-minimo)
        rasgos[b, 4] = min(64, espera//BLOQUE)
        voto_neto = 0
        for j in range(6):
            h = HORIZONTES[j]
            a = max(0, b-h)
            dif = p-cierres[a]
            votos[b, j] = (dif>0)-(dif<0) if b>=h else 0
            rasgos[b, 5+j] = (100*dif//max(1,trayecto[b]-trayecto[a])) if b>=h else 0
            # Decisión en comienzos de bloque. Tanto entrada como salida llevan un tick de retraso.
            inicio = b-h-1
            if inicio >= h:
                mov = np.int64(precios[(b-1)*BLOQUE+1])-np.int64(precios[inicio*BLOQUE+1])
                anterior = aciertos[j]
                atenuado = (1 if anterior>=0 else -1)*(abs(anterior)*15//16)
                aciertos[j] = atenuado + 16*votos[inicio,j]*mov
                magnitudes[j] = magnitudes[j]*15//16 + 16*abs(mov)
            voto_neto += votos[b,j]*100*aciertos[j]//max(64,magnitudes[j])
        rasgos[b, 11] = voto_neto//6
    return proyeccion, rasgos


@njit(cache=True)
def politica(precios, sombra, orden_sombra, proyectadas, rasgos, modo, fraccion, umbral,
             plazo, arbol):
    """La fracción se expresa en dieciseisavos. El árbol usa umbrales enteros ya congelados."""
    caja, q, pendiente = 10000, 0, 0
    suelo = 0
    fin_compra = 0
    objetivo = 0
    cinta = np.zeros(len(precios), np.uint8)
    for t in range(len(precios)):
        p = np.int64(precios[t])
        caja, q = llena(caja, q, pendiente, p)
        previo = suelo
        if modo <= 1:
            suelo = fraccion
        elif modo == 2 and t%BLOQUE == 0:
            voto = rasgos[t//BLOQUE, 11]
            suelo = min(16, 2*fraccion) if voto >= umbral else (0 if voto <= -umbral else fraccion)
        elif modo == 3:
            if proyectadas[t] > 0:
                fin_compra = t
                suelo = 0
            elif t>=fin_compra:
                suelo = 0
            if proyectadas[t] == 0 and t>=fin_compra and t%BLOQUE==0 and t>=BLOQUE:
                i = 0
                while arbol[i,0] >= 0:
                    valor = rasgos[t//BLOQUE,arbol[i,0]]
                    i = arbol[i,2] if valor<=arbol[i,1] else arbol[i,3]
                if arbol[i,4] >= umbral:
                    suelo = fraccion
                    fin_compra = t+plazo
        valor = caja+p*q
        valor_sombra = sombra[t,0]+p*sombra[t,1]
        base = (valor*proyectadas[t]+valor_sombra//2)//valor_sombra
        if modo == 1:
            libre = max(0,valor-p*base)
            deseado = base + suelo*libre//(16*p)
        else:
            deseado = max(base, suelo*valor//(16*p))
        if suelo==0 and caja==sombra[t,0] and q==sombra[t,1]:
            pendiente = int(orden_sombra[t])
            objetivo = deseado
        else:
            if t==0 or suelo!=previo or orden_sombra[t] or 16*abs(deseado-q)*p>valor:
                objetivo = deseado
            pendiente = orden_hacia(caja,q,objetivo,p)
        cinta[t] = pendiente
    return cinta


def ejemplos(precios, proyectadas, rasgos, plazo):
    """Beneficio neto por comprometer hasta 5.000 en una entrada durante la espera."""
    entradas = np.flatnonzero(proyectadas>0)
    inicio = np.arange(BLOQUE,len(precios)-2,BLOQUE)
    inicio = inicio[proyectadas[inicio]==0]
    indices = np.searchsorted(entradas,inicio,side='right')
    proxima = np.r_[entradas,len(precios)][indices]
    fin = np.minimum(inicio+plazo,proxima)
    ok = fin+1<len(precios)
    inicio, fin = inicio[ok],fin[ok]
    p = precios.astype(np.int64)
    lote = np.minimum(63,4995//p[inicio])
    y = np.clip(lote*(p[fin+1]-p[inicio+1])-10,-1500,1500)
    return rasgos[inicio//BLOQUE], y
