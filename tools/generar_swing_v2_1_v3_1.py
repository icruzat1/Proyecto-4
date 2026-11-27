"""Crea dos programas experimentales sin sobrescribir Swing v2 ni v3."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    old, new = '    addi x10, x0, -320\n', '    addi x10, x0, -384\n'
    for version in ('v2', 'v3'):
        source = ROOT / 'sw' / f'trade_swing30_{version}.s'
        target = ROOT / 'sw' / f'trade_swing30_{version}_1.s'
        text = source.read_text(encoding='utf-8')
        if text.count(old) != 1:
            raise ValueError(f'No se encontró un único umbral de entrada en {source}.')
        header = f'# Swing {version}.1 experimental: descuento tranquilo de 6. Original preservada.\n'
        target.write_text(header + text.replace(old, new, 1), encoding='utf-8')
        print(target.relative_to(ROOT))


if __name__ == '__main__':
    main()
