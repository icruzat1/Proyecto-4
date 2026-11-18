"""Produce the diagnostic master vector and its expected SPI response on each tick."""
import csv
from pathlib import Path

from activity import ActivityTrader
from reference import simulate_trader

OUT = Path(__file__).resolve().parents[1] / 'evidence/selftest/activity'


def main():
    prices = [100] * 64 + [80, 81, 82, 115, 115]
    while len(prices) < 256:
        prices.append(100 if len(prices) % 2 == 0 else 104)
    prices += [105, 130, 132, 145, 111, 110, 110, 250, 250, 252, 220, 221,
               15, 15, 45, 55, 24, 25]
    prices += [100] * (288 - len(prices))
    result, rows = simulate_trader(prices, ActivityTrader(), trace=True)
    # Pin-level test uses the existing seven-column oracle format.
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/'spi.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(('tick','precio_mosi','respuesta_miso_esperada','siguiente_decision',
                         'caja_despues','acciones_despues','patrimonio_despues'))
        for r in rows:
            writer.writerow([r[k] for k in ('tick','price','decision','next_decision','cash','shares','equity')])
    words = [f'{r["price"]:02x}{r["decision"]}' for r in rows]
    (OUT/'spi.hex').write_text('\n'.join(words + ['0000']*(512-len(words)))+'\n')
    print(len(rows), result)
    print([(r['tick'],r['decision'],r['shares']) for r in rows if r['decision'] != '00'])


if __name__ == '__main__':
    main()
