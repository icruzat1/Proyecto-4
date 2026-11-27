"""Swing v3.1: v3 con descuento de entrada tranquila de seis puntos.

Es una alternativa experimental; no sustituye la v3 cargada en la placa.
"""
from swing30_d6_exp import Descuento6Experimental
from swing30_v3 import Swing30V3Trader


class Swing30V31Trader(Descuento6Experimental, Swing30V3Trader):
    pass
