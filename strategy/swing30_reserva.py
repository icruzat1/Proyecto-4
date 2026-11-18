"""Swing30 with cash set aside for accumulating shares at low prices."""
from reference import COMMISSION
from swing30 import Swing30Trader


class Swing30Reserva(Swing30Trader):
    def __init__(self, reserve, buy_limit, exit_spread):
        super().__init__()
        self.reserve = reserve
        self.buy_limit = buy_limit
        self.exit_price = buy_limit + exit_spread
        self.accumulating = False
        self.exiting = False

    def ordinary_order(self, price, deviation):
        return super().decide(price, deviation)

    def decide(self, price, deviation):
        ordinary_order = self.ordinary_order(price, deviation)
        account = self.account
        if self.accumulating and not account.shares:
            self.accumulating = self.exiting = False

        if self.accumulating and (self.exiting or price >= self.exit_price):
            self.exiting = True
            return 128 | min(63, account.shares)

        if price <= self.buy_limit and account.cash >= price + COMMISSION:
            self.accumulating = True
            return 127
        if self.accumulating:
            return 0
        if ordinary_order >> 6 == 1 and self.reserve:
            # Use the observed price; fills on a jump may consume part of the reserve.
            quantity = min(ordinary_order & 63, max(0, account.cash - self.reserve - COMMISSION) // price)
            return 64 | quantity if quantity else 0
        return ordinary_order


class Swing30Banda(Swing30Reserva):
    """Use a slower moving average to trade swings in quiet markets."""
    def __init__(self, reserve, shift, discount, premium):
        super().__init__(reserve, 8, 12)
        self.shift = shift
        self.discount = discount
        self.premium = premium
        self.average = None

    def receive(self, price):
        # Keep 12 fractional bits so small price changes can move the filter.
        if self.average is None:
            self.average = price << 12
        order = super().receive(price)
        self.average += ((price << 12) - self.average) >> self.shift
        return order

    def ordinary_order(self, price, deviation):
        order = super().ordinary_order(price, deviation)
        if self.active_market:
            return order
        distance = (price << 12) - self.average
        if distance <= -(self.discount << 12):
            return 127
        if distance >= self.premium << 12 and self.account.shares:
            return 128 | min(63, self.account.shares)
        return 0
