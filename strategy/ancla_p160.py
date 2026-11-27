"""Ancla experimental con actualización de referencia de período 160.

No reemplaza la Ancla de la placa. Aunque mejoró la ronda completa conocida,
perdió frente a la versión base en los cuatro cortes de desarrollo de 2.500.
"""
from ancla import AnclaTrader


class AnclaP160Trader(AnclaTrader):
    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        if self.opening is None:
            self.opening = self.anchor = price
        self.account.execute(self.pending, price)
        self.pending = self.decide(price)
        self.residual += price - self.anchor
        if self.residual >= 160:
            self.anchor += 1
            self.residual -= 160
        elif self.residual <= -160:
            self.anchor -= 1
            self.residual += 160
        return self.pending
