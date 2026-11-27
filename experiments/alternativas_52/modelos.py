"""Políticas causales con órdenes ejecutadas al siguiente precio recibido."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"strategy"))
from ancla import AnclaTrader
from reference import Account
from aprendizaje import PERFILES, Tabla

FAMILIAS = {
    "inventario": ("inventario256", "inventario192", "inventario128", "inventario_apertura"),
    "lotes": ("lotes16", "lotes32", "lotes64"),
    "canal": ("canal4", "canal8", "canal16"),
    "continuo": ("continuo256", "continuo192", "continuo_apertura"),
    "reserva": ("reserva_rapida", "reserva_media", "reserva_profunda"),
    "tabla": tuple(PERFILES),
    "giro": ("giro8", "giro16", "giro32", "giro16_descuento", "giro16_reserva", "giro_asimetrico"),
    "expertos": ("expertos1024", "expertos4096", "expertos4096_caja"),
    "rango": ("rango16", "rango64", "rango256", "rango16_coste", "rango64_coste", "rango256_coste"),
}


class Cartera:
    def __init__(self):
        self.account = Account()
        self.pending = 0

    def receive(self, precio):
        if not 1 <= precio <= 255:
            raise ValueError(precio)
        self.account.execute(self.pending, precio)
        self.pending = self.decidir(precio)
        return self.pending


class Inventario(Cartera):
    """La fracción objetivo baja en octavos al subir el precio dentro de una banda."""
    def __init__(self, ancho):
        super().__init__()
        self.ancho = ancho
        self.apertura = 0

    def decidir(self, p):
        if not self.apertura:
            self.apertura = p
            self.centro = 128 if self.ancho else p
            self.amplitud = self.ancho or p
        w = self.amplitud
        k = min(8,max(0,(8*(self.centro-p)+4*w+w//2)//w))
        invertido = self.account.shares*p
        total = self.account.cash+invertido
        diferencia = k*total-8*invertido
        # Banda muerta del 6,25 % de la cartera, para evitar pequeñas correcciones.
        if 2*abs(diferencia) < total:
            return 0
        q = min(63,abs(diferencia)//(8*p))
        if diferencia > 0:
            q = min(q,max(0,self.account.cash-self.account.commission)//p)
            return 64+q if q else 0
        return 128+q if q else 0


class Lotes(Cartera):
    """Tres lotes reservan caja para descuentos de distinta profundidad y venden por separado."""
    def __init__(self, divisor):
        super().__init__()
        self.divisores = (divisor,divisor//2,divisor//4)
        self.maximos = [0]*3
        self.entradas = [0]*3
        self.acciones = [0]*3
        self.indice_previo = 0

    def receive(self, p):
        antes = self.account.shares
        self.account.execute(self.pending,p)
        cambio = self.account.shares-antes
        i = self.indice_previo
        self.acciones[i] += cambio
        if cambio > 0:
            self.entradas[i] = p
        if cambio < 0 and not self.acciones[i]:
            self.maximos[i] = p
        self.pending = self.decidir(p)
        return self.pending

    def decidir(self, p):
        venta = compra = None
        libres = 0
        for i, d in enumerate(self.divisores):
            if self.acciones[i]:
                if venta is None and (p-self.entradas[i])*d >= self.entradas[i] and p-self.entradas[i]>=2:
                    venta=i
            else:
                libres+=1
                self.maximos[i] = max(p,self.maximos[i])
                if compra is None and (self.maximos[i]-p)*d >= self.maximos[i] and self.maximos[i]-p>=2:
                    compra=i
        if venta is not None:
            self.indice_previo=venta
            return 128+self.acciones[venta]
        if compra is not None:
            q = min(63,max(0,self.account.cash//libres-self.account.commission)//p)
            if q:
                self.indice_previo=compra
                return 64+q
        return 0


class Continuo(Cartera):
    """Ajusta una fracción continua de capital, con una banda entre dos operaciones."""
    def __init__(self, ancho):
        super().__init__()
        self.ancho = ancho
        self.apertura = None

    def decidir(self,p):
        if self.apertura is None:
            self.apertura=p
            self.w=self.ancho or p
            self.techo=(128 if self.ancho else p)+self.w//2
        invertido = self.account.shares*p
        total = self.account.cash+invertido
        objetivo = min(self.w,max(0,self.techo-p))
        diferencia = objetivo*total-self.w*invertido
        if 16*abs(diferencia) < self.w*total:
            return 0
        q=min(63,abs(diferencia)//(self.w*p))
        if diferencia>0:
            q=min(q,max(0,self.account.cash-self.account.commission)//p)
            return 64+q if q else 0
        return 128+q if q else 0


class Reserva(Cartera):
    """Dos lotes cíclicos y una reserva profunda. Cada lote puede llenarse en varios ticks."""
    def __init__(self,nombre):
        super().__init__()
        # Descuento y ganancia objetivo en dieciseisavos. La última entrada espera un rebote.
        self.desc,self.gan = {
            "reserva_rapida": ((1,2,8),(1,2,8)),
            "reserva_media": ((1,4,8),(1,3,12)),
            "reserva_profunda": ((1,4,12),(1,4,16)),
        }[nombre]
        self.peso=(1,1,2)
        self.maximos=[0,0,0]
        self.acciones=[0,0,0]
        self.coste=[0,0,0]
        self.fondo=0
        self.indice=0
        self.comprando=self.vendiendo=None
        self.minimo=None

    def receive(self,p):
        a=self.account
        antes=a.shares
        a.execute(self.pending,p)
        cambio=a.shares-antes
        i=self.indice
        self.acciones[i]+=cambio
        if cambio>0:
            self.coste[i]+=p*cambio
        if cambio<0 and not self.acciones[i]:
            self.maximos[i],self.coste[i]=p,0
            self.vendiendo=None
            if i==2:
                self.minimo=None
        self.pending=self.decidir(p)
        return self.pending

    def decidir(self,p):
        for i in range(3):
            if not self.acciones[i]:
                self.maximos[i]=max(p,self.maximos[i])
        if self.vendiendo is None:
            for i,q in enumerate(self.acciones):
                if q and 16*p*q >= (16+self.gan[i])*self.coste[i]:
                    self.vendiendo=i
                    self.comprando=None
                    break
        if self.vendiendo is not None:
            self.indice=self.vendiendo
            return 128+min(63,self.acciones[self.indice])
        if self.comprando is None:
            libres=sum(w for w,q in zip(self.peso,self.acciones) if not q)
            for i,q in enumerate(self.acciones):
                if q:
                    continue
                cae=16*(self.maximos[i]-p) >= self.desc[i]*self.maximos[i]
                if i==2:
                    if cae and self.minimo is None:
                        self.minimo=p
                    if self.minimo is not None:
                        self.minimo=min(self.minimo,p)
                    listo=self.minimo is not None and p>self.minimo and 16*(p-self.minimo)>=self.minimo
                else:
                    listo=cae
                if listo:
                    presupuesto=self.account.cash*self.peso[i]//libres
                    if presupuesto>=p+self.account.commission:
                        self.fondo=self.account.cash-presupuesto
                        self.comprando=i
                        break
        if self.comprando is not None:
            disponible=max(0,self.account.cash-self.fondo-self.account.commission)
            q=min(63,disponible//p)
            if q:
                self.indice=self.comprando
                return 64+q
            self.comprando=None
        return 0


class Canal(Cartera):
    """Ruptura de máximos y salida en mínimos de bloques completamente cerrados."""
    def __init__(self, ventana):
        super().__init__()
        self.ventana=ventana
        self.maximos, self.minimos = [], []
        self.ticks=0
        self.maximo=0
        self.minimo=256
        self.techo=256
        self.piso=0
        self.comprado=False

    def decidir(self,p):
        if p >= self.techo+2:
            self.comprado=True
        elif p <= self.piso-2:
            self.comprado=False
        self.ticks += 1
        self.maximo=max(self.maximo,p)
        self.minimo=min(self.minimo,p)
        if self.ticks==256:
            self.maximos=(self.maximos+[self.maximo])[-self.ventana:]
            self.minimos=(self.minimos+[self.minimo])[-(self.ventana//2):]
            if len(self.maximos)==self.ventana:
                self.techo=max(self.maximos)
                self.piso=min(self.minimos)
            self.ticks,self.maximo,self.minimo=0,0,256
        if self.comprado:
            q=min(63,max(0,self.account.cash-self.account.commission)//p)
            return 64+q if q else 0
        q=min(63,self.account.shares)
        return 128+q if q else 0


class AnclaPorcentual(AnclaTrader):
    """Control del ajuste de umbrales planteado por las tres fotos de la maestra."""
    def decide(self,p):
        orden = super().decide(p)
        if p<=8 or self.exiting or self.accumulating:
            return orden
        apertura=self.opening
        deriva=min(24*apertura,max(-24*apertura,128*(self.anchor-apertura)))
        distancia=256*(p-self.anchor)+deriva
        if distancia<=-4*apertura:
            q=min(63,max(0,self.account.cash-self.account.commission-3000)//p)
            return 64+q if q else 0
        if distancia>=32*apertura and self.account.shares:
            return 128+min(63,self.account.shares)
        return 0


class Rango(Cartera):
    """Compra cerca del mínimo de cuatro bloques cerrados y sale cerca de su máximo."""
    def __init__(self,bloque,coste):
        super().__init__()
        self.bloque,self.filtrar_coste=bloque,coste
        self.t=0
        self.maximos,self.minimos=[],[]
        self.alto,self.bajo=0,256
        self.techo=self.suelo=0
        self.invertir=False
        self.entrada=0

    def receive(self,p):
        antes=self.account.shares
        self.account.execute(self.pending,p)
        if not antes and self.account.shares:
            self.entrada=p
        self.pending=self.decidir(p)
        return self.pending

    def decidir(self,p):
        rango=self.techo-self.suelo
        if rango>=4:
            if 4*(p-self.suelo)<=rango:
                self.invertir=True
            elif 4*(self.techo-p)<=rango:
                if not self.filtrar_coste or not self.account.shares or p>=self.entrada+2 or p+2*rango<self.entrada:
                    self.invertir=False
        self.alto=max(self.alto,p)
        self.bajo=min(self.bajo,p)
        self.t+=1
        if self.t==self.bloque:
            self.maximos=(self.maximos+[self.alto])[-4:]
            self.minimos=(self.minimos+[self.bajo])[-4:]
            if len(self.minimos)==4:
                self.techo,self.suelo=max(self.maximos),min(self.minimos)
            self.alto,self.bajo,self.t=0,256,0
        if self.invertir:
            q=min(63,max(0,self.account.cash-self.account.commission)//p)
            return 64+q if q else 0
        q=min(63,self.account.shares)
        return 128+q if q else 0


class Giro(Cartera):
    """Compra cuando el precio recupera parte de la caída y sigue el máximo hasta el retroceso."""
    def __init__(self,nombre):
        super().__init__()
        self.entrada,self.salida,self.descuento,self.reserva = {
            "giro8": (8,8,0,0), "giro16": (16,16,0,0), "giro32": (32,32,0,0),
            "giro16_descuento": (16,16,8,0), "giro16_reserva": (16,16,8,2),
            "giro_asimetrico": (16,8,8,0)
        }[nombre]
        self.alto=0
        self.bajo=256
        self.invertir=False
        self.habilitado=not self.descuento

    def decidir(self,p):
        self.alto=max(self.alto,p)
        self.bajo=min(self.bajo,p)
        if self.invertir:
            if self.salida*(self.alto-p)>=self.alto and self.alto-p>=2:
                self.invertir=False
                self.bajo=p
                self.habilitado=not self.descuento
        else:
            if self.descuento and self.descuento*(self.alto-p)>=self.alto:
                if not self.habilitado:
                    self.bajo=p
                self.habilitado=True
            if self.habilitado and self.entrada*(p-self.bajo)>=self.bajo and p-self.bajo>=2:
                self.invertir=True
                self.alto=p
        if self.invertir:
            caja_reserva=2500 if self.reserva and p>16 else 0
            return 127 if self.account.cash>=p+self.account.commission+caja_reserva else 0
        return 191 if self.account.shares else 0


class Expertos(Cartera):
    """Tres carteras simuladas compiten por rentabilidad móvil con costes incluidos."""
    def __init__(self,nombre):
        super().__init__()
        self.horizonte=4 if nombre=="expertos1024" else 16
        self.con_caja=nombre.endswith("_caja")
        self.expertos=(AnclaTrader(), Canal(4), Giro("giro16_descuento"))
        self.historial=[]
        self.activo=0
        self.t=0

    def decidir(self,p):
        for experto in self.expertos:
            experto.receive(p)
        self.t+=1
        if self.t%256==0:
            valores=[e.account.cash+e.account.shares*p for e in self.expertos]+[10000]
            if len(self.historial)==self.horizonte:
                anteriores=self.historial.pop(0)
                top=self.activo
                for i in range(4 if self.con_caja else 3):
                    if valores[i]*anteriores[top] > valores[top]*anteriores[i]:
                        top=i
                if 100*valores[top]*anteriores[self.activo] > 102*valores[self.activo]*anteriores[top]:
                    self.activo=top
            self.historial.append(valores)
        if self.activo==3:
            return 191 if self.account.shares else 0
        espejo=self.expertos[self.activo].account
        valor=espejo.cash+espejo.shares*p
        propio=self.account.cash+self.account.shares*p
        # Ajusta la exposición solo si la diferencia vale al menos 1/16 del patrimonio.
        dif=espejo.shares*propio-self.account.shares*valor
        if 16*abs(dif)*p < valor*propio:
            return 0
        q=min(63,abs(dif)//valor)
        if dif>0:
            q=min(q,max(0,self.account.cash-self.account.commission)//p)
        return ((64 if dif>0 else 128)+q) if q else 0


def fabricar(nombre, excluir=None):
    if nombre in PERFILES:
        return Tabla(nombre,excluir)
    if nombre=="SW1":
        return AnclaTrader()
    if nombre=="ancla_pct":
        return AnclaPorcentual()
    if nombre in FAMILIAS["inventario"]:
        return Inventario(0 if nombre=="inventario_apertura" else int(nombre[10:]))
    if nombre in FAMILIAS["lotes"]:
        return Lotes(int(nombre[5:]))
    if nombre in FAMILIAS["canal"]:
        return Canal(int(nombre[5:]))
    if nombre in FAMILIAS["continuo"]:
        return Continuo(0 if nombre=="continuo_apertura" else int(nombre[8:]))
    if nombre in FAMILIAS["reserva"]:
        return Reserva(nombre)
    if nombre in FAMILIAS["rango"]:
        return Rango(int(nombre[5:].split("_")[0]), nombre.endswith("_coste"))
    if nombre in FAMILIAS["giro"]:
        return Giro(nombre)
    if nombre in FAMILIAS["expertos"]:
        return Expertos(nombre)
    raise ValueError(nombre)
