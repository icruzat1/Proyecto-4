"""Reglas de entrada causales sobre el firmware de Ancla con cierre confirmado."""
from dataclasses import dataclass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/ancla_cierre"))
from candidato import AnclaCierre
from reference import COMMISSION


@dataclass(frozen=True)
class Regla:
    nombre: str
    familia: str
    reserva: int = 3000
    octavos: int = 0
    rebote: int = 0
    beneficio: int = 0


BASE = Regla("Cierre confirmado", "base")


def catalogo():
    candidatos = [BASE]
    for reserva in (5000, 7000, 8500):
        for octavos in (1, 2):
            candidatos.append(Regla(f"T{reserva}-{octavos}", "entrada", reserva, octavos))
    for rebote in (1, 2, 4):
        candidatos.append(Regla(f"G{rebote}", "entrada", rebote=rebote))
        for octavos in (1, 2):
            candidatos.append(Regla(f"T7000-{octavos}-G{rebote}", "entrada", 7000, octavos, rebote))
    for rebote in (0, 1, 2):
        for beneficio in (2, 4, 8):
            candidatos.append(Regla(f"G{rebote}-V{beneficio}", "ciclo", rebote=rebote, beneficio=beneficio))
    return {r.nombre: r for r in candidatos}


class AnclaEntrada(AnclaCierre):
    def __init__(self, regla):
        super().__init__()
        self.regla = regla
        self.minimo_pendiente = None
        self.primera_compra = None
        self.segundo_tramo = False
        self.venta_ordinaria = False

    def decide(self, price):
        cash = self.account.cash
        shares = self.account.shares
        if shares and self.primera_compra is None:
            # receive() ya ejecutó la orden anterior a este precio.
            self.primera_compra = price
            self.minimo_pendiente = None
        elif not shares and self.primera_compra is not None:
            self.primera_compra = None
            self.segundo_tramo = self.venta_ordinaria = False

        orden = super().decide(price)
        if self.terminado or self.liquidando or self.accumulating or self.exiting or price <= 8:
            self.minimo_pendiente = None
            self.venta_ordinaria = False
            return orden

        regla = self.regla
        if shares:
            if regla.octavos and 8*price <= (8-regla.octavos)*self.primera_compra:
                self.segundo_tramo = True
            if regla.beneficio and price >= self.primera_compra + regla.beneficio:
                self.venta_ordinaria = True
            if self.venta_ordinaria:
                return 128 | min(63, shares)

        compra = orden >> 6 == 1
        if not shares and regla.rebote:
            if compra and self.minimo_pendiente is None:
                self.minimo_pendiente = price
            if self.minimo_pendiente is None:
                return orden
            self.minimo_pendiente = min(price, self.minimo_pendiente)
            distancia = 2*(price-self.anchor) + max(-24, min(24, self.anchor-self.opening))
            if distancia > 0:
                self.minimo_pendiente = None
                return 0
            if price - self.minimo_pendiente < regla.rebote:
                return 0
            self.minimo_pendiente = None
            compra = True
        if not compra:
            return orden
        reserva = 3000 if self.segundo_tramo else regla.reserva
        cantidad = min(63, max(0, cash-reserva-COMMISSION)//price)
        return (64 | cantidad) if cantidad else 0
