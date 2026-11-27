"""Swing v2.1: v2 con descuento de entrada tranquila de seis puntos.

Es una alternativa experimental: la ronda completa mejora, pero la segunda
mitad reiniciada no mejora respecto de v2. La versión v2 original se conserva.
"""
from swing30_d6_exp import Descuento6Experimental
from swing30_v2 import Swing30V2Trader


class Swing30V21Trader(Descuento6Experimental, Swing30V2Trader):
    pass
