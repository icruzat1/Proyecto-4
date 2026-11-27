"""Estima retornos posteriores de estados discretos usando solo los cinco históricos de desarrollo."""
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[2]
TABLAS=ROOT/"evidence/competition/alternativas_52/tablas_aprendidas.json"
PERFILES={
    "tabla512":(512,50), "tabla1024":(1024,80),
    "tabla512_lenta":(512,150), "tabla1024_lenta":(1024,200)
}


def estado(p, anteriores, apertura):
    """Los ocho cierres de bloque son anteriores al precio de decisión."""
    if p<=8:
        return 27
    nivel=0 if 4*p<3*apertura else (2 if 4*p>5*apertura else 1)
    direccion=0 if 32*p<31*anteriores[0] else (2 if 32*p>33*anteriores[0] else 1)
    piso,techo=min(anteriores),max(anteriores)
    posicion=1 if techo==piso else (0 if 3*(p-piso)<techo-piso else (2 if 3*(techo-p)<techo-piso else 1))
    return 9*nivel+3*direccion+posicion


def aprender():
    from evaluacion import conocidas, MERCADOS
    # Cada celda combina primero ventanas y escalas por empresa y luego las empresas por igual.
    acumulado=defaultdict(list)
    fechas=set()
    for _,m,px in conocidas():
        if m["inicio"][:10]<"2022-01-01" or m["fin"][:10]>="2024-01-01" or m["escala"] not in ("banda25","banda50"):
            continue
        fechas.add(m["clave"])
        por_ronda=defaultdict(list)
        for t in range(9*128-1,len(px)-513,128):
            hist=[px[t-i*128] for i in range(8,0,-1)]
            k=estado(px[t],hist,px[0])
            entrada=px[t+1]
            for h in (512,1024):
                if t+h+1>=len(px):
                    continue
                # El primer precio ejecutable es el de la transacción siguiente.
                retorno=(px[t+h+1]-entrada)/entrada
                por_ronda[h,k].append(max(-0.25,min(0.25,retorno)))
        for (h,k),retornos in por_ronda.items():
            # Fracciones de observación reducen el peso de retornos superpuestos y de un único mercado.
            acumulado[h,k,m["mercado"]].append((mean(retornos),min(4.0,len(retornos)*128/h)))
    assert len(fechas)==34
    tablas={}
    for excluido in ("todos",*MERCADOS):
        tablas[excluido]={}
        for h in (512,1024):
            celdas=[]
            for k in range(28):
                empresas=[]
                for emp in MERCADOS:
                    if emp==excluido:
                        continue
                    rs=acumulado[h,k,emp]
                    if rs:
                        n=sum(w for _,w in rs)
                        empresas.append((sum(v*w for v,w in rs)/(n+3),min(1,n/6)))
                peso=sum(w for _,w in empresas)
                promedio=sum(v*w for v,w in empresas)/peso if peso>=2 else 0.
                celdas.append(round(10000*promedio))
            tablas[excluido][str(h)]=celdas
    TABLAS.write_text(json.dumps(dict(unidad="puntos básicos",desarrollo=sorted(fechas),tablas=tablas),
                                ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


class Tabla:
    def __init__(self,nombre,excluir=None):
        from reference import Account
        self.account=Account()
        self.pending=0
        self.horizonte,self.margen=PERFILES[nombre]
        self.tabla=json.loads(TABLAS.read_text())["tablas"][excluir or "todos"][str(self.horizonte)]
        self.t=0
        self.hist=[]
        self.apertura=0
        self.invertir=False

    def receive(self,p):
        self.account.execute(self.pending,p)
        if self.t==0:
            self.apertura=p
        self.t+=1
        if self.t%128==0:
            if len(self.hist)==8:
                v=self.tabla[estado(p,self.hist,self.apertura)]
                if v>=self.margen:
                    self.invertir=True
                elif v<=-self.margen:
                    self.invertir=False
                self.hist.pop(0)
            self.hist.append(p)
        if self.invertir:
            self.pending=127 if self.account.cash>=p+self.account.commission else 0
        else:
            self.pending=191 if self.account.shares else 0
        return self.pending


if __name__=="__main__":
    aprender()
