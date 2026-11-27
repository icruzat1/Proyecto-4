"""Compara cinco estrategias en ventanas fechadas de 52 días.

Entrada CSV: mercado,fecha_hora,precio. El precio debe ser entero 1..255 y
estar normalizado previamente de forma explícita; no se cambia aquí la escala.
El archivo debe estar autorizado para el análisis y en orden cronológico por
mercado. Cada inicio se sortea entre cotizaciones con horizonte completo.
"""
import argparse
import bisect
import csv
import hashlib
import json
import random
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
from ancla import AnclaTrader
from reference import simulate_trader
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader

MODELOS = [('Ancla', AnclaTrader), ('Swing v2', Swing30V2Trader),
           ('Swing v2.1', Swing30V21Trader), ('Swing v3', Swing30V3Trader),
           ('Swing v3.1', Swing30V31Trader)]


def cargar(path):
    mercados = defaultdict(list)
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not {'mercado', 'fecha_hora', 'precio'}.issubset(reader.fieldnames or ()):
            raise ValueError('Se requieren las columnas mercado, fecha_hora y precio.')
        for line, row in enumerate(reader, 2):
            market = row['mercado'].strip()
            try:
                raw_date = row['fecha_hora'].strip()
                if 'T' not in raw_date and ' ' not in raw_date:
                    raise ValueError('falta la hora')
                stamp = datetime.fromisoformat(raw_date.replace('Z', '+00:00'))
                price = int(row['precio'])
            except (ValueError, TypeError) as exc:
                raise ValueError(f'Fila {line}: fecha/hora ISO o precio entero inválido.') from exc
            if not market or not 1 <= price <= 255:
                raise ValueError(f'Fila {line}: mercado vacío o precio fuera de 1..255.')
            prior = mercados[market]
            try:
                if prior and stamp <= prior[-1][0]:
                    raise ValueError(f'Fila {line}: fechas duplicadas o desordenadas en {market}.')
            except TypeError as exc:
                raise ValueError(f'Fila {line}: no mezclar fechas con y sin zona horaria.') from exc
            prior.append((stamp, price))
    if not mercados:
        raise ValueError('El archivo no contiene precios.')
    return mercados


def ventanas(rows, unidad, numero, rng):
    tiempos = [r[0] for r in rows]
    if unidad == 'calendario':
        ultima_fecha = tiempos[-1] - timedelta(days=52)
        posibles = bisect.bisect_right(tiempos, ultima_fecha)
        inicios = sorted(rng.sample(range(posibles), min(numero, posibles)))
        return [(i, bisect.bisect_left(tiempos, tiempos[i] + timedelta(days=52)),
                 tiempos[i] + timedelta(days=52)) for i in inicios]
    dias, offsets = [], []
    for i, (stamp, _) in enumerate(rows):
        if not dias or stamp.date() != dias[-1]:
            dias.append(stamp.date())
            offsets.append(i)
    # El primer día puede comenzar en cualquiera de sus cotizaciones.
    if len(dias) < 52:
        return []
    posibles = offsets[len(dias) - 51] if len(dias) > 52 else offsets[1]
    inicios = sorted(rng.sample(range(posibles), min(numero, posibles)))
    out = []
    for i in inicios:
        day = bisect.bisect_right(offsets, i) - 1
        next_day = day + 52
        end = offsets[next_day] if next_day < len(offsets) else len(rows)
        out.append((i, end, rows[end - 1][0]))
    return out


def medir(prices, cls):
    metrics, trace = simulate_trader(prices, cls(), trace=True)
    peak, worst = 10000, 0.0
    for item in trace:
        peak = max(peak, item['equity'])
        worst = max(worst, (peak - item['equity']) / peak * 100)
    return metrics['equity'], metrics['orders'], round(worst, 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entrada', required=True, type=Path)
    parser.add_argument('--salida', required=True, type=Path)
    parser.add_argument('--unidad', choices=('calendario', 'sesiones'), required=True)
    parser.add_argument('--rondas-por-mercado', type=int, default=12)
    parser.add_argument('--semilla', type=int, default=20261124)
    args = parser.parse_args()
    if args.rondas_por_mercado < 1:
        parser.error('El número de rondas debe ser positivo.')
    try:
        markets = cargar(args.entrada)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    rng = random.Random(args.semilla)
    records, coverage = [], {}
    for market, data in sorted(markets.items()):
        intervals = ventanas(data, args.unidad, args.rondas_por_mercado, rng)
        coverage[market] = len(intervals)
        for number, (start, end, horizon) in enumerate(intervals, 1):
            prices = [row[1] for row in data[start:end]]
            if not prices:
                raise RuntimeError('Ventana sin cotizaciones.')
            shares = (10000 - 5) // prices[0]
            hold = 10000 - 5 - shares * prices[0] + shares * prices[-1]
            for name, cls in MODELOS:
                equity, orders, drawdown = medir(prices, cls)
                records.append(dict(mercado=market, ronda=number, inicio=data[start][0].isoformat(),
                    fin_teorico=horizon.isoformat(), ultimo_precio=data[end-1][0].isoformat(),
                    ticks=len(prices), estrategia=name, patrimonio=equity, ordenes=orders,
                    comisiones=orders*5, caida_pct=drawdown, no_operar=10000,
                    comprar_mantener=hold))
    if not records:
        parser.error('No hay intervalos completos de 52 días en los datos aportados.')
    args.salida.mkdir(parents=True, exist_ok=True)
    with (args.salida / 'rondas.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        w.writeheader(); w.writerows(records)
    aggregate = []
    for market in sorted(markets):
        for name, _ in MODELOS:
            data = [r for r in records if r['mercado'] == market and r['estrategia'] == name]
            if not data:
                continue
            eq = [r['patrimonio'] for r in data]
            aggregate.append(dict(mercado=market, estrategia=name, rondas=len(eq),
                mediana=statistics.median(eq), peor=min(eq), mejor=max(eq),
                perdida=sum(v < 10000 for v in eq), minimo_15000=sum(v >= 15000 for v in eq),
                minimo_23000=sum(v >= 23000 for v in eq), minimo_30000=sum(v >= 30000 for v in eq),
                supera_banco=sum(r['patrimonio'] > r['comprar_mantener'] for r in data)))
    with (args.salida / 'resumen.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(aggregate[0]), lineterminator='\n')
        w.writeheader(); w.writerows(aggregate)
    info = dict(entrada=str(args.entrada), sha256=hashlib.sha256(args.entrada.read_bytes()).hexdigest(),
        unidad=args.unidad, semilla=args.semilla, cobertura=coverage,
        advertencia=('Ventanas muestreadas pueden solaparse y no son pruebas independientes. '
                     'El escalado de entrada y la cobertura de cada sesión deben validarse aparte.'))
    (args.salida / 'metadatos.json').write_text(json.dumps(info, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
