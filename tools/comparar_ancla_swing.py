#!/usr/bin/env python3
"""Compara Ancla y Swing con las referencias de la pauta en series emparejadas."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import median
import subprocess
import sys

import numpy as np

from comparar_practicas import ROOT, leer_practica, medir
from medir_swing_por_mercado import cargar_panel, fechas_de_practica_meta
from evaluar_feedback23 import quote, replay
from compare import course_benchmark
from reference import Account, COMMISSION, INITIAL_CASH, simulate_trader
from ancla import AnclaTrader
from swing30 import Swing30Trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader

OUT = ROOT / 'build/ancla_swing_enunciado'
HIST = ROOT / 'evidence/competition/contraste_maestra23'
STRATEGIES = {'ancla': AnclaTrader, 'swing30': Swing30Trader,
              'swing30_v2': Swing30V2Trader, 'swing30_v3': Swing30V3Trader}


class CausalBuyHold:
    """Usa el precio inicial para fijar el objetivo y compra en lotes de hasta 63."""
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.target = None

    def receive(self, price):
        if self.target is None:
            self.target = (INITIAL_CASH - COMMISSION) // price
        self.account.execute(self.pending, price)
        quantity = min(63, self.target - self.account.shares,
                       max(0, self.account.cash - COMMISSION) // price)
        self.pending = 64 | quantity if quantity else 0
        return self.pending


def read(path):
    with path.open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def official_buy_hold(prices):
    quantity = (INITIAL_CASH - COMMISSION) // int(prices[0])
    cash = INITIAL_CASH - COMMISSION - quantity * int(prices[0])
    peak = INITIAL_CASH
    drawdown = 0
    drawdown_pct = 0.0
    for price in prices:
        equity = cash + quantity * int(price)
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
        drawdown_pct = max(drawdown_pct, 100 * (peak - equity) / peak)
    observed = course_benchmark(prices)
    if (equity, 1, COMMISSION, drawdown) != observed:
        raise RuntimeError('La referencia no reproduce la fórmula del banco del curso.')
    return dict(cierre=equity, ordenes=1, comisiones=COMMISSION, caida_max_pct=round(drawdown_pct, 4),
                caja=cash, acciones=quantity, ultimo_precio=int(prices[-1]), sha256_ordenes_calculadas='')


def replay_trader(prices, trader):
    finanzas, rows = simulate_trader(prices.tolist(), trader, trace=True)
    result = medir(rows)
    orders = bytes(int(r['next_decision'], 16) for r in rows)
    end, dd, fees = replay(prices, np.frombuffer(orders, dtype=np.uint8))
    if (end, fees, round(float(dd) * 100, 4), finanzas['orders']) != (result['patrimonio'],
            result['comisiones'], result['caida_max_pct'], result['ordenes']):
        raise RuntimeError('La cartera no coincide con la reconstrucción independiente.')
    return dict(cierre=end, ordenes=result['ordenes'], comisiones=fees,
                caida_max_pct=result['caida_max_pct'], caja=result['caja'], acciones=result['acciones'],
                ultimo_precio=int(prices[-1]), sha256_ordenes_calculadas=sha256(orders).hexdigest())


def run_one(group, info, prices, reference=None):
    base = dict(grupo=group, clave=info['clave'], mercado=info['mercado'], inicio=info['inicio'],
                fin=info['fin'], ticks=len(prices), sha256_precios=sha256(prices.astype('uint8').tobytes()).hexdigest())
    rows = [dict(**base, estrategia='no_operar', cierre=INITIAL_CASH, ordenes=0, comisiones=0,
                 caida_max_pct=0, caja=INITIAL_CASH, acciones=0, ultimo_precio=int(prices[-1]),
                 sha256_ordenes_calculadas=''),
            dict(**base, estrategia='comprar_mantener_banco', **official_buy_hold(prices)),
            dict(**base, estrategia='comprar_mantener_spi', **replay_trader(prices, CausalBuyHold()))]
    for name, cls in STRATEGIES.items():
        data = replay_trader(prices, cls())
        if reference is not None and name == 'swing30':
            if (data['cierre'], data['comisiones'], data['caida_max_pct']) != (
                    int(reference['final']), int(reference['comisiones']), float(reference['caida_pct'])):
                raise RuntimeError('El Swing30 original difiere de la evaluación histórica previa.')
        rows.append(dict(**base, estrategia=name, **data))
    return rows


def load_reserve():
    manifest = read(HIST / 'reserva_fechas.csv')
    if Counter(r['mercado'] for r in manifest) != {'AAPL': 2, 'AMD': 12, 'META': 12}:
        raise ValueError('El conjunto de reserva difiere de los 26 períodos identificados.')
    with np.load(HIST / 'reserva_precios.npz', allow_pickle=False) as data:
        if set(data.files) != {r['clave'] for r in manifest}:
            raise ValueError('El manifiesto y la reserva no coinciden.')
        for row in manifest:
            raw = data[row['clave']]
            if len(raw) != 20000 or sha256(raw.astype('<f8').tobytes()).hexdigest() != row['sha256']:
                raise ValueError('La huella de la reserva difiere en ' + row['clave'])
            yield row, quote(raw)


def group_summary(rows):
    result = []
    for group in ('practica', 'historicos_60', 'historicos_58', 'reserva_26'):
        group_rows = [r for r in rows if r['grupo'] == group]
        for market in ('TOTAL', 'AAPL', 'AMD', 'META', 'NFLX'):
            subset = [r for r in group_rows if market == 'TOTAL' or r['mercado'] == market]
            if not subset:
                continue
            bench = {r['clave']: r['cierre'] for r in subset if r['estrategia'] == 'comprar_mantener_banco'}
            for strategy in ('no_operar', 'comprar_mantener_banco', 'comprar_mantener_spi', *STRATEGIES):
                selected = [r for r in subset if r['estrategia'] == strategy]
                endings = [r['cierre'] for r in selected]
                excess = [r['cierre'] - bench[r['clave']] for r in selected]
                result.append(dict(grupo=group, mercado=market, estrategia=strategy, rondas=len(endings),
                                   patrimonio_mediano=median(endings), supera_referencia=sum(v > 0 for v in excess),
                                   empata_referencia=excess.count(0), exceso_mediano=median(excess),
                                   bajo_capital=sum(v < INITIAL_CASH for v in endings),
                                   supera_23000=sum(v >= 23000 for v in endings),
                                   caida_max_mediana_pct=median(r['caida_max_pct'] for r in selected),
                                   peor_cierre=min(endings), comisiones_mediana=median(r['comisiones'] for r in selected)))
    return result


def paired(rows):
    result = []
    for group in ('practica', 'historicos_60', 'historicos_58', 'reserva_26'):
        for market in ('TOTAL', 'AAPL', 'AMD', 'META', 'NFLX'):
            subset = [r for r in rows if r['grupo'] == group and (market == 'TOTAL' or r['mercado'] == market)]
            if not subset:
                continue
            base = {r['clave']: r['cierre'] for r in subset if r['estrategia'] == 'ancla'}
            for name in ('swing30', 'swing30_v2', 'swing30_v3'):
                other = {r['clave']: r['cierre'] for r in subset if r['estrategia'] == name}
                if base.keys() != other.keys():
                    raise RuntimeError('La comparación requiere idénticas rondas para cada estrategia.')
                differences = [base[k] - other[k] for k in base]
                result.append(dict(grupo=group, mercado=market, comparada=name, rondas=len(base),
                                   gana_ancla=sum(v > 0 for v in differences), empates=differences.count(0),
                                   gana_swing=sum(v < 0 for v in differences), diferencia_mediana=median(differences)))
    return result


def main(rtl):
    OUT.mkdir(parents=True, exist_ok=True)
    examples, allrows, dates60 = {}, [], []
    practice = np.asarray(leer_practica(), dtype=np.int64)
    info = {'clave': 'practica', 'mercado': 'sin_identificador', 'inicio': '', 'fin': ''}
    allrows += run_one('practica', info, practice)
    examples['practica'] = (practice, allrows[-4:])
    for row, prices, ref in cargar_panel():
        out = run_one('historicos_60', row, prices, ref)
        allrows += out
        if not fechas_de_practica_meta(row):
            allrows += [dict(r, grupo='historicos_58') for r in out]
        dates60.append((row['mercado'], row['inicio'], row['fin']))
        examples.setdefault(row['mercado'], (prices, out))
    for row, prices in load_reserve():
        if any(row['mercado'] == m and row['inicio'] <= fin and inicio <= row['fin'] for m, inicio, fin in dates60):
            raise RuntimeError('La reserva se superpone con los 60 períodos del mismo activo.')
        allrows += run_one('reserva_26', row, prices)
    summary = group_summary(allrows)
    comparisons = paired(allrows)
    write('rondas.csv', allrows)
    write('resumen.csv', summary)
    write('ancla_frente_a_swing.csv', comparisons)
    if rtl:
        reports = []
        for label, (prices, results) in examples.items():
            file = OUT / (label + '.csv')
            with file.open('w', newline='') as f:
                writer = csv.writer(f, lineterminator='\n')
                writer.writerow(('tick', 'price'))
                writer.writerows(enumerate(prices.tolist()))
            tag = 'comparar_' + label.lower()
            subprocess.run([sys.executable, 'tools/project.py', 'sim', '--variant', 'ancla', '--engine', 'verilator',
                            '--ticks', str(len(prices)), '--series', file.relative_to(ROOT).as_posix(), '--tag', tag],
                           cwd=ROOT, check=True)
            folder = ROOT / 'build/ancla' / tag
            import json
            data = json.loads((folder / 'summary.json').read_text())
            expected = next(r for r in results if r['estrategia'] == 'ancla')
            observed = bytes(int(r['next_decision'], 16) for r in read(folder / 'computed.csv'))
            if (data['financial']['equity'], data['financial']['commissions'], sha256(observed).hexdigest()) != (
                    expected['cierre'], expected['comisiones'], expected['sha256_ordenes_calculadas']):
                raise RuntimeError('El RTL de Ancla difiere de la referencia en ' + label)
            reports.append(dict(serie=label, ticks=data['ticks'], cierre=expected['cierre'],
                                ordenes=expected['ordenes'], latencia_max_ciclos=data['timing']['latency_cycles']['maximum'],
                                controles='5/5', sha256_ordenes_calculadas=sha256(observed).hexdigest()))
        write('comprobacion_ancla_rtl.csv', reports)
    for r in summary:
        if r['mercado'] == 'TOTAL':
            print(r['grupo'], r['estrategia'], r['rondas'], r['patrimonio_mediano'],
                  r['supera_referencia'], r['exceso_mediano'], r['bajo_capital'])
    for r in comparisons:
        if r['mercado'] == 'TOTAL':
            print(r['grupo'], 'ancla_vs', r['comparada'], r['gana_ancla'], r['empates'], r['gana_swing'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rtl', action='store_true', help='Simula Ancla en la práctica y la primera ronda de cada empresa.')
    main(p.parse_args().rtl)
