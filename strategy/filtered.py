"""Causal strategy with a rebound confirmation and a block trend filter."""
from collections import deque

from reference import Account


class FilteredTrader:
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.window = deque(maxlen=64)
        self.total = 0
        self.previous = None
        self.block_ticks = 0
        self.travel = 0
        self.active_market = False
        self.block_open = self.previous_open = 0
        self.pivot = self.entry = 0
        self.rebound_low = None

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        if self.previous is None:
            self.previous = self.pivot = self.block_open = price
        held = bool(self.account.shares)
        self.account.execute(self.pending, price)
        self.pending = 0
        if held != bool(self.account.shares):
            self.pivot = price
            self.rebound_low = None
            if self.account.shares:
                self.entry = price

        if self.block_ticks == 0:
            self.previous_open, self.block_open = self.block_open, price
        self.travel += abs(price - self.previous)
        self.block_ticks += 1
        if self.block_ticks == 256:
            self.active_market = self.travel >= 320
            self.block_ticks = self.travel = 0

        if self.account.shares:
            self.pivot = max(self.pivot, price)
        else:
            self.pivot = min(self.pivot, price)
        if len(self.window) == 64:
            deviation = 64 * price - self.total
            self.pending = self.decide(price, deviation)
            self.total -= self.window[0]
        self.window.append(price)
        self.total += price
        self.previous = price
        return self.pending

    def decide(self, price, deviation):
        shares = self.account.shares
        if shares and price <= self.entry - 16:
            return 128 | shares
        if self.active_market:
            self.rebound_low = None
            if shares:
                if price >= 240 or (price > 16 and price <= self.pivot - 24):
                    return 128 | shares
            elif price < 240 and (price <= 16 or price >= self.pivot + 24):
                return 127
        elif shares:
            if deviation >= 0:
                return 128 | shares
        elif deviation >= 0:
            self.rebound_low = None
        elif self.rebound_low is not None:
            self.rebound_low = min(self.rebound_low, price)
            if price > self.previous and price >= self.rebound_low + 2:
                self.rebound_low = None
                if price > self.previous_open - 12:
                    return 127
        elif deviation <= -256:
            self.rebound_low = price
        return 0
