"""Grafica la reconstrucción simulada de Apple de julio de 2022 con ticks del protocolo."""
from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
def main():
    evidencia=ROOT/"evidence/competition/alternativas_52"
    with (evidencia/"apple_trayectorias.csv").open() as f:
        rows=[r for r in csv.DictReader(f) if r["estrategia"]=="SW1"]
    p=np.array([int(r["precio"]) for r in rows])
    q=np.array([int(r["acciones"]) for r in rows])
    patrimonio=np.array([int(r["patrimonio"]) for r in rows])
    ticks=np.arange(len(p))
    cantidad,efectivo=divmod(9995,p[0])
    mantener=efectivo+cantidad*p
    fig,(a,b)=plt.subplots(2,1,sharex=True,figsize=(7.4,4.05),gridspec_kw={"hspace":0.32})
    fig.subplots_adjust(left=.12,right=.954,bottom=.15,top=.93)
    gris="#536B74"
    for ax in (a,b):
        ax.grid(axis="y",color="#DDE5E7",linewidth=.65)
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color("#D1DDDF")
        ax.tick_params(labelsize=8.2,colors=gris,length=3)
        ax.set_xlim(0,len(p)-1)
        ax.set_axisbelow(True)
    # Cada franja corresponde a acciones efectivamente mantenidas después de la transacción.
    ini=np.flatnonzero(np.diff(np.r_[False,q>0,False].astype(int))==1)
    fin=np.flatnonzero(np.diff(np.r_[False,q>0,False].astype(int))==-1)
    for l,h in zip(ini,fin):
        a.axvspan(l,h,color="#CCE8E2",ec="none",alpha=.88,zorder=0)
    a.plot(ticks,p,color="#205962",lw=.8)
    a.set_ylabel("Precio SPI",fontsize=9,color=gris)
    a.set_ylim(110,256)
    i=int(p.argmax())
    a.scatter([2353,i],[p[2353],p[i]],color=["#84385A","#205962"],s=16,zorder=4)
    a.annotate("Venta a 156",xy=(2353,p[2353]),xytext=(320,198),fontsize=8.4,
               arrowprops=dict(arrowstyle="-",lw=.8,color=gris),color="#563648")
    a.annotate("238 · sin acciones",xy=(i,p[i]),xytext=(11030,245),fontsize=8.4,color="#205962")
    b.plot(ticks,mantener,lw=.85,color="#62787C",alpha=.95,linestyle="--",label="Comprar y mantener")
    b.plot(ticks,patrimonio,lw=1.5,color="#714994",label="Ancla SW1")
    b.set_ylabel("Patrimonio",fontsize=9,color=gris)
    b.set_xlabel("Ticks transcurridos",fontsize=9,color=gris)
    b.set_xticks([0,5000,10000,15000,19999],labels=["0","5.000","10.000","15.000","20.000"])
    b.yaxis.set_major_formatter(FuncFormatter(lambda v,pos:format(v,",.0f").replace(",",".")))
    b.legend(loc="upper left",ncol=2,frameon=False,fontsize=8.1,handlelength=2)
    figura=ROOT/"build/alternativas_52/apple_julio.png"
    fig.savefig(figura,dpi=200,facecolor="white")
    plt.close(fig)
if __name__=="__main__":
    main()
