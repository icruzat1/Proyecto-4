"""Swing30 with a cash reserve after the first closed profit."""
from reference import COMMISSION
from swing30 import Swing30Trader


class ProtectedSwing30Trader(Swing30Trader):
    def __init__(self):
        super().__init__()
        self.protect_cash = False

    def decide(self, price, deviation):
        decision = super().decide(price, deviation)
        if not self.account.shares and self.account.cash >= 10128:
            self.protect_cash = True
        if decision >> 6 != 1 or not self.protect_cash:
            return decision
        estimated_price = min(255, price + 8)
        available = max(0, self.account.cash - 10032 - COMMISSION)
        quantity = min(decision & 63, available // estimated_price)
        return (64 | quantity) if quantity else 0
