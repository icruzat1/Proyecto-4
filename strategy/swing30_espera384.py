"""Regla experimental: salida por falta de avance tras 384 ticks, no 256."""
from reference import COMMISSION


class Espera384Experimental:
    proteccion_v3 = False

    def decide(self, price, deviation):
        if (self.proteccion_v3 and self.account.shares and self.entry > 76 and
                self.pivot >= self.entry + 16 and price <= self.pivot - 8):
            self.liquidating = True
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
            expired = self.tick - self.opened >= 384 and price < self.entry + self.stale_gain
            sell = recovered or expired
        if sell or self.liquidating:
            self.liquidating = True
            return 128 | min(63, shares)
        if (can_buy and shares in (63, 126, 189) and self.reinforcement_price_ok(price)
                and self.account.cash >= 16 * price + COMMISSION):
            return 127
        return 0
