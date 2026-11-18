"""Competition candidate. All decisions use only prices already received via SPI."""
from collections import deque

from reference import Account


class ActivityTrader:
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.window = deque(maxlen=64)
        self.total = 0
        self.previous = None
        self.pivot = None
        self.block_ticks = 0
        self.travel = 0
        self.active_market = False
        self.armed = False

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        held = bool(self.account.shares)
        self.account.execute(self.pending, price)
        self.pending = 0
        if self.previous is None:
            self.previous = self.pivot = price
        if held != bool(self.account.shares):
            self.pivot = price
            self.armed = False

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
            if self.active_market:
                self.armed = False
                if self.account.shares:
                    if price <= self.pivot - 24 and price > 16:
                        self.pending = 128 | self.account.shares
                elif price >= self.pivot + 24 or price <= 16:
                    self.pending = 64 | 63
            elif self.account.shares:
                if deviation >= 0:
                    self.pending = 128 | self.account.shares
            elif deviation >= 0:
                self.armed = False
            elif self.armed and price > self.previous:
                self.pending = 64 | 63
                self.armed = False
            elif deviation <= -512:
                self.armed = True
            self.total -= self.window[0]
        self.window.append(price)
        self.total += price
        self.previous = price
        return self.pending
