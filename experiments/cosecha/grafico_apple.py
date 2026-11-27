"""Gráfico de la serie reconstruida y las carteras con las órdenes ya ejecutadas."""
import os
import tempfile
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir())/"p4-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from evaluar_cosecha import ROOT, crear
from evaluacion import conocidas
from amplitud import AnclaAmplitud


def main():
    _,_,precios=next(r for r in conocidas() if r[1]["clave"].startswith("AAPL_20220712_") and r[1]["escala"]=="banda25")
    teal,navy,orange="#087b70","#26445c","#bd611f"
    fig,(superior,inferior)=plt.subplots(2,1,figsize=(9.6,5.0),sharex=True,layout="constrained")
    superior.plot(list(precios),color="#536b74",lw=.8)
    superior.set_ylabel("Precio SPI")
    bots=(("Ancla SW1",crear("SW1"),navy),("Ancla por amplitud",AnclaAmplitud("participar",4),teal))
    for label,b,color in bots:
        valores=[]
        compras,ventas=[],[]
        for i,p in enumerate(precios):
            antes=b.account.shares
            b.receive(p)
            q=b.account.shares
            if q!=antes:
                (compras if q>antes else ventas).append((i,p))
            valores.append(b.account.cash+q*p)
        inferior.plot(valores,lw=1.0,color=color,label=label)
        if label=="Ancla por amplitud":
            for eventos,s,c,n in ((compras,"^",teal,"Compra amplitud"),(ventas,"v",orange,"Venta amplitud")):
                superior.scatter(*zip(*eventos),marker=s,s=42,c=c,zorder=6,label=n)
    for ax in (superior,inferior):
        ax.grid(axis="y",alpha=.20)
        ax.spines[["top","right"]].set_visible(False)
        ax.legend(loc="upper left",ncol=2,frameon=False,fontsize=9)
        ax.set_xlim(-120,20100)
    fmt=FuncFormatter(lambda x,p:f"{x:,.0f}".replace(",","."))
    inferior.yaxis.set_major_formatter(fmt)
    inferior.xaxis.set_major_formatter(fmt)
    inferior.set_xlabel("Tick desde el arranque")
    inferior.set_ylabel("Patrimonio neto")
    fig.savefig(ROOT/"build/cosecha/apple_amplitud.png",dpi=155)
    plt.close(fig)


if __name__=="__main__":
    main()
