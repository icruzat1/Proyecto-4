"""Referencia independiente, tick a tick; los tres parámetros quedaron fijos tras el ajuste."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'experiments/senales'))
from observador import Giro32,Observador,BAJA,REBOTE,ALZA,RETROCESO
class Giro32R(Giro32):
    def __init__(self):
        super().__init__()
        self.maximo=0
    def decidir(self,p,flags):
        tenia=self.account.shares
        self.account.execute(self.pending,p)
        q=self.account.shares
        if q and not tenia:self.entrada=self.maximo=p
        self.pending=0
        if q:
            self.maximo=max(self.maximo,p)
            if (p<=self.entrada-12 or (self.maximo>=self.entrada+24 and p<=self.maximo-12)
                or (p>=self.entrada+16 and (flags & (ALZA|RETROCESO))==(ALZA|RETROCESO))):
                self.pending=128|q
        elif (flags & (BAJA|REBOTE))==(BAJA|REBOTE):self.pending=127
        return self.pending
