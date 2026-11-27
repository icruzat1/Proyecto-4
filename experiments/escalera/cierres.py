"""Cierra al objetivo usando la caja y acciones efectivas. Nunca asume venta en el mismo tick."""
from estrategias import fabricar, vender


class Cierre:
    def __init__(self,nombre,umbral):
        self.base=fabricar(nombre)
        self.account=self.base.account
        self.umbral=umbral
        self.activado=False
        self.pending=0
        self.tick=0
        self.primer_cruce=None

    def receive(self,p):
        a=self.account
        if self.activado:
            a.execute(self.pending,p)
            self.pending=vender(a.shares)
        else:
            self.pending=self.base.receive(p)
            if a.cash+p*a.shares>=self.umbral:
                self.activado=True
                self.primer_cruce=self.tick
                self.pending=vender(a.shares)
        self.tick+=1
        return self.pending
