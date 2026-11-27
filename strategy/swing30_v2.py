"""Swing30 de entrega. Reglas causales compartidas por las dos prácticas."""
from swing30 import Swing30Trader


class Swing30V2Trader(Swing30Trader):
    # Avance mínimo sobre el primer precio de compra para mantener una posición
    # ordinaria de 256 ticks o más mientras el mercado esté en modo tranquilo.
    stale_gain = 8

    def reinforcement_price_ok(self, price):
        return price >= self.previous and super().reinforcement_price_ok(price)
