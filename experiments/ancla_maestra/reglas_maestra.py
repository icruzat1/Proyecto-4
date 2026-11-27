"""Modificaciones causales de la estrategia Ancla grabada en SW1."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "strategy"))
from ancla import AnclaTrader
from reference import COMMISSION

NOMBRES = ("SW1", "lote8", "rebote", "salida", "rebote_salida")


class AnclaEnsayo(AnclaTrader):
    def __init__(self, nombre):
        super().__init__()
        if nombre not in NOMBRES:
            raise ValueError(nombre)
        self.filtrar_lote = nombre == "lote8"
        self.esperar_rebote = nombre in ("rebote", "rebote_salida")
        self.seguir_subida = nombre in ("salida", "rebote_salida")
        self.minimo = self.entrada = self.maximo = None
        self.vendiendo = False

    def decide(self, price):
        orden = super().decide(price)
        if price <= 8 or self.exiting or self.accumulating:
            self.minimo = self.entrada = self.maximo = None
            self.vendiendo = False
            return orden

        shares = self.account.shares
        if not shares:
            self.entrada = self.maximo = None
            self.vendiendo = False
            if self.esperar_rebote:
                if self.minimo is None:
                    if orden >> 6 == 1:
                        self.minimo = price
                else:
                    self.minimo = min(self.minimo, price)
                    if price >= self.minimo + 4 and price >= self.anchor:
                        q = min(63, max(0, self.account.cash - 3000 - COMMISSION) // price)
                        if q:
                            self.minimo = None
                            return 64 | q
                return 0
        elif self.seguir_subida:
            if self.entrada is None:
                self.entrada = price
            if self.maximo is None and (orden >> 6 == 2 or price >= self.entrada + 8):
                self.maximo = price
            if self.maximo is not None:
                self.maximo = max(self.maximo, price)
                if price <= self.maximo - 4:
                    self.vendiendo = True
                return (128 | min(63, shares)) if self.vendiendo else 0

        if self.filtrar_lote and orden >> 6 == 1 and (orden & 63) < 8:
            return 0
        return orden


class AnclaRango(AnclaTrader):
    """Dos reservas de caja según el rango observado desde el reinicio."""

    def __init__(self, confirmar=False):
        super().__init__()
        self.piso, self.techo = 255, 1
        self.confirmar = confirmar
        self.minimo_pendiente = None

    def decide(self, price):
        self.piso = min(self.piso, price)
        self.techo = max(self.techo, price)
        amplitud = self.techo - self.piso
        orden = super().decide(price)
        if price <= 8 or self.exiting or self.accumulating:
            self.minimo_pendiente = None
            return orden
        if orden >> 6 == 2:
            self.minimo_pendiente = None
            if amplitud >= 32 and 4 * (self.techo - price) > amplitud:
                return 0
            return orden
        zona_baja = (amplitud >= 32 and 4 * (price-self.piso) <= amplitud
                     and price <= self.anchor)
        ampliar = self.confirmada(price, amplitud, zona_baja) if self.confirmar else zona_baja
        if ampliar or orden >> 6 == 1:
            reserva = 1500 if ampliar else 6500
            cantidad = min(63, max(0, self.account.cash-reserva-COMMISSION) // price)
            return (64 | cantidad) if cantidad else 0
        return 0

    def confirmada(self, price, amplitud, zona_baja):
        if 2*(price-self.piso) > amplitud:
            self.minimo_pendiente = None
        elif self.minimo_pendiente is None:
            if zona_baja:
                self.minimo_pendiente = price
        else:
            self.minimo_pendiente = min(price, self.minimo_pendiente)
            if price >= self.anchor and 16*price >= 17*self.minimo_pendiente:
                self.minimo_pendiente = None
                return True
        return False


class AnclaInicioParcial(AnclaTrader):
    """Una compra de hasta un cuarto de la caja inicial al recibir el primer precio."""

    def __init__(self):
        super().__init__()
        self.primera_orden = True

    def decide(self, price):
        orden = super().decide(price)
        if not self.primera_orden:
            return orden
        self.primera_orden = False
        if orden:
            return orden
        cantidad = min(63, max(0, self.account.cash // 4 - COMMISSION) // price)
        return (64 | cantidad) if cantidad else 0


def crear(nombre):
    if nombre == "inicio25":
        return AnclaInicioParcial()
    if nombre == "tramos_rango":
        return AnclaRango()
    if nombre == "proteccion":
        return AnclaProtegida()
    if nombre == "segundo_confirmado":
        return AnclaRango(confirmar=True)
    return AnclaTrader() if nombre == "SW1" else AnclaEnsayo(nombre)


class AnclaProtegida(AnclaTrader):
    """Recorta a la mitad la posición ante una caída sostenida de la media."""

    def __init__(self):
        super().__init__()
        self.max_media = self.min_media = 0
        self.tope_acciones = None

    def decide(self, price):
        orden = super().decide(price)
        if self.tope_acciones is None:
            self.max_media = max(self.max_media, self.anchor)
            if 8 * self.anchor > 7 * self.max_media:
                return orden
            self.tope_acciones = self.account.shares // 2
            self.min_media = self.anchor
        else:
            self.min_media = min(self.min_media, self.anchor)
            if 16 * self.anchor >= 17 * self.min_media:
                self.tope_acciones = None
                self.max_media = self.anchor
                return orden
        excedente = self.account.shares - self.tope_acciones
        venta_ancla = (orden & 63) if orden >> 6 == 2 else 0
        cantidad = min(63, max(0, excedente, venta_ancla))
        return (128 | cantidad) if cantidad else 0
