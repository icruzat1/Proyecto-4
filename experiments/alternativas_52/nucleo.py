"""Conserva parte de una posición rentable hasta que retrocede un octavo desde su máximo."""
from modelos import AnclaTrader


class AnclaNucleo(AnclaTrader):
    def __init__(self):
        super().__init__()
        self.protegidas = 0
        self.ultimo_maximo = 0
        self.nueva_compra = False
        self.saliendo = False
        self.acciones_previas = 0

    def decide(self, precio):
        acciones = self.account.shares
        cambio = acciones - self.acciones_previas
        self.acciones_previas = acciones
        if cambio > 0:
            self.nueva_compra = True
        if self.saliendo and cambio < 0:
            self.protegidas = max(0, self.protegidas + cambio)
            self.saliendo = self.protegidas > 0
        base = super().decide(precio)
        if precio <= 8 or self.accumulating or self.exiting:
            self.protegidas = 0
            self.saliendo = self.nueva_compra = False
            return base
        if not acciones:
            self.protegidas = 0
            self.saliendo = False
            return base
        if base >> 6 == 2 and self.nueva_compra and not self.protegidas:
            self.protegidas = min(acciones, 2500 // self.opening)
            self.ultimo_maximo = precio
            self.nueva_compra = False
        if not self.protegidas:
            return base
        self.ultimo_maximo = max(self.ultimo_maximo, precio)
        if 8*(self.ultimo_maximo-precio) >= self.ultimo_maximo:
            self.saliendo = True
        if self.saliendo:
            return 128 | min(63, acciones, self.protegidas)
        if base >> 6 == 2:
            cantidad = min(base & 63, max(0, acciones-self.protegidas))
            return 128 | cantidad if cantidad else 0
        return base
