"""Filtered strategy with a second order and serial liquidation, for Espino."""
from filtered import FilteredTrader
from reference import COMMISSION


class ScaledTrader(FilteredTrader):
    def __init__(self):
        super().__init__()
        self.liquidating = False
        self.pause = 0

    def decide(self, price, deviation):
        jump = abs(price - self.previous) >= 32
        if jump:
            self.pause = 5
        buy_allowed = self.pause == 0
        self.pause = max(0, self.pause - 1)

        shares = self.account.shares
        if not shares:
            self.liquidating = False
            signal = super().decide(price, deviation)
            return signal if buy_allowed else 0

        # The parent's nonzero signal while holding means "sell the position".
        # Encode each actual SPI order separately so it fits in six quantity bits.
        if self.liquidating or super().decide(price, deviation):
            self.liquidating = True
            return 128 | min(shares, 63)

        # Each quote can fill only the order from the preceding tick. Available
        # cash at execution determines the final size, including partial fills.
        if (shares == 63 and buy_allowed
                and self.entry <= price <= self.entry + 4
                and self.account.cash >= (price << 4) + COMMISSION):
            return 127
        return 0


class GuardedTrader(ScaledTrader):
    """Reduce the next entry after a loss measured with the position closed."""
    def __init__(self):
        super().__init__()
        self.best_cash = self.account.cash

    def decide(self, price, deviation):
        signal = super().decide(price, deviation)
        if self.account.shares:
            return signal
        cash = self.account.cash
        self.best_cash = max(self.best_cash, cash)
        if not signal or cash <= 4096:
            return 0
        if cash <= 6144:
            return 64 | 16
        if 4 * cash <= 3 * self.best_cash:
            return 64 | 32
        return signal
