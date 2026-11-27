"""Compara cinco estrategias en ventanas continuas reales de 20.000 ticks.

No envuelve ni rellena la serie. Cada estrategia recibe la misma secuencia y
parte con caja 10.000, cero acciones, sin órdenes ni historial. La entrada por
defecto es exclusivamente la práctica autorizada del proyecto.
"""
import argparse
import csv
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
sys.path.insert(0, str(ROOT / 'tools'))
from ancla import AnclaTrader
from reference import simulate_trader
from resumir_cinco_practica import baseline
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader

LARGO = 20000
MODELOS = [('Ancla', AnclaTrader), ('Swing v2', Swing30V2Trader),
           ('Swing v2.1', Swing30V21Trader), ('Swing v3', Swing30V3Trader),
           ('Swing v3.1', Swing30V31Trader)]


def leer_serie(path):
    precios = []
    anterior = None
    with path.open(newline='', encoding='utf-8-sig') as archivo:
        reader = csv.DictReader(archivo)
        if not {'tick', 'price'}.issubset(reader.fieldnames or ()):
            raise ValueError('El CSV debe contener tick y price.')
        for linea, row in enumerate(reader, 2):
            try:
                tick, price = int(row['tick']), int(row['price'])
            except (ValueError, TypeError) as exc:
                raise ValueError(f'Fila {linea}: tick o precio inválido.') from exc
            if anterior is not None and tick != anterior + 1:
                raise ValueError(f'Fila {linea}: los ticks no son consecutivos.')
            if not 1 <= price <= 255:
                raise ValueError(f'Fila {linea}: precio fuera de 1..255.')
            precios.append(price)
            anterior = tick
    return precios


def elegir_inicios(largo_serie, numero, semilla):
    posibles = largo_serie - LARGO + 1
    if posibles < 1:
        raise ValueError(f'Se necesitan al menos {LARGO} precios consecutivos.')
    return sorted(random.Random(semilla).sample(range(posibles), min(numero, posibles)))


def medir(prices, cls):
    result, trace = simulate_trader(prices, cls(), trace=True)
    maximo, caida = 10000, 0.0
    for tick in trace:
        maximo = max(maximo, tick['equity'])
        caida = max(caida, (maximo - tick['equity']) * 100 / maximo)
    ultima = trace[-1]
    return dict(patrimonio=result['equity'], ordenes=result['orders'],
                comisiones=result['commissions'], caida_pct=round(caida, 4),
                caja=ultima['cash'], acciones=ultima['shares'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serie', type=Path, default=ROOT/'tb/practica.csv')
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--rondas', type=int, default=100)
    parser.add_argument('--semilla', type=int, default=20261124)
    args = parser.parse_args()
    if args.rondas < 1:
        parser.error('El número de rondas debe ser positivo.')
    try:
        precios = leer_serie(args.serie)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    try:
        inicios = elegir_inicios(len(precios), args.rondas, args.semilla)
    except ValueError as exc:
        parser.error(str(exc))
    posibles = len(precios) - LARGO + 1
    filas = []
    for ronda, inicio in enumerate(inicios, 1):
        ventana = precios[inicio:inicio + LARGO]
        assert len(ventana) == LARGO
        banco = baseline(ventana, True)['patrimonio']
        for nombre, cls in MODELOS:
            valores = medir(ventana, cls)
            filas.append(dict(ronda=ronda, inicio_posicion=inicio,
                fin_posicion=inicio + LARGO - 1, ticks=LARGO, estrategia=nombre,
                **valores, no_operar=10000, comprar_y_mantener=banco))
    resumen = []
    for nombre, _ in MODELOS:
        resultados = [row for row in filas if row['estrategia'] == nombre]
        eq = [row['patrimonio'] for row in resultados]
        resumen.append(dict(estrategia=nombre, rondas=len(eq),
            mediana=statistics.median(eq), peor=min(eq), mejor=max(eq),
            bajo_10000=sum(v < 10000 for v in eq), llega_15000=sum(v >= 15000 for v in eq),
            llega_23000=sum(v >= 23000 for v in eq), llega_30000=sum(v >= 30000 for v in eq),
            supera_banco=sum(r['patrimonio'] > r['comprar_y_mantener'] for r in resultados)))
    args.salida.mkdir(parents=True, exist_ok=True)
    for name, data in [('rondas.csv', filas), ('resumen.csv', resumen)]:
        with (args.salida / name).open('w', newline='', encoding='utf-8') as archivo:
            writer = csv.DictWriter(archivo, fieldnames=list(data[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(data)
    try:
        referencia = str(args.serie.resolve().relative_to(ROOT))
    except ValueError:
        referencia = str(args.serie)
    info = dict(serie=referencia, sha256=hashlib.sha256(args.serie.read_bytes()).hexdigest(),
        longitud_serie=len(precios), longitud_ventana=LARGO, inicios_posibles=posibles,
        rondas_sorteadas=len(inicios), semilla=args.semilla, inicio_posiciones=inicios,
        advertencia=('Los inicios de la misma serie pueden solaparse. Los resultados no '
                     'son una probabilidad de competencia ni muestras independientes.'))
    (args.salida/'metadatos.json').write_text(json.dumps(info, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(info, indent=2, ensure_ascii=False))
    for row in filas:
        print(f"Ronda {row['ronda']:3} | {row['estrategia']:11} | "
              f"{row['patrimonio']:6} | caída {row['caida_pct']:7.4f}% | "
              f"{row['ordenes']:3} órdenes")


if __name__ == '__main__':
    main()
