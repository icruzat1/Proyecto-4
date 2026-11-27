"""Variante de investigación de v3.1; no sustituye la versión cargada."""
from swing30_espera384 import Espera384Experimental
from swing30_v3_1 import Swing30V31Trader


class Swing30V31T384(Espera384Experimental, Swing30V31Trader):
    proteccion_v3 = True
