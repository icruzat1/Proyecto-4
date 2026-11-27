"""Reglas causales de salida para Ancla. Toda orden se ejecuta en el precio siguiente."""
from atribuir import AnclaTrader, SeisSenales

REGLAS = ("voto", "pico16", "pico8", "pico8_sin_compra", "precio_venta")


class AnclaDefensa(AnclaTrader):
    def __init__(self, regla):
        super().__init__()
        if regla not in REGLAS:
            raise ValueError(regla)
        self.regla = regla
        self.senales = SeisSenales()
        self.maximo = 0
        self.primera_venta = 0
        self.liquidando = False

    def decide(self, precio):
        orden = super().decide(precio)
        cambio = self.senales.actualizar(precio)
        especial = precio <= 8 or self.accumulating or self.exiting
        acciones = self.account.shares
        if especial or not acciones:
            self.maximo = self.primera_venta = 0
            self.liquidando = False
        if especial:
            return orden

        # Se arma solo cuando Ancla ya quiso tomar ganancias con acciones en cartera.
        if self.maximo:
            self.maximo = max(precio, self.maximo)
            if self.regla == "precio_venta":
                retroceso = precio <= self.primera_venta - 2
            else:
                divisor = 16 if self.regla == "pico16" else 8
                retroceso = divisor * (self.maximo-precio) >= self.maximo
            self.liquidando |= retroceso
            if self.liquidando:
                return 128 | min(63, acciones)

        if self.senales.modo != 1:
            return orden
        if cambio and self.regla != "pico8_sin_compra":
            q = min(63, max(0, self.account.cash-3000-self.account.commission) // precio)
            return (64 | q) if q else 0
        if orden >> 6 != 2:
            return orden
        if self.regla == "voto":
            return orden if self.senales.anterior != 1 else 0
        if not self.maximo:
            self.maximo = self.primera_venta = precio
        return 0
