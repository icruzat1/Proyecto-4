#!/usr/bin/env python3
"""Compara tres firmwares fijos en las 60 rondas identificadas del estudio de 23.000."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

import numpy as np

from comparar_practicas import ROOT, leer_practica, medir
from evaluar_feedback23 import quote, replay
from reference import INITIAL_CASH, simulate_trader
from swing30 import Swing30Trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader

PANEL = ROOT / 'evidence/competition/feedback_23k'
SALIDA = ROOT / 'build/swing_60_mercados'
MERCADOS = ('AAPL', 'AMD', 'META', 'NFLX')
VERSIONES = {'swing30': Swing30Trader, 'swing30_v2': Swing30V2Trader, 'swing30_v3': Swing30V3Trader}
PARES = [('swing30', 'swing30_v2'), ('swing30_v2', 'swing30_v3'), ('swing30', 'swing30_v3')]
OBJETIVO = 23000


def leer(ruta):
    with ruta.open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def guardar(nombre, filas):
    with (SALIDA / nombre).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(filas)


def clave(fila):
    return fila['mercado'], fila['inicio'], fila['fin'], int(fila['offset'])


def cargar_panel():
    bloques = leer(PANEL / 'bloques_nuevos.csv')
    if Counter(r['mercado'] for r in bloques) != {m: 15 for m in MERCADOS}:
        raise ValueError('Se esperaban 15 rondas para cada una de las cuatro empresas.')
    anteriores = {clave(r): r for r in leer(PANEL / 'evaluacion_nueva.csv')
                  if (r['grupo'], r['ancla'], r['escala'], r['modelo']) == ('nuevos', '128', '508', 'Swing30')}
    if len(anteriores) != len(bloques):
        raise ValueError('No se encuentra la referencia histórica para cada ronda.')
    with np.load(PANEL / 'insumos_nuevos.npz', allow_pickle=False) as archivo:
        if set(archivo.files) != {r['clave'] for r in bloques} or len(archivo.files) != len(bloques):
            raise ValueError('Los identificadores de los precios difieren del manifiesto.')
        ultima_fecha = {}
        for r in sorted(bloques, key=clave):
            m = r['mercado']
            if r['inicio'] <= ultima_fecha.get(m, ''):
                raise ValueError(f'Rondas solapadas en {m}.')
            ultima_fecha[m] = r['fin']
            raw = archivo[r['clave']]
            if raw.shape != (20000,) or len(raw) != int(r['ticks']) or int(r['sesiones']) != 52:
                raise ValueError(f'Cantidad errónea de sesiones o ticks en {r["clave"]}.')
            if sha256(raw.astype('<f8').tobytes()).hexdigest() != r['raw_sha256']:
                raise ValueError(f'Los precios originales difieren en {r["clave"]}.')
            yield r, quote(raw, anchor=128, scale=508), anteriores[clave(r)]


def evaluar(precios):
    enteros = precios.tolist()
    for version, clase in VERSIONES.items():
        finanzas, filas = simulate_trader(enteros, clase(), trace=True)
        datos = medir(filas)
        siguiente = bytes(int(f['next_decision'], 16) for f in filas)
        cierre, caida, comisiones = replay(precios, np.frombuffer(siguiente, dtype=np.uint8))
        if (cierre, comisiones, round(float(caida) * 100, 4)) != (
                datos['patrimonio'], datos['comisiones'], datos['caida_max_pct']):
            raise RuntimeError(f'La reconstrucción independiente de la cartera difiere para {version}.')
        if finanzas['equity'] != datos['patrimonio'] or finanzas['orders'] != datos['ordenes']:
            raise RuntimeError('La cuenta y la traza de órdenes deben producir el mismo resultado.')
        yield dict(version=version, cierre=datos['patrimonio'], ordenes=datos['ordenes'],
                   comisiones=datos['comisiones'], caida_max_pct=datos['caida_max_pct'],
                   caja=datos['caja'], acciones=datos['acciones'], ultimo_precio=enteros[-1],
                   sha256_ordenes_calculadas=sha256(siguiente).hexdigest())


def resumir(rondas):
    resumen, cambios = [], []
    for mercado in (*MERCADOS, 'TOTAL'):
        grupo = [r for r in rondas if mercado == 'TOTAL' or r['mercado'] == mercado]
        por_version = {}
        for version in VERSIONES:
            muestra = [r for r in grupo if r['version'] == version]
            por_version[version] = {r['clave']: r['cierre'] for r in muestra}
            cierres = list(por_version[version].values())
            resumen.append(dict(mercado=mercado, version=version, rondas=len(cierres), mediana=median(cierres),
                                llegan_23000=sum(v >= OBJETIVO for v in cierres), bajo_10000=sum(v < INITIAL_CASH for v in cierres),
                                peor_cierre=min(cierres), mejor_cierre=max(cierres),
                                caida_max_mediana_pct=median(r['caida_max_pct'] for r in muestra),
                                peor_caida_pct=max(r['caida_max_pct'] for r in muestra)))
        for anterior, nueva in PARES:
            a, b = por_version[anterior], por_version[nueva]
            if a.keys() != b.keys():
                raise ValueError('Las comparaciones requieren exactamente las mismas rondas.')
            diferencia = [b[k] - a[k] for k in a]
            cambios.append(dict(mercado=mercado, anterior=anterior, nueva=nueva, rondas=len(a),
                                mejores=sum(v > 0 for v in diferencia), empates=diferencia.count(0),
                                peores=sum(v < 0 for v in diferencia), mediana_diferencias=median(diferencia),
                                diferencia_medianas=median(b.values()) - median(a.values()),
                                llega_solo_nueva=sum(b[k] >= OBJETIVO > a[k] for k in a),
                                llega_solo_anterior=sum(a[k] >= OBJETIVO > b[k] for k in a)))
    return resumen, cambios


def fechas_de_practica_meta(fila):
    # Intervalo identificado en el informe anterior. Solo se cotejan fechas del manifiesto.
    return fila['mercado'] == 'META' and fila['inicio'] <= '2022-05-09' and fila['fin'] >= '2022-02-23'


def rondas_comparadas(rondas):
    por_clave = {}
    for r in rondas:
        datos = por_clave.setdefault(r['clave'], dict(mercado=r['mercado'], inicio=r['inicio'], fin=r['fin'],
                                                     comparte_fechas_practica_meta=int(fechas_de_practica_meta(r))))
        datos[r['version']] = r['cierre']
    for r in por_clave.values():
        r['diferencia_v3_v2'] = r['swing30_v3'] - r['swing30_v2']
    return list(por_clave.values())


def comprobar_rtl(nombre, precios, esperados):
    ruta = SALIDA / (nombre + '.csv')
    with ruta.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('tick', 'price'))
        w.writerows(enumerate(precios.tolist()))
    controles = []
    for version in VERSIONES:
        tag = 'panel60_' + nombre.lower().replace('-', '_')
        subprocess.run([sys.executable, 'tools/project.py', 'sim', '--variant', version, '--engine', 'verilator',
                        '--ticks', str(len(precios)), '--series', ruta.relative_to(ROOT).as_posix(), '--tag', tag],
                       cwd=ROOT, check=True)
        carpeta = ROOT / 'build' / version / tag
        datos = json.loads((carpeta / 'summary.json').read_text())
        huella = sha256(bytes(int(r['next_decision'], 16) for r in leer(carpeta / 'computed.csv'))).hexdigest()
        r = esperados[version]
        if (datos['ticks'], datos['financial']['equity'], datos['financial']['commissions'], huella) != (
                len(precios), r['cierre'], r['comisiones'], r['sha256_ordenes_calculadas']):
            raise RuntimeError(f'El procesador difiere en {nombre} con {version}.')
        controles.append(dict(clave=nombre, version=version, ticks=datos['ticks'], cierre=r['cierre'],
                              controles='5/5', latencia_max_ciclos=datos['timing']['latency_cycles']['maximum'],
                              sha256_ordenes_calculadas=huella))
    return controles


def main(rtl):
    SALIDA.mkdir(parents=True, exist_ok=True)
    rondas, primeras, objetivos = [], {}, {}
    for bloque, precios, previo in cargar_panel():
        sesiones = {k: bloque[k] for k in ('clave', 'mercado', 'inicio', 'fin', 'offset', 'sesiones', 'ticks')}
        huella = sha256(precios.astype('uint8').tobytes()).hexdigest()
        esperados = {}
        for resultado in evaluar(precios):
            v = resultado['version']
            if v == 'swing30' and (resultado['cierre'], resultado['comisiones'], resultado['caida_max_pct']) != (
                    int(previo['final']), int(previo['comisiones']), float(previo['caida_pct'])):
                raise RuntimeError(f'Swing30 difiere del ensayo publicado en {bloque["clave"]}.')
            esperados[v] = resultado
            rondas.append(dict(**sesiones, sha256_precios=huella, **resultado))
        caso = bloque['clave'], precios, esperados
        primeras.setdefault(bloque['mercado'], caso)
        if any(r['cierre'] >= OBJETIVO for r in esperados.values()):
            objetivos[bloque['clave']] = caso
    resumen, cambios = resumir(rondas)
    guardar('rondas.csv', rondas)
    guardar('por_mercado.csv', resumen)
    guardar('comparacion_pareada.csv', cambios)
    guardar('rondas_comparadas.csv', rondas_comparadas(rondas))
    resto = [r for r in rondas if not fechas_de_practica_meta(r)]
    resumen_58, _ = resumir(resto)
    guardar('sin_solapamiento_meta.csv', [r for r in resumen_58 if r['mercado'] == 'TOTAL'])
    practica = np.asarray(leer_practica(), dtype=np.int64)
    guardar('control_practica.csv', list(evaluar(practica)))
    if rtl:
        controles = []
        # Cuatro fechas elegidas por cronología, más las rondas sobre la meta para verificar esos aciertos.
        elegidas = {primeras[m][0]: primeras[m] for m in MERCADOS}
        elegidas.update(objetivos)
        for caso in elegidas.values():
            controles.extend(comprobar_rtl(*caso))
        guardar('comprobacion_rtl.csv', controles)
    for fila in resumen:
        print(fila['mercado'], fila['version'], fila['mediana'], fila['llegan_23000'], fila['bajo_10000'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rtl', action='store_true', help='Verifica en RTL la primera ronda de cada empresa y cada ronda que llegó a 23.000.')
    main(parser.parse_args().rtl)
