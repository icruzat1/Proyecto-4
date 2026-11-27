"""Descompone la decisión de seis señales en compra adicional y aplazamiento de ventas."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"experiments/ancla_seguimiento"))
from seguimiento import AnclaTrader, SeisSenales
from nuevas import entradas_nuevas
from sintesis import entradas
from datos import escribir_csv, leer

OUT = ROOT/"evidence/competition/ancla_defensa"


class Separada(AnclaTrader):
    def __init__(self, compra, retencion):
        super().__init__()
        self.ind = SeisSenales()
        self.compra = compra
        self.retencion = retencion

    def decide(self, p):
        base = super().decide(p)
        cambio = self.ind.actualizar(p)
        if self.ind.modo != 1 or p<=8 or self.accumulating or self.exiting:
            return base
        if cambio and self.compra:
            q=min(63,max(0,self.account.cash-3000-self.account.commission)//p)
            return (64 | q) if q else 0
        return 0 if self.retencion and base >> 6 == 2 else base


def simular(bot, precios):
    cuenta = bot.account
    pico = 10000
    caida = 0
    for p in precios:
        bot.receive(p)
        equidad = cuenta.cash+p*cuenta.shares
        pico = max(pico,equidad)
        caida = max(caida,(pico-equidad)/pico)
    q, caja = divmod(10000-cuenta.commission, precios[0])
    return dict(patrimonio=equidad,ordenes=cuenta.orders,comisiones=cuenta.orders*cuenta.commission,
                comprar_mantener=caja+q*precios[-1],
                caida_pct=round(100*caida,2))


def conocidas():
    for m,raw in entradas():
        yield ("anterior" if m["inicio"][:4] < "2024" else "posterior"),m,raw
    for m,raw in entradas_nuevas():
        yield "adicional",m,raw


def main():
    prev=OUT.parent/"ancla_seguimiento"
    datos={}
    for arch in ("desarrollo","posterior","adicional"):
        for r in leer(prev/("rondas_"+arch+".csv")):
            if r["regla"] in ("SW1","seis_alza"):
                datos[r["clave"],r["escala"],r["regla"]]=int(r["patrimonio"])
    res=[]
    for grupo,m,raw in conocidas():
        if m["escala"]!="banda25":
            continue
        simple=datos[m["clave"],m["escala"],"SW1"]
        plena=datos[m["clave"],m["escala"],"seis_alza"]
        comprar=simular(Separada(True,False), raw)["patrimonio"]
        seguir=simular(Separada(False,True),raw)["patrimonio"]
        aporte_compra=((comprar-simple)+(plena-seguir))/2
        aporte_venta=((seguir-simple)+(plena-comprar))/2
        assert aporte_compra+aporte_venta == plena-simple
        res.append(dict(grupo=grupo,mercado=m["mercado"],clave=m["clave"],sw1=simple,solo_compra=comprar,
                        solo_retencion=seguir,seis_alza=plena,aporte_compra=aporte_compra,aporte_venta=aporte_venta))
    escribir_csv(OUT/"atribucion.csv",res)
    for r in res:
        if r["grupo"]=="posterior" and r["sw1"]>=10000>r["seis_alza"]:
            print(r["clave"],r["sw1"],r["seis_alza"],r["aporte_compra"],r["aporte_venta"])


if __name__=="__main__":
    main()
