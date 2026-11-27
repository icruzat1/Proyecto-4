"""Candidata experimental: Ancla con reserva de caja reducida a 2.000.

No reemplaza Ancla; en la práctica conocida aumenta la caída y baja al reiniciar
la segunda mitad. Su propósito es medir el intercambio entre patrimonio y riesgo.
"""
from ancla import AnclaTrader
from reference import COMMISSION


class AnclaR2000Experimental(AnclaTrader):
    def decide(self, price):
        shares, cash = self.account.shares, self.account.cash
        if price <= 8:
            self.accumulating, self.exiting = True, False
            return 127 if cash >= price + COMMISSION else 0
        if self.accumulating and price >= 24:
            self.accumulating, self.exiting = False, True
        if self.exiting:
            if shares:
                return 128 | min(63, shares)
            self.exiting = False
        if self.accumulating:
            return 0
        drift = max(-24, min(24, self.anchor - self.opening))
        distance = 2 * (price - self.anchor) + drift
        if distance <= -4:
            quantity = min(63, max(0, cash - 2000 - COMMISSION) // price)
            return 64 | quantity if quantity else 0
        if distance >= 32 and shares:
            return 128 | min(63, shares)
        return 0
