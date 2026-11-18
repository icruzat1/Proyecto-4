"""Channel strategy with a permanent reserve after a drawdown to 8,000."""
from channel100 import Channel100Trader


class ReserveTrader(Channel100Trader):
    """After equity falls to 8,000, liquidate and trade only the 2-to-18 range."""
    def __init__(self):
        super().__init__()
        self.reserve = False
        self.liquidating = False

    def receive(self, price):
        decision = super().receive(price)
        shares = self.account.shares
        if not self.reserve:
            if self.account.cash + price * shares > 8000:
                return decision
            self.reserve = True
            self.liquidating = True
        if not shares:
            self.liquidating = False
        elif price >= 18:
            self.liquidating = True
        if self.liquidating:
            self.pending = 128 | min(63, shares)
        elif price <= 2:
            self.pending = 127
        else:
            self.pending = 0
        return self.pending
