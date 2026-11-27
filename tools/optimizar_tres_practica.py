#!/usr/bin/env python3
"""Explora ajustes causales de Ancla y Swing usando solo practica.csv.

Protocolo fijado antes de evaluar: la primera mitad elige una modificación por
familia; la segunda mitad y la ronda completa aplican puertas de aceptación.
Los cortes son cronológicos y no se presentan como mercados etiquetados ni como
datos inéditos: toda la práctica ya fue usada en etapas anteriores del proyecto.
"""
import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
sys.path.insert(0, str(ROOT / 'tools'))
from ancla import AnclaTrader
from comparar_practicas import leer_practica, medir
from reference import COMMISSION, simulate_trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader

OUT = ROOT / 'evidence/competition/mejoras_tres_practica'


class AnclaEnsayo(AnclaTrader):
    def __init__(self, reserve=3000, buy=-4, sell=32, drift=24):
        super().__init__()
        self.reserve, self.buy, self.sell, self.drift = reserve, buy, sell, drift

    def decide(self, price):
        shares, cash = self.account.shares, self.account.cash
        if price <= 8:
            self.accumulating, self.exiting = True, False
            return 127 if cash >= price + COMMISSION else 0
        if self.accumulating and price >= 24:
            self.accumulating, self.exiting = False, True
        if self.exiting:
            if shares:
                return 128 | min(63, shares)
            self.exiting = False
        if self.accumulating:
            return 0
        drift = max(-self.drift, min(self.drift, self.anchor - self.opening))
        distance = 2 * (price - self.anchor) + drift
        if distance <= self.buy:
            quantity = min(63, max(0, cash - self.reserve - COMMISSION) // price)
            return 64 | quantity if quantity else 0
        if distance >= self.sell and shares:
            return 128 | min(63, shares)
        return 0


class SwingEnsayo(Swing30V2Trader):
    def __init__(self, version, gain=8, duration=256, band=4, cooldown=128,
                 stop=20, jump=32, pause=5, activation=16, retrace=8):
        super().__init__()
        self.version, self.stale_gain = version, gain
        self.duration, self.band, self.cooldown = duration, band, cooldown
        self.stop, self.jump, self.pause = stop, jump, pause
        self.activation, self.retrace = activation, retrace

    def reinforcement_price_ok(self, price):
        return price >= self.previous and self.entry <= price <= self.entry + self.band

    def decide(self, price, deviation):
        if (self.version == 3 and self.account.shares and self.entry > 76 and
                self.pivot >= self.entry + self.activation and price <= self.pivot - self.retrace):
            self.liquidating = True
        self.tick += 1
        shares = self.account.shares
        if self.was_holding != bool(shares):
            if shares:
                self.opened = self.tick
            else:
                self.next_quiet_entry = self.tick + self.cooldown
                self.liquidating = False
        self.was_holding = bool(shares)
        if abs(price - self.previous) >= self.jump:
            self.jump_pause = self.pause
        can_buy = self.jump_pause == 0
        self.jump_pause = max(0, self.jump_pause - 1)
        if not shares:
            signal = self.entry_order(price, deviation)
            if can_buy:
                if price <= 76:
                    return 127
                if self.active_market or self.tick >= self.next_quiet_entry:
                    return signal
            return 0
        if self.entry <= 76:
            sell = price >= self.entry + 64
        elif price <= self.entry - self.stop:
            sell = True
        elif self.active_market:
            self.rebound_low = None
            sell = price >= 240 or (price > 16 and price <= self.pivot - 24)
        else:
            recovered = deviation >= 8 * 64 and price >= self.entry + 12
            expired = self.tick - self.opened >= self.duration and price < self.entry + self.stale_gain
            sell = recovered or expired
        if sell or self.liquidating:
            self.liquidating = True
            return 128 | min(63, shares)
        if (can_buy and shares in (63, 126, 189) and self.reinforcement_price_ok(price)
                and self.account.cash >= 16 * price + COMMISSION):
            return 127
        return 0


# Cada alternativa cambia una sola regla; se fijaron antes de las mediciones.
OPTIONS = {
    'ancla': [('base', {}), ('reserva_1500', {'reserve': 1500}),
              ('reserva_2000', {'reserve': 2000}), ('reserva_4000', {'reserve': 4000}),
              ('reserva_5000', {'reserve': 5000}), ('compra_menos_8', {'buy': -8}),
              ('compra_cero', {'buy': 0}), ('venta_24', {'sell': 24}),
              ('venta_40', {'sell': 40}), ('deriva_12', {'drift': 12})],
    'swing_v2': [('base', {}), ('avance_4', {'gain': 4}), ('avance_12', {'gain': 12}),
                 ('espera_192', {'duration': 192}), ('espera_384', {'duration': 384}),
                 ('refuerzo_2', {'band': 2}), ('refuerzo_6', {'band': 6}),
                 ('reingreso_64', {'cooldown': 64}), ('reingreso_192', {'cooldown': 192}),
                 ('perdida_16', {'stop': 16}), ('perdida_24', {'stop': 24}),
                 ('salto_24', {'jump': 24}), ('salto_40', {'jump': 40}),
                 ('pausa_3', {'pause': 3}), ('pausa_7', {'pause': 7})],
    'swing_v3': [('base', {}), ('avance_4', {'gain': 4}), ('avance_12', {'gain': 12}),
                 ('espera_192', {'duration': 192}), ('espera_384', {'duration': 384}),
                 ('refuerzo_2', {'band': 2}), ('refuerzo_6', {'band': 6}),
                 ('reingreso_64', {'cooldown': 64}), ('reingreso_192', {'cooldown': 192}),
                 ('perdida_16', {'stop': 16}), ('perdida_24', {'stop': 24}),
                 ('proteccion_12_8', {'activation': 12}),
                 ('proteccion_20_8', {'activation': 20}),
                 ('proteccion_24_8', {'activation': 24}),
                 ('proteccion_16_6', {'retrace': 6}),
                 ('proteccion_16_10', {'retrace': 10})],
}


def make(family, params):
    if family == 'ancla':
        return AnclaEnsayo(**params)
    return SwingEnsayo(2 if family == 'swing_v2' else 3, **params)


def run(prices, trader):
    stats, rows = simulate_trader(prices, trader, trace=True)
    measured = medir(rows)
    if (stats['equity'], stats['orders'], stats['commissions'], stats['max_drawdown']) != (
            measured['patrimonio'], measured['ordenes'], measured['comisiones'], measured['caida_max_unidades']):
        raise AssertionError('Contabilidad inconsistente')
    return measured, rows


def write_rows(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    prices = leer_practica()
    OUT.mkdir(parents=True, exist_ok=True)
    source_sha = hashlib.sha256((ROOT / 'tb/practica.csv').read_bytes()).hexdigest()
    for family, real in [('ancla', AnclaTrader), ('swing_v2', Swing30V2Trader), ('swing_v3', Swing30V3Trader)]:
        _, a = run(prices, real())
        _, b = run(prices, make(family, {}))
        if a != b:
            raise RuntimeError(f'El modelo de ensayo {family} no reproduce la referencia')

    # Solo datos 0-9999 participan en la elección. Cada cuarto reinicia a 10.000.
    development = [('mitad_inicial', 0, 10000)] + [(f'desarrollo_{i+1}', i*2500, (i+1)*2500) for i in range(4)]
    evaluated, selected = [], {}
    for family, options in OPTIONS.items():
        scored = []
        baseline = {}
        for index, (name, params) in enumerate(options):
            measures = {}
            for tag, start, end in development:
                m, _ = run(prices[start:end], make(family, params))
                measures[tag] = m
                evaluated.append(dict(familia=family, candidata=name, fase=tag,
                                      inicio=start, fin=end-1, **m))
            if index == 0:
                baseline = measures
                continue
            deltas = [measures[f'desarrollo_{i+1}']['patrimonio'] - baseline[f'desarrollo_{i+1}']['patrimonio'] for i in range(4)]
            whole_delta = measures['mitad_inicial']['patrimonio'] - baseline['mitad_inicial']['patrimonio']
            wins, losses = sum(d > 0 for d in deltas), sum(d < 0 for d in deltas)
            acceptable = (whole_delta >= 100 and wins >= 1 and losses <= 1 and min(deltas) >= -500
                          and measures['mitad_inicial']['caida_max_pct'] <=
                          baseline['mitad_inicial']['caida_max_pct'] + 2)
            if acceptable:
                score = (wins - losses, statistics.median(deltas), min(deltas), whole_delta)
                scored.append((score, index, name, params, deltas, whole_delta))
        if scored:
            score, _, name, params, deltas, whole_delta = max(scored, key=lambda row:(row[0], -row[1]))
            selected[family] = dict(candidata=name, parametros=params, score=list(score),
                                    deltas_cuartos=deltas, delta_mitad_inicial=whole_delta)
        else:
            selected[family] = dict(candidata='base', parametros={}, razon='Sin alternativa elegible en desarrollo')
    (OUT / 'seleccion_fijada.json').write_text(json.dumps(selected, indent=2, ensure_ascii=False) + '\n')
    write_rows(OUT / 'desarrollo.csv', evaluated)

    # Aplicación de puertas ya fijadas a la segunda mitad y al total.
    validation = [('mitad_final', 10000, 20000), ('tramo_3', 10000, 15000),
                  ('tramo_4', 15000, 20000), ('completa', 0, 20000)]
    checks, verdicts = [], {}
    for family, chosen in selected.items():
        measures = {}
        for side, params in [('base', {}), ('candidata', chosen['parametros'])]:
            measures[side] = {}
            for tag, start, end in validation:
                m, _ = run(prices[start:end], make(family, params))
                measures[side][tag] = m
                checks.append(dict(familia=family, version=side, candidata=chosen['candidata'],
                                   fase=tag, inicio=start, fin=end-1, **m))
        b, c = measures['base'], measures['candidata']
        gates = dict(
            cambio_propuesto=chosen['candidata'] != 'base',
            mitad_final_no_baja=c['mitad_final']['patrimonio'] >= b['mitad_final']['patrimonio'],
            tramos_sin_perdida_mayor_500=all(c[t]['patrimonio'] >= b[t]['patrimonio'] - 500 for t in ('tramo_3','tramo_4')),
            caida_mitad_final_no_sube_mas_2pp=c['mitad_final']['caida_max_pct'] <= b['mitad_final']['caida_max_pct'] + 2,
            completa_no_baja=c['completa']['patrimonio'] >= b['completa']['patrimonio'],
            caida_completa_no_sube_mas_2pp=c['completa']['caida_max_pct'] <= b['completa']['caida_max_pct'] + 2,
        )
        verdicts[family] = dict(candidata=chosen['candidata'], parametros=chosen['parametros'],
                                aceptada=all(gates.values()), puertas=gates,
                                completa_base=b['completa'], completa_candidata=c['completa'],
                                mitad_final_base=b['mitad_final'], mitad_final_candidata=c['mitad_final'])
    write_rows(OUT / 'comprobacion.csv', checks)
    result = dict(serie='tb/practica.csv', sha256=source_sha,
                  alcance='La práctica completa era conocida; las fases no son datos inéditos.',
                  desarrollo='0-9999; cuatro tramos con reinicio de 2500',
                  comprobacion='10000-19999; dos tramos con reinicio de 5000 y ronda completa',
                  criterios_desarrollo='Mitad inicial +100, al menos un tramo superior, máximo un tramo inferior, peor diferencia >= -500 y caída hasta +2 pp; orden: victorias netas, mediana, peor tramo, mitad inicial.',
                  criterios_comprobacion='Mitad final y ronda completa no inferiores; tramos 3 y 4 no caen más de 500; caída mitad final y completa no sube más de 2 pp.',
                  resultados=verdicts)
    (OUT / 'resultado.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    for family, v in verdicts.items():
        print(f"{family}: {v['candidata']} aceptada={v['aceptada']} "
              f"completa={v['completa_base']['patrimonio']}->{v['completa_candidata']['patrimonio']} "
              f"mitad_final={v['mitad_final_base']['patrimonio']}->{v['mitad_final_candidata']['patrimonio']}")
    print('Resultados en', OUT.relative_to(ROOT))


if __name__ == '__main__':
    main()
