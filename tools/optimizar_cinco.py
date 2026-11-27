#!/usr/bin/env python3
"""Explora la respuesta de Ancla y las nuevas Swing v2.1/v3.1.

Tercera ronda adaptada a observaciones previas de la misma práctica; los cortes
son comparaciones cronológicas de diagnóstico, no mercados nuevos ni reserva
independiente. Las versiones originales y la imagen de la placa no se alteran.
"""
import json
import statistics
from pathlib import Path

from optimizar_tres_practica import ROOT, leer_practica, run, write_rows
from optimizar_regimen_tres import SwingEntrada
from ancla import AnclaTrader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3_1 import Swing30V31Trader

OUT = ROOT / 'evidence/competition/mejoras_cinco'


class AnclaPeriodo(AnclaTrader):
    def __init__(self, period=128, activation=0, retrace=0):
        super().__init__()
        self.period, self.activation, self.retrace = period, activation, retrace
        self.entry = self.peak = 0

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('Precio SPI fuera de rango')
        if self.opening is None:
            self.opening = self.anchor = price
        was_holding = bool(self.account.shares)
        self.account.execute(self.pending, price)
        holding = bool(self.account.shares)
        if holding and not was_holding:
            self.entry = self.peak = price
        elif not holding:
            self.entry = self.peak = 0
        if holding:
            self.peak = max(self.peak, price)
        self.pending = self.decide(price)
        if (self.activation and holding and price > 8 and self.entry > 76 and
                self.peak >= self.entry + self.activation and price <= self.peak - self.retrace):
            self.accumulating, self.exiting = False, True
            self.pending = 128 | min(63, self.account.shares)
        self.residual += price - self.anchor
        if self.residual >= self.period:
            self.anchor += 1
            self.residual -= self.period
        elif self.residual <= -self.period:
            self.anchor -= 1
            self.residual += self.period
        return self.pending


class SwingPuntoUno(SwingEntrada):
    def __init__(self, version, rebound=3, open_buffer=16, **adjustments):
        super().__init__(version, rebound=rebound, discount=6, open_buffer=open_buffer)
        allowed = {'stale_gain', 'duration', 'band', 'cooldown', 'stop', 'jump', 'pause', 'activation', 'retrace'}
        if set(adjustments) - allowed:
            raise ValueError('Parámetro no admitido')
        for name, value in adjustments.items():
            setattr(self, name, value)


COMMON = [('base', {}), ('rebote_2', {'rebound':2}), ('rebote_4', {'rebound':4}),
          ('tendencia_12', {'open_buffer':12}), ('tendencia_20', {'open_buffer':20}),
          ('avance_4', {'stale_gain':4}), ('avance_12', {'stale_gain':12}),
          ('espera_192', {'duration':192}), ('espera_384', {'duration':384}),
          ('refuerzo_2', {'band':2}), ('refuerzo_6', {'band':6}),
          ('reingreso_64', {'cooldown':64}), ('reingreso_192', {'cooldown':192}),
          ('perdida_16', {'stop':16}), ('perdida_24', {'stop':24})]
OPTIONS = {
    'ancla': [('base', {}), ('periodo_64', {'period':64}), ('periodo_96', {'period':96}),
              ('periodo_160', {'period':160}), ('periodo_192', {'period':192}),
              ('periodo_256', {'period':256}), ('proteccion_8_6', {'activation':8,'retrace':6}),
              ('proteccion_16_8', {'activation':16,'retrace':8}),
              ('proteccion_24_12', {'activation':24,'retrace':12})],
    'swing_v2_1': COMMON,
    'swing_v3_1': COMMON + [('proteccion_12_8', {'activation':12}),
                            ('proteccion_20_8', {'activation':20}),
                            ('proteccion_16_6', {'retrace':6}),
                            ('proteccion_16_10', {'retrace':10})],
}


def make(family, params):
    if family == 'ancla':
        return AnclaPeriodo(**params)
    return SwingPuntoUno(2 if family == 'swing_v2_1' else 3, **params)


