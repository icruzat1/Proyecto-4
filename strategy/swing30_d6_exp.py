"""Entrada quieta experimental: descuento de 6, no la regla original de 5."""
from filtered import FilteredTrader


class Descuento6Experimental:
    def entry_order(self, price, deviation):
        if self.active_market:
            return FilteredTrader.decide(self, price, deviation)
        if deviation >= 0:
            self.rebound_low = None
        elif self.rebound_low is None:
            if deviation <= -6 * 64:
                self.rebound_low = price
        else:
            self.rebound_low = min(self.rebound_low, price)
            if price > self.previous and price >= self.rebound_low + 3:
                self.rebound_low = None
                if price > self.previous_open - 16:
                    return 127
        return 0
