#!/usr/bin/env python3
"""Banco RTL y síntesis para los ensayos aislados de espera 384."""
import hashlib
from pathlib import Path

import project
from swing30_v2_1_t384 import Swing30V21T384
from swing30_v3_1_t384 import Swing30V31T384

VARIANTS = {
    'swing30_v2_1_t384': ('trade_swing30_v2_1_t384.s', 'P4_WINDOW', Swing30V21T384),
    'swing30_v3_1_t384': ('trade_swing30_v3_1_t384.s', 'P4_WINDOW', Swing30V31T384),
}
for name, (source, define, model) in VARIANTS.items():
    project.VARIANTS[name] = (source, define)
    project.TRADERS[name] = model

original_manifest = project.manifest


def manifest(args):
    result = original_manifest(args)
    paths = [Path(p) for p in ('tools/proyecto_swing_espera384.py',
             'tools/generar_swing_espera384.py', 'sw/trade_swing30_v2_1.s',
             'sw/trade_swing30_v3_1.s', 'strategy/swing30_espera384.py',
             'strategy/swing30_v2_1.py', 'strategy/swing30_v3_1.py',
             'strategy/swing30_d6_exp.py', 'strategy/swing30_v2.py',
             'strategy/swing30_v3.py', 'strategy/swing30.py', 'strategy/swing.py',
             'strategy/filtered.py')]
    for path in paths:
        result[path.as_posix()] = hashlib.sha256((project.ROOT / path).read_bytes()).hexdigest()
    return result


project.manifest = manifest


if __name__ == '__main__':
    project.main()
