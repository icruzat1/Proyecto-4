#!/usr/bin/env python3
"""Banco RTL y síntesis para Ancla P160, sin alterar la variante activa."""
import hashlib
from pathlib import Path

import project
from ancla_p160 import AnclaP160Trader

project.VARIANTS['ancla_p160'] = ('trade_ancla_p160.s', None)
project.TRADERS['ancla_p160'] = AnclaP160Trader
original_manifest = project.manifest


def manifest(args):
    result = original_manifest(args)
    for path in map(Path, ('tools/proyecto_ancla_p160.py', 'tools/generar_ancla_p160.py',
                           'sw/trade_ancla.s', 'strategy/ancla.py')):
        result[path.as_posix()] = hashlib.sha256((project.ROOT / path).read_bytes()).hexdigest()
    return result


project.manifest = manifest


if __name__ == '__main__':
    project.main()
