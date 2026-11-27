"""Deriva la candidata Ancla P160 preservando el programa original."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = (ROOT / 'sw/trade_ancla.s').read_text(encoding='utf-8')
    begin, end = 'actualizar_media:\n', 'publicar:\n'
    if source.count(begin) != 1 or source.count(end) != 1:
        raise ValueError('No se encontró un único bloque de actualización de Ancla.')
    pre, tail = source.split(begin, 1)
    block, post = tail.split(end, 1)
    old = ['addi x11, x0, 128', 'addi x10, x10, -128',
           'addi x11, x0, -128', 'addi x10, x10, 128']
    new = ['addi x11, x0, 160', 'addi x10, x10, -160',
           'addi x11, x0, -160', 'addi x10, x10, 160']
    for a, b in zip(old, new):
        if block.count(a) != 1:
            raise ValueError(f'El bloque de Ancla cambió: {a}')
        block = block.replace(a, b, 1)
    result = ('# Ancla P160 experimental. No sustituye la imagen de la placa.\n'
              + pre + begin + block + end + post)
    (ROOT / 'sw/trade_ancla_p160.s').write_text(result, encoding='utf-8')
    print('sw/trade_ancla_p160.s')


if __name__ == '__main__':
    main()
