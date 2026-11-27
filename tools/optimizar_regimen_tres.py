#!/usr/bin/env python3
"""Segunda ronda causal: confirmación de entrada y reserva por tendencia.

Esta ronda se planteó después de observar la primera; usa de nuevo datos ya
conocidos. La mitad inicial elige y las puertas de comprobación son las mismas
de optimizar_tres_practica.py; no se considera un experimento independiente.
"""
import json
import statistics
from pathlib import Path

from optimizar_tres_practica import (ROOT, AnclaEnsayo, SwingEnsayo, leer_practica,
                                     run, write_rows)
from filtered import FilteredTrader
from reference import COMMISSION

OUT = ROOT / 'evidence/competition/mejoras_tres_regimen'


class AnclaRegimen(AnclaEnsayo):
    def __init__(self, confirmation='none', down_limit=0, up_at=0, up_reserve=3000,
                 down_at=0, down_reserve=3000):
        super().__init__()
        self.confirmation, self.previous = confirmation, None
        self.down_limit, self.up_at, self.up_reserve = down_limit, up_at, up_reserve
        self.down_at, self.down_reserve = down_at, down_reserve

    def receive(self, price):
        result = super().receive(price)
        self.previous = price
        return result

    def decide(self, price):
        result = super().decide(price)
        # No modificar la compra de seguridad con precio 8 o inferior.
        if result >> 6 != 1 or price <= 8:
            return result
        if self.previous is not None:
            if self.confirmation == 'stable' and price < self.previous:
                return 0
            if self.confirmation == 'up' and price <= self.previous:
                return 0
        trend = self.anchor - self.opening
        if self.down_limit and trend <= -self.down_limit:
            return 0
        reserve = 3000
        if self.up_at and trend >= self.up_at:
            reserve = self.up_reserve
        if self.down_at and trend <= -self.down_at:
            reserve = self.down_reserve
        quantity = min(63, max(0, self.account.cash - reserve - COMMISSION) // price)
        return 64 | quantity if quantity else 0


class SwingEntrada(SwingEnsayo):
    def __init__(self, version, rebound=3, discount=5, open_buffer=16):
        super().__init__(version)
        self.rebound, self.discount, self.open_buffer = rebound, discount, open_buffer

    def entry_order(self, price, deviation):
        if self.active_market:
            return FilteredTrader.decide(self, price, deviation)
        if deviation >= 0:
            self.rebound_low = None
        elif self.rebound_low is None:
            if deviation <= -self.discount * 64:
                self.rebound_low = price
        else:
            self.rebound_low = min(self.rebound_low, price)
            if price > self.previous and price >= self.rebound_low + self.rebound:
                self.rebound_low = None
                if price > self.previous_open - self.open_buffer:
                    return 127
        return 0


OPTIONS = {
    'ancla': [('base', {}), ('confirmacion_estable', {'confirmation': 'stable'}),
              ('confirmacion_alza', {'confirmation': 'up'}),
              ('evitar_baja_8', {'down_limit': 8}), ('evitar_baja_16', {'down_limit': 16}),
              ('evitar_baja_24', {'down_limit': 24}),
              ('reserva_2000_si_alza_8', {'up_at': 8, 'up_reserve': 2000}),
              ('reserva_2000_si_alza_16', {'up_at': 16, 'up_reserve': 2000}),
              ('reserva_4000_si_baja_8', {'down_at': 8, 'down_reserve': 4000}),
              ('reserva_4000_si_baja_16', {'down_at': 16, 'down_reserve': 4000})],
    'swing_v2': [('base', {}), ('rebote_2', {'rebound': 2}), ('rebote_4', {'rebound': 4}),
                 ('rebote_5', {'rebound': 5}), ('descuento_4', {'discount': 4}),
                 ('descuento_6', {'discount': 6}), ('descuento_8', {'discount': 8}),
                 ('tendencia_12', {'open_buffer': 12}), ('tendencia_20', {'open_buffer': 20}),
                 ('tendencia_24', {'open_buffer': 24})],
    'swing_v3': [('base', {}), ('rebote_2', {'rebound': 2}), ('rebote_4', {'rebound': 4}),
                 ('rebote_5', {'rebound': 5}), ('descuento_4', {'discount': 4}),
                 ('descuento_6', {'discount': 6}), ('descuento_8', {'discount': 8}),
                 ('tendencia_12', {'open_buffer': 12}), ('tendencia_20', {'open_buffer': 20}),
                 ('tendencia_24', {'open_buffer': 24})],
}


def make(family, params):
    return AnclaRegimen(**params) if family == 'ancla' else SwingEntrada(2 if family == 'swing_v2' else 3, **params)


def main():
    prices = leer_practica()
    OUT.mkdir(parents=True, exist_ok=True)
    from ancla import AnclaTrader
    from swing30_v2 import Swing30V2Trader
    from swing30_v3 import Swing30V3Trader
    for family, cls in [('ancla', AnclaTrader), ('swing_v2', Swing30V2Trader), ('swing_v3', Swing30V3Trader)]:
        _, base = run(prices, cls())
        _, reference = run(prices, make(family, {}))
        if base != reference:
            raise RuntimeError(f'El modelo base no reproduce {family}')
    development = [('mitad_inicial', 0, 10000)] + [(f'desarrollo_{i+1}', i*2500, (i+1)*2500) for i in range(4)]
    dev_rows, selected = [], {}
    for family, options in OPTIONS.items():
        scored, baseline = [], {}
        for index, (name, params) in enumerate(options):
            values = {}
            for tag, start, end in development:
                m, _ = run(prices[start:end], make(family, params))
                values[tag] = m
                dev_rows.append(dict(familia=family, candidata=name, fase=tag, inicio=start, fin=end-1, **m))
            if index == 0:
                baseline = values
                continue
            deltas = [values[f'desarrollo_{i+1}']['patrimonio']-baseline[f'desarrollo_{i+1}']['patrimonio'] for i in range(4)]
            change = values['mitad_inicial']['patrimonio']-baseline['mitad_inicial']['patrimonio']
            wins, losses = sum(d > 0 for d in deltas), sum(d < 0 for d in deltas)
            if (change >= 100 and wins >= 1 and losses <= 1 and min(deltas) >= -500 and
                    values['mitad_inicial']['caida_max_pct'] <= baseline['mitad_inicial']['caida_max_pct'] + 2):
                score = (wins - losses, statistics.median(deltas), min(deltas), change)
                scored.append((score, index, name, params, deltas, change))
        if scored:
            score, _, name, params, deltas, change = max(scored, key=lambda v:(v[0],-v[1]))
            selected[family] = dict(candidata=name, parametros=params, score=list(score),
                                    deltas_cuartos=deltas, delta_mitad_inicial=change)
        else:
            selected[family] = dict(candidata='base', parametros={}, razon='Sin alternativa elegible en desarrollo')
    (OUT/'seleccion_fijada.json').write_text(json.dumps(selected, indent=2, ensure_ascii=False)+'\n')
    write_rows(OUT/'desarrollo.csv', dev_rows)
    phases = [('mitad_final',10000,20000),('tramo_3',10000,15000),('tramo_4',15000,20000),('completa',0,20000)]
    all_rows, verdicts = [], {}
    for family, chosen in selected.items():
        values = {}
        for side, params in [('base',{}),('candidata',chosen['parametros'])]:
            values[side] = {}
            for tag, start, end in phases:
                m,_=run(prices[start:end],make(family,params))
                values[side][tag]=m
                all_rows.append(dict(familia=family, version=side, candidata=chosen['candidata'],
                                     fase=tag,inicio=start,fin=end-1,**m))
        b,c=values['base'],values['candidata']
        gates=dict(cambio_propuesto=chosen['candidata']!='base',
                   mitad_final_no_baja=c['mitad_final']['patrimonio']>=b['mitad_final']['patrimonio'],
                   tramos_sin_perdida_mayor_500=all(c[t]['patrimonio']>=b[t]['patrimonio']-500 for t in ('tramo_3','tramo_4')),
                   caida_mitad_final_no_sube_mas_2pp=c['mitad_final']['caida_max_pct']<=b['mitad_final']['caida_max_pct']+2,
                   completa_no_baja=c['completa']['patrimonio']>=b['completa']['patrimonio'],
                   caida_completa_no_sube_mas_2pp=c['completa']['caida_max_pct']<=b['completa']['caida_max_pct']+2)
        verdicts[family]=dict(candidata=chosen['candidata'],parametros=chosen['parametros'],
                              aceptada=all(gates.values()),puertas=gates,
                              completa_base=b['completa'],completa_candidata=c['completa'],
                              mitad_final_base=b['mitad_final'],mitad_final_candidata=c['mitad_final'])
    write_rows(OUT/'comprobacion.csv',all_rows)
    info=dict(serie='tb/practica.csv',advertencia='Segunda ronda adaptada tras observar resultados de una práctica ya conocida; no es validación independiente.',
              criterios='Mismas puertas fijadas en tools/optimizar_tres_practica.py',resultados=verdicts)
    (OUT/'resultado.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    for family,v in verdicts.items():
        print(f"{family}: {v['candidata']} aceptada={v['aceptada']} "
              f"completa={v['completa_base']['patrimonio']}->{v['completa_candidata']['patrimonio']} "
              f"mitad_final={v['mitad_final_base']['patrimonio']}->{v['mitad_final_candidata']['patrimonio']}")


if __name__ == '__main__':
    main()
