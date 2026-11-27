"""Referencia del selector de Ancla y Swing30 v2/v3 al primer precio."""
from ancla import AnclaTrader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader


ESTRATEGIAS = {1: ('ancla', AnclaTrader),
               2: ('swing30_v2', Swing30V2Trader),
               4: ('swing30_v3', Swing30V3Trader)}


def nombre_estrategia(switches):
    return ESTRATEGIAS.get(switches & 7, ESTRATEGIAS[1])[0]


class Selector3Trader:
    def __init__(self, switches=0):
        self.trader = ESTRATEGIAS.get(switches & 7, ESTRATEGIAS[1])[1]()

    @property
    def account(self):
        return self.trader.account

    @property
    def pending(self):
        return self.trader.pending

    def receive(self, price):
        return self.trader.receive(price)
