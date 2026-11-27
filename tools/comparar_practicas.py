#!/usr/bin/env python3
"""Compara Swing30 y Swing30 v2 en el practica.csv multimercado del curso."""
import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
from reference import COMMISSION, INITIAL_CASH, simulate_trader
from swing30 import Swing30Trader
from swing30_v2 import Swing30V2Trader


class SoloRefuerzo(Swing30V2Trader):
    stale_gain = Swing30Trader.stale_gain


class SoloSalida(Swing30Trader):
    stale_gain = Swing30V2Trader.stale_gain


PRACTICA = ROOT / 'tb/practica.csv'
FIRMA_PRECIOS = '1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113'
# Cuartos cronológicos para auditoría. El archivo no asigna empresas a los ticks.
BLOQUE = 5_000


def leer_practica():
    with PRACTICA.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ['tick', 'price']:
            raise ValueError('El CSV del curso debe contener tick y price.')
        precios = []
        for i, row in enumerate(reader):
            precio = int(row['price'])
            if int(row['tick']) != i or not 1 <= precio <= 255:
                raise ValueError(f'Fila de práctica inválida en el tick {i}.')
            precios.append(precio)
    if len(precios) != 20_000 or hashlib.sha256(bytes(precios)).hexdigest() != FIRMA_PRECIOS:
        raise ValueError('tb/practica.csv difiere de la práctica multimercado de 20.000 precios.')
    return precios


def medir(filas, patrimonio_inicial=INITIAL_CASH, acciones_previas=0):
    pico = patrimonio_inicial
    caida = caida_pct = ordenes = 0
    for fila in filas:
        patrimonio = fila['equity']
        pico = max(pico, patrimonio)
        caida = max(caida, pico - patrimonio)
        caida_pct = max(caida_pct, 100 * (pico - patrimonio) / pico)
        if fila['shares'] != acciones_previas:
            ordenes += 1
        acciones_previas = fila['shares']
    cierre = filas[-1]
    return dict(patrimonio_inicial=patrimonio_inicial, patrimonio=cierre['equity'],
                cambio=cierre['equity'] - patrimonio_inicial, caja=cierre['cash'],
                acciones=cierre['shares'], ordenes=ordenes, comisiones=ordenes * COMMISSION,
                caida_max_unidades=caida, caida_max_pct=round(caida_pct, 4))


def simular_rtl(engine, ruta, tag, ticks):
    for variante in ('swing30', 'swing30_v2'):
        subprocess.run([sys.executable, 'tools/project.py', 'sim', '--variant', variante,
                        '--series', ruta.relative_to(ROOT).as_posix(), '--engine', engine,
                        '--ticks', str(ticks), '--tag', tag], cwd=ROOT, check=True)


def simular_tramos_rtl(engine, precios):
    destino = ROOT / 'build/multimercado'
    destino.mkdir(parents=True, exist_ok=True)
    for inicio in range(0, len(precios), BLOQUE):
        tramo = precios[inicio:inicio + BLOQUE]
        tag = f'multimercado_{inicio:05}_{inicio + len(tramo) - 1:05}'
        ruta = destino / (tag + '.csv')
        with ruta.open('w', newline='', encoding='ascii') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(('tick', 'price'))
            w.writerows(enumerate(tramo))
        simular_rtl(engine, ruta, tag, len(tramo))


def comprobar_pines(precios):
    from build_swing_selftest import pins

    destino = Path('build/swing30_v2/pines_practica')
    destino.mkdir(parents=True, exist_ok=True)
    imagen = Path('evidence/synthesis/swing30_v2/candidata/trade.bin')
    manifiesto = json.loads(imagen.with_name('resources.json').read_text())
    if hashlib.sha256(imagen.read_bytes()).hexdigest() != manifiesto['bitstream_sha256']:
        raise ValueError('La imagen de competencia difiere del archivo sintetizado.')
    _, filas = simulate_trader(precios[:256], Swing30V2Trader(), trace=True)
    vector = destino / 'primeros256.csv'
    with vector.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(filas)
    pins(destino, destino, 'competencia', imagen, 'tb_competencia_pines',
         'tb/tb_competencia_pines.sv',
         ['-Ptb_competencia_pines.NTICKS=256', f'-Ptb_competencia_pines.SERIE="{vector.as_posix()}"'])


def comparar(engine, probar_pines):
    precios = leer_practica()
    modelos = {'swing30': Swing30Trader, 'solo_refuerzo': SoloRefuerzo,
               'solo_salida': SoloSalida, 'swing30_v2': Swing30V2Trader}
    destino = ROOT / 'build/comparacion_practicas.csv'
    destino.parent.mkdir(parents=True, exist_ok=True)
    resultados = []
    trazas = {}

    def registrar(modo, variante, inicio, filas, inicial=INITIAL_CASH, acciones=0):
        resultados.append(dict(serie='practica.csv', modo=modo, variante=variante,
                               desde=inicio, hasta=inicio + len(filas) - 1, ticks=len(filas),
                               **medir(filas, inicial, acciones),
                               sha256_precios_csv_completo=FIRMA_PRECIOS))

    for variante, modelo in modelos.items():
        metricas, completa = simulate_trader(precios, modelo(), trace=True)
        registrar('completa', variante, 0, completa)
        print(f"{variante:15} {metricas['equity']:6}   {metricas['orders']:3} órdenes")
        if variante in ('swing30', 'swing30_v2'):
            trazas[variante] = completa
            for inicio in range(0, len(precios), BLOQUE):
                anteriores = completa[inicio - 1] if inicio else {'equity': INITIAL_CASH, 'shares': 0}
                fin = inicio + BLOQUE
                registrar('continua', variante, inicio, completa[inicio:fin],
                          anteriores['equity'], anteriores['shares'])
                _, reinicio = simulate_trader(precios[inicio:fin], modelo(), trace=True)
                registrar('reinicio', variante, inicio, reinicio)
    if engine:
        simular_rtl(engine, PRACTICA, 'multimercado_completa', len(precios))
        simular_tramos_rtl(engine, precios)
    if probar_pines:
        comprobar_pines(precios)
    with destino.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(resultados[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(resultados)
    # Las órdenes ejecutadas son las recibidas de la placa para el precio de esta fila.
    with (destino.parent / 'comparacion_por_tick.csv').open('w', newline='', encoding='ascii') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('tick', 'precio', 'patrimonio_swing30', 'patrimonio_v2',
                    'orden_swing30_hex', 'orden_v2_hex', 'caja_swing30', 'caja_v2',
                    'acciones_swing30', 'acciones_v2'))
        for a, b in zip(trazas['swing30'], trazas['swing30_v2']):
            w.writerow((a['tick'], a['price'], a['equity'], b['equity'], a['decision'], b['decision'],
                        a['cash'], b['cash'], a['shares'], b['shares']))
    print(destino.relative_to(ROOT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rtl', choices=('iverilog', 'verilator'),
                        help='Comprueba el RTL de ambas versiones en la ronda completa y en cuatro tramos con reinicio.')
    parser.add_argument('--pines', action='store_true',
                        help='Comprueba el bitstream de entrega con los primeros 256 ticks del archivo multimercado.')
    args = parser.parse_args()
    os.chdir(ROOT)
    comparar(args.rtl, args.pines)
