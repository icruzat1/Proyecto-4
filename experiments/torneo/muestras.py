"""Ventanas datadas y escenarios de tres series con reinicio en cada una."""
import csv
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"experiments/escalera"))
from probar_caja import fabrica
from evaluar_tramos import ETAPAS, reserva, leer, escribir_csv, simular

OUT = ROOT/"evidence/competition/torneo"
BUILD = ROOT/"build/torneo"
ETAPAS_T = {"desarrollo": ETAPAS["formacion"], "G": OUT/"G", "H": OUT/"H"}
MERCADOS = ("NFLX", "AAPL", "TSLA", "AMD", "META")
ESCALAS = ("banda25", "banda50")
CONTROLES = ("SW1", "reservasw", "caja_protegida", "amplitud")


def series(etapa):
    return [(m, np.frombuffer(px, dtype=np.uint8)) for m,px in reserva(ETAPAS_T[etapa]) if m["escala"] in ESCALAS]


def indice_ternas(mercados, distintas=False):
    return np.asarray([c for c in combinations(range(len(mercados)), 3)
                       if not distintas or len({mercados[i] for i in c}) == 3])


def estadisticas(candidato, base, indices):
    nuevo = np.asarray(candidato)[indices].sum(axis=1)
    original = np.asarray(base)[indices].sum(axis=1)
    delta = nuevo - original
    return dict(ternas=len(nuevo), media=float(nuevo.mean()), mediana=float(np.median(nuevo)),
                q25=float(np.percentile(nuevo,25)), q10=float(np.percentile(nuevo,10)),
                mediana_pareada=float(np.median(delta)), victorias=int((delta>0).sum()),
                empates=int((delta==0).sum()), bajo30000=int((nuevo<30000).sum()))


def firma(path):
    return sha256(Path(path).read_bytes()).hexdigest()
