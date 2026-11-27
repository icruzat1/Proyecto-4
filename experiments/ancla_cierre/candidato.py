"""Ancla y las reglas de liquidación fijadas para el ensayo de cinco activos."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'strategy'))
from ancla import AnclaTrader
from reference import COMMISSION

META = 23000
SENAL = 23500


class AnclaCierre(AnclaTrader):
    def __init__(self, confirmado=True, emergencia='original'):
        super().__init__()
        if emergencia not in ('original', 'reserva', 'escalonada'):
            raise ValueError(emergencia)
        self.confirmado = confirmado
        self.emergencia = emergencia
        self.liquidando = self.terminado = False
        self.intentos = self.fallidos = self.apartado = 0

    def decide(self, price):
        cash, shares = self.account.cash, self.account.shares
        if self.terminado:
            return 0
        if self.liquidando and not shares:
            self.liquidando = False
            if cash < META:
                self.fallidos += 1
            if not self.confirmado or cash >= META:
                self.terminado = True
                return 0
            self.accumulating = self.exiting = False
            self.apartado = 0
        if not shares and self.confirmado and cash >= META:
            self.terminado = True
            return 0
        if not self.liquidando and cash + shares * price >= SENAL:
            self.intentos += 1
            self.liquidando = bool(shares)
            if not shares:
                self.terminado = True
                return 0
        if self.liquidando:
            return 128 | min(63, shares)
        if price <= 8 and self.emergencia != 'original':
            if not self.accumulating:
                self.apartado = cash // 2
            if self.emergencia == 'reserva' or price > 4:
                self.accumulating, self.exiting = True, False
                reserva = 3000 if self.emergencia == 'reserva' else self.apartado
                q = min(63, max(0, cash - reserva - COMMISSION) // price)
                return (64 | q) if q else 0
        return super().decide(price)
