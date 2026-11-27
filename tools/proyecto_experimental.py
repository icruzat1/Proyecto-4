#!/usr/bin/env python3
"""Usa el banco del proyecto para candidatos experimentales, sin cambiar el selector activo."""
import hashlib
from pathlib import Path

import project
from ancla_r2000_exp import AnclaR2000Experimental
from swing30_v2_d6_exp import Swing30V2D6Experimental
from swing30_v3_d6_exp import Swing30V3D6Experimental


EXPERIMENTS = {
    'ancla_r2000_exp': ('trade_ancla_r2000_exp.s', None, AnclaR2000Experimental),
    'swing30_v2_d6_exp': ('trade_swing30_v2_d6_exp.s', 'P4_WINDOW', Swing30V2D6Experimental),
    'swing30_v3_d6_exp': ('trade_swing30_v3_d6_exp.s', 'P4_WINDOW', Swing30V3D6Experimental),
}
for name, (source, define, model) in EXPERIMENTS.items():
    project.VARIANTS[name] = (source, define)
    project.TRADERS[name] = model

original_manifest = project.manifest


def manifest(args):
    result = original_manifest(args)
    paths = [Path('tools/proyecto_experimental.py'), Path('tools/generar_candidatas_experimentales.py')]
    if args.variant == 'ancla_r2000_exp':
        paths += [Path('sw/trade_ancla.s'), Path('strategy/ancla.py')]
    elif args.variant in ('swing30_v2_d6_exp', 'swing30_v3_d6_exp'):
        paths += [Path('sw/trade_swing30_v2.s'), Path('sw/trade_swing30_v3.s'),
                  Path('strategy/swing30_d6_exp.py'), Path('strategy/swing30_v2.py'),
                  Path('strategy/swing30_v3.py'), Path('strategy/swing30.py'),
                  Path('strategy/swing.py'), Path('strategy/filtered.py')]
    for path in paths:
        result[path.as_posix()] = hashlib.sha256((project.ROOT / path).read_bytes()).hexdigest()
    return result


project.manifest = manifest


if __name__ == '__main__':
    project.main()
