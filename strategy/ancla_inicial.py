"""Causal fixed-point strategy for the Espino core, with two price anchors."""
from reference import Account, COMMISSION


class AnclaInicial:
    PERIOD = 512
    DISCOUNT = 6
    PREMIUM = 2
    RESERVE = 1000

    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.opening = None
        self.anchor = self.residual = 0
        self.previous = self.pivot = 0
        self.block_ticks = self.travel = 0
        self.rising = self.active = False
        self.low_position = self.exiting = False

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        if self.opening is None:
            self.opening = self.anchor = self.previous = self.pivot = price
        self.account.execute(self.pending, price)
        self.travel += abs(price - self.previous)
        self.previous = price
        self.block_ticks += 1
        if self.block_ticks == 256:
            self.active = self.travel >= 320
            self.block_ticks = self.travel = 0
        if self.rising:
            self.pivot = max(self.pivot, price)
            if price <= self.pivot - 24:
                self.rising, self.pivot = False, price
        else:
            self.pivot = min(self.pivot, price)
            if price >= self.pivot + 24:
                self.rising, self.pivot = True, price
        self.pending = self.decide(price)

        # Accumulate the error instead of dividing an exponential average in RV32E.
        self.residual += price - self.anchor
        if self.residual >= self.PERIOD:
            self.anchor += 1
            self.residual -= self.PERIOD
        elif self.residual <= -self.PERIOD:
            self.anchor -= 1
            self.residual += self.PERIOD
        return self.pending

    def decide(self, price):
        shares, cash = self.account.shares, self.account.cash
        if price <= 8:
            self.low_position, self.exiting = True, False
            return 127 if cash >= price + COMMISSION else 0
        if self.low_position and price >= 24:
            self.low_position, self.exiting = False, True
        if self.exiting:
            if shares:
                return 128 | min(63, shares)
            self.exiting = False
        if self.low_position:
            return 0
        distance = 2*price - self.anchor - self.opening
        if self.active:
            buy = self.rising and price < 240
            sell = not self.rising or price >= 240
        else:
            buy = distance <= -2*self.DISCOUNT
            sell = distance >= 2*self.PREMIUM
        if buy:
            quantity = min(63, max(0, cash - self.RESERVE - COMMISSION) // price)
            return 64 | quantity if quantity else 0
        if sell and shares:
            return 128 | min(63, shares)
        return 0
