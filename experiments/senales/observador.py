"""Observador experimental P32. Se alimenta una sola vez por precio, en orden."""
from pathlib import Path
from collections import deque
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'strategy'))
from reference import Account

BLOQUE, RANGO, GIRO, STOP = 32, 8, 3, 16
LISTO, BAJA, ALZA, REBOTE, RETROCESO = 1, 2, 4, 8, 16


class Observador:
    """Los bits usan el último bloque *anterior*, y el extremo hasta el tick actual."""
    def __init__(self):
        self.n = self.regimen = 0
        self.anterior = self.apertura = self.min_ant = self.max_ant = 0
        self.minimo, self.maximo = 255, 0

    def recibir(self, p):
        if not 1 <= p <= 255:
            raise ValueError('Precio SPI fuera de rango')
        bajo, alto = min(self.minimo, p), max(self.maximo, p)
        flags = self.regimen
        if flags & LISTO:
            if p > self.anterior and p >= min(bajo, self.min_ant) + GIRO:
                flags |= REBOTE
            if p < self.anterior and p + GIRO <= max(alto, self.max_ant):
                flags |= RETROCESO
        if self.n == 0:
            self.apertura = p
        if self.n == BLOQUE - 1:
            rango = alto - bajo
            cambio = p - self.apertura
            self.regimen = LISTO
            if rango >= RANGO:
                if 2 * cambio >= rango:
                    self.regimen |= ALZA
                elif -2 * cambio >= rango:
                    self.regimen |= BAJA
            self.min_ant, self.max_ant = bajo, alto
            self.minimo, self.maximo, self.n = 255, 0, 0
        else:
            self.minimo, self.maximo, self.n = bajo, alto, self.n + 1
        self.anterior = p
        return flags


def veto(flags):
    return bool(flags & BAJA) and not (flags & REBOTE)


class Filtro:
    """Una sola cartera real, también para la estrategia base. Ninguna orden ficticia."""
    def __init__(self, base):
        self.base = base
        self.account = base.account
        self.intentos_vetados = 0
        self.primer_veto = -1
        self.t = 0

    @property
    def pending(self):
        return self.base.pending

    def decidir(self, p, flags):
        decision = self.base.receive(p)
        if decision >> 6 == 1 and veto(flags):
            self.base.pending = 0
            self.intentos_vetados += 1
            if self.primer_veto == -1:
                self.primer_veto = self.t
        self.t += 1
        return self.base.pending


class Giro32:
    """Independiente. Una posición de hasta 63 acciones; el límite de pérdida es señal, no precio garantizado."""
    def __init__(self):
        self.account = Account()
        self.pending = self.entrada = 0

    def decidir(self, p, flags):
        tenia = self.account.shares
        self.account.execute(self.pending, p)
        q = self.account.shares
        if q and not tenia:
            self.entrada = p
        self.pending = 0
        if not q and (flags & (BAJA | REBOTE)) == (BAJA | REBOTE):
            self.pending = 127
        elif q and ((flags & (ALZA | RETROCESO)) == (ALZA | RETROCESO) or p <= self.entrada - STOP):
            self.pending = 128 | q
        return self.pending


class Brujula:
    """Estrategia independiente: dos horizontes deben coincidir en dirección."""
    def __init__(self):
        self.account = Account()
        self.pending = self.n = 0
        self.cierres = deque(maxlen=32)
        self.minimo, self.maximo = 255, 0

    def decidir(self, p, _flags):
        self.account.execute(self.pending, p)
        self.pending = 0
        self.minimo, self.maximo = min(self.minimo,p), max(self.maximo,p)
        self.n += 1
        if self.n == 32:
            if len(self.cierres) == 32:
                u = max(3,(self.maximo-self.minimo)//2)
                cambios = [p-self.cierres[-k] for k in (2,8,32)]
                if not self.account.shares and sum(v >= u for v in cambios) >= 2:
                    self.pending = 127
                elif self.account.shares and sum(v <= -u for v in cambios) >= 2:
                    self.pending = 128 | self.account.shares
            self.cierres.append(p)
            self.n, self.minimo, self.maximo = 0,255,0
        return self.pending
