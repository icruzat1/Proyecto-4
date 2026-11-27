"""Protege parte de la subida de una posición ordinaria de Swing30 v2."""
from swing30_v2 import Swing30V2Trader


class Swing30V3Trader(Swing30V2Trader):
    def decide(self, price, deviation):
        if (self.account.shares and self.entry > 76
                and self.pivot >= self.entry + 16 and price <= self.pivot - 8):
            self.liquidating = True
        return super().decide(price, deviation)
