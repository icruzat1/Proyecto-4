"""Reglas causales. Todos los filtros operan sobre la única cuenta que realmente ejecuta órdenes."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/alternativas_52"))
from modelos import AnclaTrader, Cartera, fabricar

CONTROLES = ("SW1", "rango256_coste", "reserva_profunda")

# Activación, mínimo que se intenta conservar y fracción de la ganancia máxima
# admitida como retroceso (divisor 0 indica toma directa).
PERFILES = {
    "cobrar15": (15800, 15640, 0),
    "cobrar23": (23300, 23030, 0),
    "pico12_mitad": (12000, 10100, 2),
    "pico12_cuarto": (12000, 10100, 4),
    "pico14_mitad": (14000, 11000, 2),
    "pico16_mitad": (16000, 15640, 2),
    "pico16_cuarto": (16000, 15640, 4),
}
RESERVAS = {
    "suave": (3000, 6000, 10000, 15640, 23030),
    "media": (6000, 9000, 12500, 15640, 23030),
    "fuerte": (9000, 11000, 15640, 15640, 23030),
}
UMBRALES = (12000, 14000, 16000, 18500, 23500)


def vender(q):
    return 128 + min(63, q) if q else 0


class Control:
    def __init__(self, nombre, perfil):
        self.base = fabricar(nombre)
        self.account = self.base.account
        self.pending = 0
        self.perfil = perfil
        self.pico = 10000
        self.cerrado = False
        self.nivel = self.reserva = 0

    def receive(self, precio):
        orden = self.base.receive(precio)
        a = self.account
        patrimonio = a.cash + a.shares * precio
        self.pico = max(self.pico, patrimonio)
        if self.perfil in RESERVAS:
            while self.nivel < len(UMBRALES) and self.pico >= UMBRALES[self.nivel]:
                self.reserva = RESERVAS[self.perfil][self.nivel]
                self.nivel += 1
            if a.cash < self.reserva:
                cantidad = (self.reserva - a.cash + a.commission + precio - 1) // precio
                orden = vender(min(cantidad, a.shares))
            elif self.reserva and orden >> 6 == 1:
                cantidad = min(orden & 63, max(0, a.cash - self.reserva - a.commission) // precio)
                orden = 64 + cantidad if cantidad else 0
        else:
            activacion, piso, divisor = PERFILES[self.perfil]
            if self.pico >= activacion:
                umbral = self.pico
                if divisor:
                    umbral = max(piso, self.pico - (self.pico - 10000) // divisor)
                    if self.pico >= 16000:
                        umbral = max(umbral, 15640)
                    if self.pico >= 23500:
                        umbral = max(umbral, 23030)
                if patrimonio <= umbral:
                    self.cerrado = True
            if self.cerrado:
                orden = vender(a.shares)
        self.pending = self.base.pending = orden
        return orden


class Retencion(AnclaTrader):
    def __init__(self, fraccion, divisor):
        super().__init__()
        self.fraccion, self.divisor = fraccion, divisor
        self.origen = self.maximo = self.restantes = 0
        self.liquidando = False

    def decide(self, p):
        original = super().decide(p)
        acciones = self.account.shares
        if p <= 8 or self.accumulating or self.exiting or not acciones:
            self.origen = self.maximo = 0
            self.liquidando = False
            return original
        if not self.origen:
            if original >> 6 != 2:
                return original
            self.origen = self.maximo = p
            self.restantes = acciones if self.fraccion == 1 else (acciones + 1) // 2
        self.maximo = max(self.maximo, p)
        tolerancia = max(2, self.origen // self.divisor, (self.maximo-self.origen)//2)
        if p <= self.maximo - tolerancia:
            self.liquidando = True
        return vender(acciones if self.liquidando else max(0, acciones-self.restantes))


class Oscilador(Cartera):
    def __init__(self, periodo, descuento, objetivo, seguir):
        super().__init__()
        self.periodo, self.descuento = periodo, descuento
        self.objetivo, self.seguir = objetivo, seguir
        self.referencia = self.error = self.entrada = self.maximo = 0
        self.modo = 0

    def decidir(self, p):
        a = self.account
        if not self.referencia:
            self.referencia = p
        if self.modo == 2 and not a.shares:
            self.modo = self.entrada = 0
        if self.modo == 0 and p <= self.referencia-self.descuento:
            self.modo = 1
        if self.modo == 1 and a.shares:
            if not self.entrada:
                self.entrada = self.maximo = p
            self.maximo = max(self.maximo, p)
            recuperado = self.maximo >= self.entrada+self.objetivo
            if (recuperado and (not self.seguir or p <= self.maximo-max(1, self.objetivo//2))
                    or p <= self.entrada-max(12, 4*self.objetivo)):
                self.modo = 2
        self.error += p-self.referencia
        if self.error >= self.periodo:
            self.referencia += 1
            self.error -= self.periodo
        elif self.error <= -self.periodo:
            self.referencia -= 1
            self.error += self.periodo
        if self.modo == 1:
            q = min(63, max(0, a.cash-a.commission)//p)
            return q+64 if q else 0
        return vender(a.shares) if self.modo == 2 else 0


BASES = {"ancla": "SW1", "rango": "rango256_coste"}
FAMILIAS = {
    "retroceso": {base+"_"+p: (Control, (modelo, p)) for base,modelo in BASES.items() for p in PERFILES},
    "reserva": {base+"_reserva_"+p: (Control, (modelo, p)) for base,modelo in BASES.items() for p in RESERVAS},
    "retencion": {"retener_%d_%d"%(q,d): (Retencion, (q,d)) for q in (1,2) for d in (8,16,32)},
    "oscilador": {"osc_%d_%d_%d_%d"%(h,d,g,s): (Oscilador,(h,d,g,s))
                  for h in (64,256) for d,g in ((2,4),(4,8),(8,16)) for s in (0,1)},
}
MODELOS = {k:v for familia in FAMILIAS.values() for k,v in familia.items()}


def crear(nombre):
    if nombre in CONTROLES:
        return fabricar(nombre)
    clase, parametros = MODELOS[nombre]
    return clase(*parametros)
