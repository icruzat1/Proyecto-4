"""Ancla competition firmware reference, using only current and previous SPI prices."""
from reference import Account, COMMISSION


class AnclaTrader:
    def __init__(self, commission=COMMISSION):
        self.account = Account(commission=commission)
        self.pending = 0
        self.opening = None
        self.anchor = self.residual = 0
        self.accumulating = self.exiting = False

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        if self.opening is None:
            self.opening = self.anchor = price
        self.account.execute(self.pending, price)
        self.pending = self.decide(price)

        # Integrate the signed error. One step per tick also bounds work on a jump.
        self.residual += price - self.anchor
        if self.residual >= 128:
            self.anchor += 1
            self.residual -= 128
        elif self.residual <= -128:
            self.anchor -= 1
            self.residual += 128
        return self.pending

    def decide(self, price):
        shares, cash = self.account.shares, self.account.cash
        if price <= 8:
            self.accumulating, self.exiting = True, False
            return 127 if cash >= price + self.account.commission else 0
        if self.accumulating and price >= 24:
            self.accumulating, self.exiting = False, True
        if self.exiting:
            if shares:
                return 128 | min(63, shares)
            self.exiting = False
        if self.accumulating:
            return 0

        # Twice the distance to the midpoint of the slow anchor and the opening
        # adjusted to lie within 24 units of the slow anchor.
        drift = max(-24, min(24, self.anchor - self.opening))
        distance = 2*(price - self.anchor) + drift
        if distance <= -4:
            quantity = min(63, max(0, cash - 3000 - self.account.commission) // price)
            return 64 | quantity if quantity else 0
        if distance >= 32 and shares:
            return 128 | min(63, shares)
        return 0
