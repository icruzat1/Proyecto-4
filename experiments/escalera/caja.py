"""Realiza dos reservas de efectivo y permite operar con el excedente."""
from estrategias import fabricar, vender

PISOS = (0, 15650, 23050)
UMBRALES = (16000, 23500)


class CajaProtegida:
    def __init__(self):
        self.base = fabricar("amplitud")
        self.account = self.base.account
        self.nivel = self.objetivo = self.fallos = 0

    @property
    def pending(self):
        return self.base.pending

    def receive(self, precio):
        orden = self.base.receive(precio)
        a = self.account
        piso = PISOS[self.nivel]
        assert a.cash >= piso
        if not self.objetivo and self.nivel < len(UMBRALES):
            if a.cash + a.shares * precio >= UMBRALES[self.nivel]:
                self.objetivo = PISOS[self.nivel + 1]
        if self.objetivo:
            if a.cash >= self.objetivo:
                self.nivel += 1
                piso = self.objetivo
                self.objetivo = 0
            elif a.shares:
                faltante = self.objetivo - a.cash + a.commission
                cantidad = min(a.shares, (faltante + precio - 1) // precio)
                orden = vender(cantidad)
            else:
                self.fallos += 1
                self.objetivo = 0
        if piso:
            cantidad = orden & 63
            if orden >> 6 == 1:
                cantidad = min(cantidad, max(0, a.cash - piso - a.commission) // 255)
                orden = 64 + cantidad if cantidad else 0
            elif orden >> 6 == 2 and a.cash + cantidad - a.commission < piso:
                orden = 0
        self.base.pending = orden
        return orden
