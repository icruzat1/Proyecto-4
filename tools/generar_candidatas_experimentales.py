"""Deriva candidatos aislados sin alterar los programas activos en la placa."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPECS = [
    ('trade_ancla.s', 'trade_ancla_r2000_exp.s',
     '    addi x9, x2, -1500\n    addi x9, x9, -1505\n',
     '    addi x9, x2, -1000\n    addi x9, x9, -1005\n', 'reserva experimental 2000'),
    ('trade_swing30_v2.s', 'trade_swing30_v2_d6_exp.s',
     '    addi x10, x0, -320\n', '    addi x10, x0, -384\n', 'descuento experimental 6'),
    ('trade_swing30_v3.s', 'trade_swing30_v3_d6_exp.s',
     '    addi x10, x0, -320\n', '    addi x10, x0, -384\n', 'descuento experimental 6'),
]


def main():
    for origin, target, old, new, note in SPECS:
        text = (ROOT / 'sw' / origin).read_text(encoding='utf-8')
        if text.count(old) != 1:
            raise ValueError(f'El bloque esperado cambió en {origin}; no se generó {target}.')
        result = f'# CANDIDATA EXPERIMENTAL: {note}. No es la imagen cargada.\n' + text.replace(old, new, 1)
        (ROOT / 'sw' / target).write_text(result, encoding='utf-8')
        print(target)


if __name__ == '__main__':
    main()
