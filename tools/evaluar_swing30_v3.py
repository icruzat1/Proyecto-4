#!/usr/bin/env python3
"""Selecciona la salida por retroceso y reproduce su comparación en la práctica del curso."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

from comparar_practicas import BLOQUE, ROOT, leer_practica, medir
from reference import INITIAL_CASH, simulate_trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader

SALIDA = ROOT / 'build/practica_v3'
VERSIONES = {'swing30_v2': Swing30V2Trader, 'swing30_v3': Swing30V3Trader}
# En caso de empate completo se mantiene la primera alternativa, empezando por la v2.
OPCIONES = [('base', 0, 0), ('proteccion', 8, 4), ('proteccion', 12, 6), ('proteccion', 16, 8),
            ('refuerzo', 2, 0), ('refuerzo', 4, 0), ('perdida', 12, 0), ('perdida', 16, 0),
            ('salida_temprana', 64, 4), ('salida_temprana', 128, 6), ('objetivo', 12, 0), ('objetivo', 16, 0)]


class Ensayo(Swing30V2Trader):
    """Una sola modificación por ensayo en posiciones ordinarias, con entrada superior a 76."""
    def __init__(self, regla, p, q):
        super().__init__()
        self.regla, self.p, self.q = regla, p, q

    def reinforcement_price_ok(self, price):
        if self.regla == 'refuerzo' and self.entry > 76 and price < self.entry + self.p:
            return False
        return super().reinforcement_price_ok(price)

    def decide(self, price, deviation):
        if self.account.shares and self.entry > 76:
            ganancia = price - self.entry
            max_ganancia = self.pivot - self.entry
            if self.regla == 'proteccion' and max_ganancia >= self.p and self.pivot - price >= self.q:
                self.liquidating = True
            elif self.regla == 'perdida' and ganancia <= -self.p:
                self.liquidating = True
            elif self.regla == 'objetivo' and not self.active_market and ganancia >= self.p:
                self.liquidating = True
            elif (self.regla == 'salida_temprana' and self.was_holding and self.tick + 1 - self.opened >= self.p
                  and max_ganancia < 4 and ganancia <= -self.q):
                self.liquidating = True
        return super().decide(price, deviation)


def escribir(nombre, filas):
    with (SALIDA / nombre).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(filas)


def corrida(precios, trader):
    _, filas = simulate_trader(precios, trader, trace=True)
    return filas


def seleccionar(desarrollo):
    bloques = [desarrollo[i:i + 2500] for i in range(0, len(desarrollo), 2500)]
    muestras = [desarrollo, *bloques]
    base = [medir(corrida(p, Swing30V2Trader())) for p in muestras]
    resultados = []
    for nombre, p, q in OPCIONES:
        m = [medir(corrida(precios, Ensayo(nombre, p, q))) for precios in muestras]
        dif = [a['patrimonio'] - b['patrimonio'] for a, b in zip(m[1:], base[1:])]
        admite = (m[0]['patrimonio'] >= base[0]['patrimonio'] and sum(x < 0 for x in dif) <= 1
                  and m[0]['caida_max_pct'] <= base[0]['caida_max_pct'] + 2)
        resultados.append(dict(rule=nombre, p=p, q=q, cierre=m[0]['patrimonio'], dd=m[0]['caida_max_pct'],
                               b1=dif[0], b2=dif[1], b3=dif[2], b4=dif[3], mediana=median(dif),
                               minimo=min(dif), admisible=int(admite)))
    escribir('desarrollo.csv', resultados)
    elegida = max((r for r in resultados if r['admisible']), key=lambda r: (r['mediana'], r['minimo'], r['cierre']))
    (SALIDA / 'regla_elegida.json').write_text(json.dumps(elegida, indent=2) + '\n')
    if (elegida['rule'], elegida['p'], elegida['q']) != ('proteccion', 16, 8):
        raise ValueError('La selección de desarrollo difiere de la regla implementada en v3.')
    return elegida


def regimenes(precios, filas, variante):
    # El régimen atribuido al cambio de t usa únicamente los precios conocidos hasta t-1.
    agregado = {k: dict(variante=variante, regimen=k, ticks=0, cambio=0)
                for k in ('inicio', 'alza', 'lateral', 'baja')}
    anterior = INITIAL_CASH
    for t, fila in enumerate(filas):
        nombre = 'inicio'
        if t >= 257:
            movimiento = precios[t - 1] - precios[t - 257]
            nombre = 'alza' if movimiento >= 8 else 'baja' if movimiento <= -8 else 'lateral'
        grupo = agregado[nombre]
        grupo['ticks'] += 1
        grupo['cambio'] += fila['equity'] - anterior
        anterior = fila['equity']
    if sum(g['cambio'] for g in agregado.values()) != anterior - INITIAL_CASH:
        raise ValueError('Los cambios por régimen deben reconstruir la ganancia de la ronda.')
    return list(agregado.values())


def verificar_rtl(engine, precios, inicio, fin, tag):
    ruta = ROOT / 'tb/practica.csv'
    if (inicio, fin) != (0, len(precios)):
        ruta = SALIDA / (tag + '.csv')
        with ruta.open('w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['tick', 'price'])
            w.writerows(enumerate(precios[inicio:fin]))
    for variante in VERSIONES:
        subprocess.run([sys.executable, 'tools/project.py', 'sim', '--variant', variante, '--series',
                        ruta.relative_to(ROOT).as_posix(), '--engine', engine, '--ticks', str(fin - inicio),
                        '--tag', 'v3_' + tag], cwd=ROOT, check=True)


def ventanas_moviles(precios):
    ventanas = []
    for inicio in range(0, len(precios) - BLOQUE + 1, 500):
        ventana = dict(desde=inicio, hasta=inicio + BLOQUE - 1)
        for variante, clase in VERSIONES.items():
            metricas, _ = simulate_trader(precios[inicio:inicio + BLOQUE], clase())
            ventana[variante] = metricas['equity']
        ventana['diferencia'] = ventana['swing30_v3'] - ventana['swing30_v2']
        ventanas.append(ventana)
    escribir('ventanas_moviles.csv', ventanas)


def evaluar(engine):
    SALIDA.mkdir(parents=True, exist_ok=True)
    precios = leer_practica()
    elegida = seleccionar(precios[:10000])
    configuraciones = [('completa', 0, len(precios)), ('mitad_final', 10000, len(precios))]
    configuraciones.extend((f'tramo_{i:05}', i, i + BLOQUE) for i in range(0, len(precios), BLOQUE))
    resumen, regimen, trazas = [], [], {}
    for tag, inicio, fin in configuraciones:
        for nombre, clase in VERSIONES.items():
            filas = corrida(precios[inicio:fin], clase())
            resumen.append(dict(variante=nombre, prueba=tag, desde=inicio, hasta=fin - 1, **medir(filas)))
            if tag == 'completa':
                trazas[nombre] = filas
                regimen.extend(regimenes(precios, filas, nombre))
                if clase is Swing30V3Trader and filas != corrida(precios, Ensayo(elegida['rule'], elegida['p'], elegida['q'])):
                    raise ValueError('La v3 debe reproducir todas las filas de la regla de desarrollo.')
                for i in range(0, len(precios), BLOQUE):
                    anterior = filas[i - 1] if i else {'equity': INITIAL_CASH, 'shares': 0}
                    bloque = medir(filas[i:i + BLOQUE], anterior['equity'], anterior['shares'])
                    resumen.append(dict(variante=nombre, prueba='continua', desde=i, hasta=i + BLOQUE - 1, **bloque))
        if engine:
            verificar_rtl(engine, precios, inicio, fin, tag)
    escribir('resumen.csv', resumen)
    escribir('regimenes.csv', regimen)
    ventanas_moviles(precios)
    with (SALIDA / 'carteras.csv').open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        campos = ('decision', 'next_decision', 'cash', 'shares', 'equity')
        w.writerow(['tick', 'price', *(k + '_' + v for v in VERSIONES for k in campos)])
        for a, b in zip(*trazas.values()):
            w.writerow([a['tick'], a['price'], *(r[k] for r in (a, b) for k in campos)])
    for r in resumen:
        if r['prueba'] in ('completa', 'mitad_final'):
            print(r['prueba'], r['variante'], r['patrimonio'], 'caída', r['caida_max_pct'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rtl', choices=('verilator', 'iverilog'), help='Coteja también las doce simulaciones del procesador.')
    evaluar(parser.parse_args().rtl)
