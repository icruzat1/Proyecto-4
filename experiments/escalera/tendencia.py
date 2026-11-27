"""Extiende el control de posición de Amplitud. Las órdenes solo usan el precio actual e historia."""
from estrategias import AnclaAmplitud, comprar, vender


class AmplitudRecuperacion(AnclaAmplitud):
    def __init__(self,defensa,alza,profunda):
        super().__init__("participar",4)
        self.defensa,self.alza,self.profunda=defensa,alza,profunda
        self.bloques_bajistas=0
        self.caja_inicial_profunda=0
        self.maximo_profundo=0

    def receive(self,p):
        orden=super().receive(p)
        if self.t==0:
            self.bloques_bajistas=self.bloques_bajistas+1 if self.tendencia<0 else 0
            if self.defensa=="cuarto" and self.bloques_bajistas==1:
                self.tope=self.account.shares//4
            elif self.defensa=="salir" and self.bloques_bajistas==2:
                self.tope=0
        return orden

    def crisis(self,p):
        a=self.account
        self.tope=None
        if p<=8:
            if not self.accumulating:
                self.caja_inicial_profunda=a.cash
            self.accumulating,self.exiting=True,False
            self.maximo_profundo=0
            if p<=2:
                piso=0
            elif p<=4:
                piso=self.caja_inicial_profunda//2
            else:
                piso=3*self.caja_inicial_profunda//4
            return comprar(a.cash-piso-a.commission,p)
        if self.accumulating and p>=24:
            self.maximo_profundo=max(self.maximo_profundo,p)
        if self.accumulating and self.maximo_profundo:
            salir=(self.profunda=="reservar" or p<=self.maximo_profundo-max(2,self.maximo_profundo//4))
            if salir:
                self.accumulating,self.exiting=False,True
        if self.exiting:
            if a.shares:
                return vender(a.shares)
            self.exiting=False
        return 0

    def decide(self,p):
        if p<=8 or self.accumulating or self.exiting:
            if self.profunda=="base":
                return super().decide(p)
            return self.crisis(p)
        a=self.account
        if self.tope is not None:
            if a.shares>self.tope:
                return vender(a.shares-self.tope)
            self.tope=None
        if self.tendencia<0 and self.defensa!="base":
            if (self.defensa=="cuarto" or self.bloques_bajistas>=2) and 16*p<self.rapida:
                return 0
        if self.tendencia>0 and self.alza!="base":
            sobre=16*p-self.rapida
            if sobre>=0 and (self.alza=="ruptura" or sobre<=16*self.amplitud):
                return comprar(a.cash-1000-a.commission,p)
        return super().decide(p)


PERFILES={f"ar_{d}_{a}_{p}":(d,a,p)
          for d in ("base","cuarto","salir") for a in ("base","recargar","ruptura")
          for p in ("base","reservar","seguir") if (d,a,p)!=("base","base","base")}
