"""Experimental parameters for the oscillation strategy."""
from filtered import FilteredTrader
from reference import COMMISSION
from swing import SwingTrader


class ExperimentalTrader(SwingTrader):
    """Alter stop, recovery margin, holding time and quiet-market pause."""
    def decide(self, price, deviation):
        self.tick += 1
        shares = self.account.shares
        if self.was_holding != bool(shares):
            if shares:
                self.opened = self.tick
            else:
                self.next_quiet_entry = self.tick + 384
                self.liquidating = False
        self.was_holding = bool(shares)
        if abs(price - self.previous) >= 32:
            self.jump_pause = 5
        can_buy = self.jump_pause == 0
        self.jump_pause = max(self.jump_pause - 1, 0)

        if not shares:
            signal = FilteredTrader.decide(self, price, deviation)
            if not can_buy:
                return 0
            if price <= 16:
                return 127
            if self.active_market or self.tick >= self.next_quiet_entry:
                return signal
            return 0

        if self.entry <= 16:
            exit_signal = price >= self.entry + 48
        elif price <= self.entry - 24:
            exit_signal = True
        elif self.active_market:
            self.rebound_low = None
            exit_signal = price >= 240 or (price > 16 and price <= self.pivot - 24)
        else:
            recovered = deviation >= 4 * 64 and price >= self.entry + 2
            expired = self.tick - self.opened >= 768 and price < self.entry
            exit_signal = recovered or expired
        if exit_signal or self.liquidating:
            self.liquidating = True
            return 128 | min(63, shares)
        if (can_buy and shares in (63, 126, 189) and self.entry <= price <= self.entry + 4
                and self.account.cash >= 16 * price + COMMISSION):
            return 127
        return 0


