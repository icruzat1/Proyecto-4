"""Referencia para la selección fijada por los pulsadores antes del primer tick."""
from ancla import AnclaTrader
from swing30_v3 import Swing30V3Trader


class SelectorTrader:
    def __init__(self, switches=0):
        self.trader = Swing30V3Trader() if (switches & 3) == 2 else AnclaTrader()

    @property
    def account(self):
        return self.trader.account

    @property
    def pending(self):
        return self.trader.pending

    def receive(self, price):
        return self.trader.receive(price)
