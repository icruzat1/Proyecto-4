#!/usr/bin/env python3
"""Aplica el flujo oficial a Swing v2.1 y v3.1 sin alterar las variantes activas."""
import hashlib
from pathlib import Path

import project
from swing30_v2_1 import Swing30V21Trader
from swing30_v3_1 import Swing30V31Trader

VARIANTS = {
    'swing30_v2_1': ('trade_swing30_v2_1.s', 'P4_WINDOW', Swing30V21Trader),
    'swing30_v3_1': ('trade_swing30_v3_1.s', 'P4_WINDOW', Swing30V31Trader),
}
for name, (source, define, model) in VARIANTS.items():
    project.VARIANTS[name] = (source, define)
    project.TRADERS[name] = model

original_manifest = project.manifest


def manifest(args):
    result = original_manifest(args)
    paths = [Path(p) for p in ('tools/proyecto_swing_v2_1_v3_1.py',
             'tools/generar_swing_v2_1_v3_1.py', 'sw/trade_swing30_v2.s',
             'sw/trade_swing30_v3.s', 'strategy/swing30_d6_exp.py',
             'strategy/swing30_v2.py', 'strategy/swing30_v3.py', 'strategy/swing30.py',
             'strategy/swing.py', 'strategy/filtered.py')]
    for path in paths:
        result[path.as_posix()] = hashlib.sha256((project.ROOT / path).read_bytes()).hexdigest()
    return result


project.manifest = manifest


if __name__ == '__main__':
    project.main()
