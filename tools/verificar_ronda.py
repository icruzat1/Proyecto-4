"""Reconstruye la cartera desde las respuestas SPI y contrasta la estrategia seleccionada."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'strategy'))
from variantes import TRADERS
from compare import course_benchmark
from reference import Account, COMMISSION, INITIAL_CASH, simulate_trader


def leer_captura(archivo, ticks, exigir_decisiones):
    precios, decisiones = [], []
    with archivo.open(encoding='utf-8-sig', newline='') as stream:
        filas = csv.DictReader(stream)
        columnas = filas.fieldnames or ()
        precio_col = next((campo for campo in ('precio', 'price') if campo in columnas), None)
        if 'tick' not in columnas or precio_col is None:
            raise ValueError('Se requieren tick y precio (o price).')
        if exigir_decisiones and 'decision' not in columnas:
            raise ValueError('Se requiere decision hexadecimal para verificar la placa. Con solo precios use --comparar sin --variante.')
        for indice, fila in enumerate(filas):
            try:
                tick = int(fila['tick'])
                precio = int(fila[precio_col])
                recibido = int(fila['decision'], 16) if 'decision' in columnas else None
            except (ValueError, TypeError) as error:
                raise ValueError(f'Fila {indice + 2} inválida. Use precio decimal y decisión hexadecimal.') from error
            if tick != indice or not 1 <= precio <= 255 or (recibido is not None and not 0 <= recibido <= 255):
                raise ValueError(f'Fila {indice + 2} inválida. Se esperaba el tick {indice}, un precio 1–255 y un byte de decisión.')
            precios.append(precio)
            if recibido is not None:
                decisiones.append(recibido)
    if len(precios) != ticks or not precios:
        raise ValueError(f'Se leyeron {len(precios)} ticks y se esperaban {ticks}. Revise la captura completa.')
    return precios, decisiones


def contrastar(precios, decisiones, variante):
    if not precios or len(precios) != len(decisiones):
        raise ValueError('Cada precio debe tener una respuesta SPI capturada desde el reinicio.')
    cartera = Account()
    referencia = TRADERS[variante]()
    primera_diferencia = None
    diferencias = 0
    for tick, (precio, recibido) in enumerate(zip(precios, decisiones)):
        esperado = referencia.pending
        if recibido != esperado:
            diferencias += 1
            if primera_diferencia is None:
                primera_diferencia = f'Tick {tick}, recibido {recibido:02X}, esperado {esperado:02X}.'
        cartera.execute(recibido, precio)
        referencia.receive(precio)
    cantidad = len(precios)
    print(f'Respuestas iguales a la referencia {variante}: {cantidad - diferencias}/{cantidad}.')
    print(f'Órdenes ejecutadas: {cartera.orders}. Comisiones: {cartera.orders * COMMISSION}.')
    print(f'Caja: {cartera.cash}. Acciones: {cartera.shares}. Último precio: {precios[-1]}.')
    print(f'Patrimonio final reconstruido: {cartera.cash + cartera.shares * precios[-1]}.')
    if primera_diferencia:
        raise ValueError(f'Primera diferencia. {primera_diferencia}')


def verificar(archivo, ticks, variante='activity'):
    precios, decisiones = leer_captura(archivo, ticks, exigir_decisiones=True)
    contrastar(precios, decisiones, variante)


def comparar_modos(precios, selector_cuatro=False):
    banco, _, _, _ = course_benchmark(precios)
    print(f'Comprar y mantener (regla del curso): {banco}.')
    print(f'{"Modo":<17} {"Patrimonio":>11} {"Ganancia":>9} {"Sobre banco":>12} {"Comisiones":>11}')
    modos = [('SW1 Ancla', 'ancla'), ('SW2 Swing v2', 'swing30_v2'), ('SW3 Swing v3', 'swing30_v3')]
    if selector_cuatro:
        modos = [('SW1 Ancla', 'ancla'), ('SW2 Swing v2.1', 'swing30_v2_1'),
                 ('SW3 Swing v3.1', 'swing30_v3_1'), ('SW4 Swing v3', 'swing30_v3')]
    for boton, nombre in modos:
        resultado, _ = simulate_trader(precios, TRADERS[nombre]())
        final = resultado['equity']
        comisiones = resultado['commissions']
        print(f'{boton:<17} {final:>11} {final - INITIAL_CASH:>+9} {final - banco:>+12} {comisiones:>11}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archivo', type=Path, help='CSV de una ronda desde el reinicio, con tick,precio (o price) y decision si se capturó')
    parser.add_argument('--ticks', type=int, required=True, help='cantidad de precios de la ronda completa')
    parser.add_argument('--variante', choices=TRADERS, help='modelo que corresponde al byte físico capturado')
    parser.add_argument('--comparar', action='store_true', help='reproduce los tres modos del selector y comprar y mantener en los mismos precios')
    parser.add_argument('--selector4', action='store_true', help='con --comparar, usa los cuatro modos de la nueva imagen')
    args = parser.parse_args()
    if args.selector4 and not args.comparar:
        parser.error('--selector4 requiere --comparar.')
    try:
        if args.comparar:
            precios, decisiones = leer_captura(args.archivo, args.ticks, exigir_decisiones=args.variante is not None)
            comparar_modos(precios, args.selector4)
            if args.variante:
                contrastar(precios, decisiones, args.variante)
        else:
            verificar(args.archivo, args.ticks, args.variante or 'activity')
    except (OSError, ValueError, csv.Error) as error:
        sys.exit(str(error))