def main():
    prices = leer_practica()
    OUT.mkdir(parents=True, exist_ok=True)
    for family, cls in [('ancla', AnclaTrader), ('swing_v2_1', Swing30V21Trader), ('swing_v3_1', Swing30V31Trader)]:
        _, a = run(prices, cls())
        _, b = run(prices, make(family, {}))
        if a != b:
            raise ValueError(f'El ensayo base no reproduce {family}')
    development = [('mitad_inicial',0,10000)] + [(f'desarrollo_{i+1}',i*2500,(i+1)*2500) for i in range(4)]
    dev, choices = [], {}
    for family, options in OPTIONS.items():
        scored, baseline = [], {}
        for index, (name, params) in enumerate(options):
            results = {}
            for phase,start,end in development:
                m,_=run(prices[start:end],make(family,params))
                results[phase]=m
                dev.append(dict(familia=family,candidata=name,fase=phase,inicio=start,fin=end-1,**m))
            if index == 0:
                baseline=results
                continue
            deltas=[results[f'desarrollo_{i+1}']['patrimonio']-baseline[f'desarrollo_{i+1}']['patrimonio'] for i in range(4)]
            change=results['mitad_inicial']['patrimonio']-baseline['mitad_inicial']['patrimonio']
            wins,losses=sum(x>0 for x in deltas),sum(x<0 for x in deltas)
            if (change>=100 and wins>=1 and losses<=1 and min(deltas)>=-500 and
                    results['mitad_inicial']['caida_max_pct']<=baseline['mitad_inicial']['caida_max_pct']+2):
                score=(wins-losses,statistics.median(deltas),min(deltas),change)
                scored.append((score,index,name,params,deltas,change))
        if scored:
            score,_,name,params,deltas,change=max(scored,key=lambda x:(x[0],-x[1]))
            choices[family]=dict(candidata=name,parametros=params,score=list(score),deltas_cuartos=deltas,
                                 delta_mitad_inicial=change)
        else:
            choices[family]=dict(candidata='base',parametros={},razon='Sin alternativa elegible en desarrollo')
    (OUT/'seleccion_fijada.json').write_text(json.dumps(choices,indent=2,ensure_ascii=False)+'\n')
    write_rows(OUT/'desarrollo.csv',dev)
    phases=[('mitad_final',10000,20000),('tramo_3',10000,15000),('tramo_4',15000,20000),('completa',0,20000)]
    checks,verdicts=[],{}
    for family,choice in choices.items():
        values={}
        for side,params in [('base',{}),('candidata',choice['parametros'])]:
            values[side]={}
            for phase,start,end in phases:
                m,_=run(prices[start:end],make(family,params))
                values[side][phase]=m
                checks.append(dict(familia=family,version=side,candidata=choice['candidata'],fase=phase,
                                   inicio=start,fin=end-1,**m))
        b,c=values['base'],values['candidata']
        gates=dict(cambio_propuesto=choice['candidata']!='base',
                   mitad_final_no_baja=c['mitad_final']['patrimonio']>=b['mitad_final']['patrimonio'],
                   tramos_sin_perdida_mayor_500=all(c[t]['patrimonio']>=b[t]['patrimonio']-500 for t in ('tramo_3','tramo_4')),
                   caida_mitad_final_no_sube_mas_2pp=c['mitad_final']['caida_max_pct']<=b['mitad_final']['caida_max_pct']+2,
                   completa_no_baja=c['completa']['patrimonio']>=b['completa']['patrimonio'],
                   caida_completa_no_sube_mas_2pp=c['completa']['caida_max_pct']<=b['completa']['caida_max_pct']+2)
        verdicts[family]=dict(candidata=choice['candidata'],parametros=choice['parametros'],aceptada=all(gates.values()),
                              puertas=gates,completa_base=b['completa'],completa_candidata=c['completa'],
                              mitad_final_base=b['mitad_final'],mitad_final_candidata=c['mitad_final'])
    write_rows(OUT/'comprobacion.csv',checks)
    info=dict(serie='tb/practica.csv',advertencia='Tercera exploración adaptada; práctica y segunda mitad ya conocidas.',
              criterios='Mismas puertas fijadas en tools/optimizar_tres_practica.py',resultados=verdicts)
    (OUT/'resultado.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
    for family,v in verdicts.items():
        print(f"{family}: {v['candidata']} aceptada={v['aceptada']} "
              f"completa={v['completa_base']['patrimonio']}->{v['completa_candidata']['patrimonio']} "
              f"mitad_final={v['mitad_final_base']['patrimonio']}->{v['mitad_final_candidata']['patrimonio']}")


if __name__ == '__main__':
    main()
