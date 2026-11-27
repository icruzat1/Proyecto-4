"""Deriva dos ensayos aislados de las versiones v2.1/v3.1."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    old = 'posicion_sin_avance:\n    lw x10, 1068(x0)\n    addi x10, x10, 256\n'
    new = 'posicion_sin_avance:\n    lw x10, 1068(x0)\n    addi x10, x10, 384\n'
    for version in ('v2', 'v3'):
        source = ROOT / 'sw' / f'trade_swing30_{version}_1.s'
        target = ROOT / 'sw' / f'trade_swing30_{version}_1_t384.s'
        text = source.read_text(encoding='utf-8')
        if text.count(old) != 1:
            raise ValueError(f'El bloque de espera cambió en {source}.')
        target.write_text('# Ensayo adicional: espera de 384 ticks, no reemplaza las versiones base.\n'
                          + text.replace(old, new, 1), encoding='utf-8')
        print(target.relative_to(ROOT))


if __name__ == '__main__':
    main()
