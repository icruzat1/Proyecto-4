"""Cartera virtual causal con comisión; el esclavo emite únicamente las órdenes de la cartera real."""
from estrategias import Objetivo, fabricar
from tendencia import AmplitudRecuperacion
from politicas import AnclaTrader
from reference import Account


class ReservaSW1(AmplitudRecuperacion):
    def __init__(self):
        super().__init__("base","base","reservar")

    def decide(self,p):
        if p<=8 or self.accumulating or self.exiting:
            return self.crisis(p)
        return AnclaTrader.decide(self,p)


def motor(nombre):
    if nombre=="reservasw":
        return ReservaSW1()
    if nombre=="reservaamp":
        return AmplitudRecuperacion("base","base","reservar")
    if nombre=="recarga":
        return AmplitudRecuperacion("base","ruptura","reservar")
    return fabricar(nombre)


class Confirmacion(Objetivo):
    def __init__(self,base,modo,delta,espera):
        super().__init__()
        self.virtual=motor(base)
        self.modo,self.delta,self.espera=modo,delta,espera
        self.activo=modo=="siempre"
        self.maximo=self.minimo=10000
        self.descuento=False

    def receive(self,p):
        self.account.execute(self.pending,p)
        senal=self.virtual.receive(p)
        v=self.virtual.account
        w=v.cash+v.shares*p
        if self.modo!="siempre":
            self.maximo=max(self.maximo,w)
            self.minimo=min(self.minimo,w)
            if not self.activo:
                if not self.descuento and self.maximo-w>=2*self.delta:
                    self.descuento=True
                    self.minimo=w
                elegible=(self.modo=="giro" or
                          (self.modo=="avance" and w>=10000+self.delta) or
                          (self.modo=="rebaja" and self.descuento))
                if elegible and w-self.minimo>=self.delta:
                    self.activo=True
                    self.maximo=w
            elif self.maximo-w>=2*self.delta:
                self.activo=False
                self.descuento=False
                self.maximo=self.minimo=w
        # La orden propuesta y el precio actual son observables. La ejecución
        # real del siguiente tick se registra siempre con su precio efectivo.
        q=v.shares
        if senal>>6==1:
            q+=min(senal&63,max(0,v.cash-v.commission)//p)
        elif senal>>6==2:
            q-=min(senal&63,q)
        cuarto=min(4,(8*q*p+w)//(2*w)) if w else 0
        octavos=2*cuarto if self.activo else (cuarto if self.espera else 0)
        self.pending=self.asignar(octavos,p)
        return self.pending


BASES=("SW1","amplitud","reservaamp")
PERFILES={f"cf_{b}_{m}_{d}_{w}":(b,m,d,w) for b in BASES for m in ("giro","avance","rebaja")
          for d in (400,800) for w in (0,1)}
SIEMPRE={f"cf_{b}_siempre":(b,"siempre",0,0) for b in BASES}


def construir(n):
    if n in PERFILES or n in SIEMPRE:
        return Confirmacion(*(PERFILES[n] if n in PERFILES else SIEMPRE[n]))
    return motor(n)
