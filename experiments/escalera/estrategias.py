"""Tres políticas de contado con información disponible hasta el último byte SPI recibido."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"experiments/cosecha"))
from amplitud import AnclaAmplitud
from politicas import crear
from reference import Account

CONTROLES=("SW1","amplitud","reserva_profunda","rango256_coste")


def comprar(caja,p):
    q=min(63,max(0,caja)//p)
    return 64+q if q else 0


def vender(q):
    return 128+min(63,q) if q else 0


class Objetivo:
    """Una sola cartera; cada cambio de señal fija un número deseado de acciones."""
    def __init__(self):
        self.account=Account()
        self.pending=0
        self.exposicion=self.objetivo=0

    def asignar(self,octavos,p):
        a=self.account
        if octavos!=self.exposicion:
            self.exposicion=octavos
            self.objetivo=(a.cash+a.shares*p)*octavos//(8*p)
        if a.shares>self.objetivo:
            return vender(a.shares-self.objetivo)
        if a.shares<self.objetivo:
            q=min(self.objetivo-a.shares,63,max(0,a.cash-a.commission)//p)
            return 64+q if q else 0
        return 0


class Percentiles(Objetivo):
    """Usa 16 cierres muestreados. Las colas y la tendencia cambian solo al cerrar una muestra."""
    def __init__(self,paso,modo,colas):
        super().__init__()
        self.paso,self.modo,self.colas=paso,modo,colas
        self.hist=[]
        self.t=self.bajo=self.alto=self.tendencia=0
        self.armado=self.salida=self.entrada=0
        self.activo=False
        self.exposicion_entrada=0

    def receive(self,p):
        a=self.account
        q=a.shares
        a.execute(self.pending,p)
        if not q and a.shares:
            self.entrada=p
        if not a.shares:
            self.entrada=0
        ancho=self.alto-self.bajo
        if ancho>=3:
            recorrido=max(2,ancho//4)
            if not self.activo:
                if p<=self.bajo:
                    self.armado=min(self.armado or p,p)
                if self.armado and (self.modo=="directo" or p>=self.armado+recorrido):
                    self.activo=True
                    self.exposicion_entrada=4 if self.modo=="prudente" and self.tendencia<0 else 8
                    self.armado=self.salida=0
            else:
                if p>=self.alto:
                    self.salida=max(self.salida,p)
                ganancia=not self.entrada or p>=self.entrada+2
                agotado=self.entrada and p+max(8,2*ancho)<self.entrada
                reverso=self.salida and p<=self.salida-recorrido
                if agotado or (ganancia and (p>=self.alto if self.modo=="directo" else reverso)):
                    self.activo=False
                    self.armado=self.salida=0
        self.pending=self.asignar(self.exposicion_entrada if self.activo else 0,p)
        self.t+=1
        if self.t==self.paso:
            self.t=0
            if len(self.hist)==16:
                self.hist.pop(0)
            self.hist.append(p)
            if len(self.hist)==16:
                orden=sorted(self.hist)
                self.bajo,self.alto=orden[self.colas],orden[15-self.colas]
                dif=sum(self.hist[-4:])-sum(self.hist[:4])
                self.tendencia=-1 if dif<0 else 1
        return self.pending


class Pivotes(Objetivo):
    """Tres tamaños de cambio direccional. Los tramos de continuación se miden desde la confirmación."""
    def __init__(self,base,modo,perfil):
        super().__init__()
        self.base,self.modo,self.perfil=base,modo,perfil
        self.umbral=[]
        self.extremo=[0]*3
        self.sentido=[0]*3
        self.confirmacion=[0]*3
        self.voto=[0]*3
        self.previo=0

    def receive(self,p):
        if not self.pending and p==self.previo:
            return 0
        self.previo=p
        self.account.execute(self.pending,p)
        if not self.umbral:
            self.umbral=[max(2,p*d//128) for d in (self.base,2*self.base,4*self.base)]
            self.extremo=[p]*3
            self.confirmacion=[p]*3
        for i,d in enumerate(self.umbral):
            s,x=self.sentido[i],self.extremo[i]
            if not s:
                if abs(p-x)>=d:
                    s=1 if p>x else -1
                    self.confirmacion[i]=x=p
            elif s>0:
                x=max(x,p)
                if p<=x-d:
                    s=-1
                    self.confirmacion[i]=x=p
            else:
                x=min(x,p)
                if p>=x+d:
                    s=1
                    self.confirmacion[i]=x=p
            self.sentido[i],self.extremo[i]=s,x
            tendencia=self.modo=="tendencia" or (self.modo=="mixto" and i==2)
            if tendencia:
                self.voto[i]=int(s>0)
            elif s and s*(p-self.confirmacion[i])>=d:
                self.voto[i]=int(s<0)
        votos=sum(self.voto)
        escala=(0,2,5,8) if self.perfil=="gradual" else (0,0,6,8)
        self.pending=self.asignar(escala[votos],p)
        return self.pending


# Niveles de compra y objetivo de recuperación en dieciseisavos del precio.
NIVELES={"cerca":((16,15,13,9),(1,2,3,6)), "profunda":((16,14,10,5),(2,3,5,8)),
         "abajo":((15,13,9,4),(1,2,4,8))}
CAJAS={"igual":(2500,2500,2500,2500),"frente":(4000,3000,2000,1000),
       "fondo":(1500,2000,2500,4000)}


class Escalera:
    """Cuatro tramos con caja y acciones propias que comparten una sola orden SPI."""
    def __init__(self,niveles,perfil,referencia,giro):
        self.niveles,self.objetivos=NIVELES[niveles]
        self.referencia,self.giro=referencia,giro
        self.caja=list(CAJAS[perfil])
        self.acciones=[0]*4
        self.modo=[0]*4  # espera, mínimo marcado, comprando, invertido, liquidando
        self.minimo=[256]*4
        self.maximo=[0]*4
        self.entrada=[0]*4
        self.account=Account()
        self.pending=self.indice=self.techo=self.anterior=0

    def receive(self,p):
        if not self.pending and p==self.anterior:
            return 0
        self.anterior=p
        a=self.account
        if self.pending:
            caja,q=a.cash,a.shares
            a.execute(self.pending,p)
            i=self.indice
            if q!=a.shares:
                if not self.acciones[i]:
                    self.entrada[i]=p
                self.caja[i]+=a.cash-caja
                self.acciones[i]+=a.shares-q
                if not self.acciones[i]:
                    self.modo[i]=self.maximo[i]=self.entrada[i]=0
                    self.minimo[i]=256
        if not self.techo or self.referencia=="maximo":
            self.techo=max(self.techo,p)
        compra=venta=None
        for i in range(4):
            m=self.modo[i]
            if m==0 and 16*p<=self.niveles[i]*self.techo:
                m=1
            if m==1:
                self.minimo[i]=min(self.minimo[i],p)
                if self.giro=="directo" or p>=self.minimo[i]+max(2,self.minimo[i]//32):
                    m=2
            if m==2:
                if min(a.cash,self.caja[i])>=p+a.commission:
                    compra=i
                elif self.acciones[i]:
                    m=3
            if self.acciones[i] and m!=4:
                if 16*p >= (16+self.objetivos[i])*self.entrada[i]:
                    self.maximo[i]=max(self.maximo[i],p)
                if self.maximo[i] and (self.giro!="seguir" or p<=self.maximo[i]-max(2,self.entrada[i]//32)):
                    m=4
            if m==4:
                venta=i
            self.modo[i]=m
        self.pending=0
        if venta is not None:
            self.indice=venta
            self.pending=vender(self.acciones[venta])
        elif compra is not None:
            self.indice=compra
            self.pending=comprar(min(self.caja[compra],a.cash)-a.commission,p)
        return self.pending


FAMILIAS={
 "escalera":{f"es_{n}_{w}_{r}_{g}":(Escalera,(n,w,r,g))
             for n in NIVELES for w in CAJAS for r in ("apertura","maximo")
             for g in ("directo","rebote","seguir")},
 "percentil":{f"pc_{paso}_{modo}_{q}":(Percentiles,(paso,modo,q))
             for paso in (32,128,512) for modo in ("directo","rebote","prudente") for q in (1,4)},
 "pivote":{f"pv_{tam}_{m}_{w}":(Pivotes,(tam,m,w)) for tam in (3,6,12)
           for m in ("exceso","tendencia","mixto") for w in ("gradual","acuerdo")}}
MODELOS={n:v for f in FAMILIAS.values() for n,v in f.items()}


def fabricar(nombre):
    if nombre=="amplitud":
        return AnclaAmplitud("participar",4)
    if nombre in CONTROLES:
        return crear(nombre)
    c,params=MODELOS[nombre]
    return c(*params)
