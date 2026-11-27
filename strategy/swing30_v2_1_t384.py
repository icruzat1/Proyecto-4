"""Variante de investigación de v2.1; no sustituye la versión cargada."""
from swing30_espera384 import Espera384Experimental
from swing30_v2_1 import Swing30V21Trader


class Swing30V21T384(Espera384Experimental, Swing30V21Trader):
    pass
