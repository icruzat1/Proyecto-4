"""Swing v3 con descuento experimental de 6; no es la imagen de la placa."""
from swing30_d6_exp import Descuento6Experimental
from swing30_v3 import Swing30V3Trader


class Swing30V3D6Experimental(Descuento6Experimental, Swing30V3Trader):
    pass
