"""Modelo causal del selector de cuatro estrategias fijado al primer precio."""
from ancla import AnclaTrader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3_1 import Swing30V31Trader
from swing30_v3 import Swing30V3Trader

ESTRATEGIAS = {
    1: ("ancla", AnclaTrader),
    2: ("swing30_v2_1", Swing30V21Trader),
    4: ("swing30_v3_1", Swing30V31Trader),
    8: ("swing30_v3", Swing30V3Trader),
}


def nombre_estrategia(switches):
    return ESTRATEGIAS.get(switches & 15, ESTRATEGIAS[1])[0]


class Selector4Trader:
    def __init__(self, switches=0):
        self.trader = ESTRATEGIAS.get(switches & 15, ESTRATEGIAS[1])[1]()

    @property
    def account(self):
        return self.trader.account

    @property
    def pending(self):
        return self.trader.pending

    def receive(self, price):
        return self.trader.receive(price)
