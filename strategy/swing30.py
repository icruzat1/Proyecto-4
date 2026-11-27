"""Optimistic swing strategy for the 30,000 equity target."""
from filtered import FilteredTrader
from reference import COMMISSION
from swing import SwingTrader


class Swing30Trader(SwingTrader):
    """Buy a quiet rebound of three after a discount of five to the 64-tick mean."""

    stale_gain = 0

    def reinforcement_price_ok(self, price):
        return self.entry <= price <= self.entry + 4

    def entry_order(self, price, deviation):
        if self.active_market:
            return FilteredTrader.decide(self, price, deviation)
        if deviation >= 0:
            self.rebound_low = None
        elif self.rebound_low is None:
            if deviation <= -5 * 64:
                self.rebound_low = price
        else:
            self.rebound_low = min(self.rebound_low, price)
            if price > self.previous and price >= self.rebound_low + 3:
                self.rebound_low = None
                if price > self.previous_open - 16:
                    return 127
        return 0

    def decide(self, price, deviation):
        self.tick += 1
        shares = self.account.shares
        if self.was_holding != bool(shares):
            if shares:
                self.opened = self.tick
            else:
                self.next_quiet_entry = self.tick + 128
                self.liquidating = False
        self.was_holding = bool(shares)
        if abs(price - self.previous) >= 32:
            self.jump_pause = 5
        can_buy = self.jump_pause == 0
        self.jump_pause = max(0, self.jump_pause - 1)

        if not shares:
            signal = self.entry_order(price, deviation)
            if can_buy:
                if price <= 76:
                    return 127
                if self.active_market or self.tick >= self.next_quiet_entry:
                    return signal
            return 0

        if self.entry <= 76:
            sell = price >= self.entry + 64
        elif price <= self.entry - 20:
            sell = True
        elif self.active_market:
            self.rebound_low = None
            sell = price >= 240 or (price > 16 and price <= self.pivot - 24)
        else:
            recovered = deviation >= 8 * 64 and price >= self.entry + 12
            expired = self.tick - self.opened >= 256 and price < self.entry + self.stale_gain
            sell = recovered or expired
        if sell or self.liquidating:
            self.liquidating = True
            return 128 | min(63, shares)
        if (can_buy and shares in (63, 126, 189) and self.reinforcement_price_ok(price)
                and self.account.cash >= 16 * price + COMMISSION):
            return 127
        return 0
