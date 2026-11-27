"""Salidas parciales y seis comparaciones de precio para el programa Ancla."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"strategy"))
from ancla import AnclaTrader

HORIZONTES = (1, 2, 4, 8, 16, 32)
NOMBRES = ("SW1", "mitad", "mitad_protegida", "seis_alza", "seis_ambos", "seis_mitad")


class SeisSenales:
    """Actualiza seis horizontes con un buffer circular de 32 cierres de bloque."""
    def __init__(self):
        self.historia = [0]*32
        self.pos = self.ticks = self.bloques = self.modo = self.anterior = 0

    def actualizar(self, precio):
        self.ticks += 1
        if self.ticks < 128:
            return False
        self.ticks = 0
        previo = self.modo
        if self.bloques == 32:
            votos = 0
            for h in HORIZONTES:
                d = precio-self.historia[(self.pos-h) & 31]
                votos += (d >= 2) - (d <= -2)
            signo = 1 if votos >= 4 else -1 if votos <= -4 else 0
            if signo and signo == self.anterior:
                self.modo = signo
            self.anterior = signo
        self.historia[self.pos] = precio
        self.pos = (self.pos+1) & 31
        self.bloques = min(32, self.bloques+1)
        return self.modo != previo


class AnclaSeguimiento(AnclaTrader):
    def __init__(self, nombre, commission=5):
        super().__init__(commission)
        if nombre not in NOMBRES[1:]:
            raise ValueError(nombre)
        self.nombre = nombre
        self.indicadores = SeisSenales() if nombre.startswith("seis_") else None
        self.resto = None
        self.maximo = 0

    def venta_parcial(self, precio, orden):
        acciones = self.account.shares
        if orden >> 6 == 1 or not acciones:
            self.resto = None
            return orden
        if self.resto is None:
            if orden >> 6 != 2:
                return orden
            self.resto = acciones // 2
            self.maximo = precio
        self.maximo = max(precio, self.maximo)
        if self.nombre == "mitad_protegida" and 8*precio <= 7*self.maximo:
            self.resto = 0
        q = min(63,max(0, acciones-self.resto))
        return (128 | q) if q else 0

    def decide(self, precio):
        orden = super().decide(precio)
        cambio = self.indicadores.actualizar(precio) if self.indicadores else False
        if precio <= 8 or self.accumulating or self.exiting:
            self.resto = None
            return orden
        if not self.indicadores:
            return self.venta_parcial(precio, orden)
        modo = self.indicadores.modo
        if self.nombre == "seis_mitad":
            if modo == 1:
                return self.venta_parcial(precio, orden)
            self.resto = None
            return orden
        if modo == 1:
            if cambio:
                q = min(63, max(0, self.account.cash-3000-self.account.commission) // precio)
                return (64 | q) if q else 0
            return 0 if orden >> 6 == 2 else orden
        if modo == -1 and self.nombre == "seis_ambos":
            q = min(63,self.account.shares)
            return (128 | q) if q else 0
        return orden


def fabricar(nombre):
    return AnclaTrader() if nombre == "SW1" else AnclaSeguimiento(nombre)
