"""Distancias de Ancla en función del recorrido de bloques ya completos."""
from politicas import AnclaTrader, vender


class AnclaAmplitud(AnclaTrader):
    def __init__(self, modo, distancia):
        super().__init__()
        self.modo, self.distancia = modo, distancia
        self.t = self.maximo = self.anterior = self.rapida = self.lenta = 0
        self.minimo = 256
        self.amplitud = 8
        self.bloques = self.tendencia = 0
        self.tope = None

    def receive(self, p):
        orden = super().receive(p)
        self.maximo = max(self.maximo, p)
        self.minimo = min(self.minimo, p)
        self.t += 1
        if self.t == 256:
            cierre = self.anterior or self.minimo
            recorrido = max(2, max(self.maximo,cierre) - min(self.minimo,cierre))
            self.amplitud = max(2, min(48, (3*self.amplitud+recorrido+2)//4))
            if self.bloques:
                self.rapida = (3*self.rapida+16*p+2)//4
                self.lenta = (15*self.lenta+16*p+8)//16
            else:
                self.rapida = self.lenta = 16*p
            self.bloques += 1
            tendencia = 0
            if self.bloques >= 4:
                diferencia = self.rapida-self.lenta
                if diferencia>=8*self.amplitud:
                    tendencia=1
                elif diferencia<=-8*self.amplitud:
                    tendencia=-1
            if tendencia==-1 and self.tendencia!=-1 and self.modo!="normal":
                self.tope=self.account.shares//2
            if tendencia!=-1:
                self.tope=None
            self.tendencia=tendencia
            self.t=self.maximo=0
            self.minimo=256
            self.anterior=p
        return orden

    def decide(self,p):
        if p<=8 or self.accumulating or self.exiting:
            self.tope=None
            return super().decide(p)
        q=self.account.shares
        if self.tope is not None:
            if q>self.tope:
                return vender(q-self.tope)
            self.tope=None
        v=self.amplitud
        deriva=max(-3*v,min(3*v,self.anchor-self.opening))
        senal=2*(p-self.anchor)+deriva
        tendencia=self.tendencia if self.modo!="normal" else 0
        acompanar=self.modo=="participar" and tendencia==1
        rebote=acompanar and self.rapida<=16*p<=self.rapida+16*v
        if senal<=-max(2,v//2) or (not q and rebote):
            caja=7000 if tendencia<0 else (1000 if acompanar else 3000)
            cantidad=min(63,max(0,self.account.cash-caja-self.account.commission)//p)
            return 64+cantidad if cantidad else 0
        if senal>=max(6,self.distancia*v) and not acompanar:
            return vender(q)
        return 0


NOMBRES = {f"amplitud_{m}_{d}":(m,d) for m in ("normal","prudente","participar") for d in (2,4)}
