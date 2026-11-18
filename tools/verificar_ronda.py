"""Reconstruye la cartera desde las respuestas SPI y contrasta la estrategia seleccionada."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'strategy'))
from channel100r import ReserveTrader
from channel100 import Channel100Trader
from activity import ActivityTrader
from filtered import FilteredTrader
from swing21 import ExperimentalTrader
from ancla import AnclaTrader
from swing30 import Swing30Trader
from swing30_protected import ProtectedSwing30Trader
from swing import SwingTrader
from scaled import ScaledTrader
from reference import Account, COMMISSION


def verificar(archivo, ticks, variante='activity'):
    cartera = Account()
    referencia = {'ancla': AnclaTrader, 'filtered': FilteredTrader, 'activity': ActivityTrader, 'scaled': ScaledTrader, 'swing': SwingTrader, 'swing21': ExperimentalTrader, 'swing30': Swing30Trader, 'swing30p': ProtectedSwing30Trader, 'channel100': Channel100Trader, 'channel100r': ReserveTrader}[variante]()
    primera_diferencia = None
    diferencias = 0
    cantidad = 0
    with archivo.open(encoding='utf-8-sig', newline='') as stream:
        filas = csv.DictReader(stream)
        if not {'tick', 'precio', 'decision'}.issubset(filas.fieldnames or ()):
            raise ValueError('Se requieren las columnas tick,precio,decision.')
        for indice, fila in enumerate(filas):
            try:
                tick = int(fila['tick'])
                precio = int(fila['precio'])
                recibido = int(fila['decision'], 16)
            except (ValueError, TypeError) as error:
                raise ValueError(f'Fila {indice + 2} inválida. Use precio decimal y decisión hexadecimal.') from error
            if tick != indice or not 1 <= precio <= 255 or not 0 <= recibido <= 255:
                raise ValueError(f'Fila {indice + 2} inválida. Se esperaba el tick {indice}, un precio 1–255 y un byte de decisión.')
            esperado = referencia.pending
            if recibido != esperado:
                diferencias += 1
                if primera_diferencia is None:
                    primera_diferencia = f'Tick {tick}, recibido {recibido:02X}, esperado {esperado:02X}.'
            cartera.execute(recibido, precio)
            referencia.receive(precio)
            cantidad += 1
    if cantidad != ticks or cantidad == 0:
        raise ValueError(f'Se leyeron {cantidad} ticks y se esperaban {ticks}. Revise la captura completa.')
    print(f'Respuestas iguales a la referencia {variante}: {cantidad - diferencias}/{cantidad}.')
    print(f'Órdenes ejecutadas: {cartera.orders}. Comisiones: {cartera.orders * COMMISSION}.')
    print(f'Caja: {cartera.cash}. Acciones: {cartera.shares}. Último precio: {precio}.')
    print(f'Patrimonio final reconstruido: {cartera.cash + cartera.shares * precio}.')
    if primera_diferencia:
        raise ValueError(f'Primera diferencia. {primera_diferencia}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivo', type=Path, help='CSV de una ronda desde el reinicio, con tick,precio,decision')
    parser.add_argument('--ticks', type=int, required=True, help='cantidad de precios de la ronda completa')
    parser.add_argument('--variante', choices=('ancla', 'activity', 'filtered', 'scaled', 'swing', 'swing21', 'swing30', 'swing30p', 'channel100', 'channel100r'), default='activity')
    args = parser.parse_args()
    try:
        verificar(args.archivo, args.ticks, args.variante)
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
