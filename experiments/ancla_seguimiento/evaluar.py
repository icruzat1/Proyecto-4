"""Prueba una regla general en cinco acciones y separa los periodos de comparación."""
from argparse import ArgumentParser
from statistics import mean, median

from seguimiento import NOMBRES, fabricar
from diagnostico import OUT, entradas
from sintesis import MERCADOS, ESCALAS
from datos import escribir_csv, leer


def medir(raw, nombre):
    trader = fabricar(nombre)
    pico = 10000
    caida = 0
    a = trader.account
    for p in raw:
        trader.receive(p)
        patrimonio = a.cash+p*a.shares
        pico = max(pico,patrimonio)
        caida = max(caida,(pico-patrimonio)/pico)
    return {"patrimonio":patrimonio,"ordenes":a.orders,"comisiones":a.orders*a.commission,
            "caida_pct":round(100*caida,2)}


def resumen(filas, nombres):
    totales, activos = [], []
    for e in ESCALAS:
        for nombre in nombres:
            por_empresa = []
            for t in MERCADOS:
                casos = [r for r in filas if (r["escala"],r["regla"],r["mercado"])==(e,nombre,t)]
                if not casos:
                    continue
                d = [r["delta"] for r in casos]
                saldos = [r["patrimonio"] for r in casos]
                a = dict(escala=e,regla=nombre,mercado=t,rondas=len(casos),mediana=median(saldos),
                         delta_mediana=median(d),mejor=sum(n>0 for n in d),igual=d.count(0),peor=sum(n<0 for n in d),
                         bajo=sum(x<10000 for x in saldos),meta15=sum(x>=15610 for x in saldos),
                         meta23=sum(x>=23000 for x in saldos),comision_mediana=median(x["comisiones"] for x in casos),
                         caida_mediana=round(median(x["caida_pct"] for x in casos),2))
                por_empresa.append(a)
            if not por_empresa:
                continue
            activos.extend(por_empresa)
            m = dict(escala=e,regla=nombre,empresas=len(por_empresa),rondas=sum(a["rondas"] for a in por_empresa),
                     media_medianas=round(mean(a["mediana"] for a in por_empresa),1),
                     media_delta_mediana=round(mean(a["delta_mediana"] for a in por_empresa),1))
            for k in ("mejor","igual","peor","bajo","meta15","meta23"):
                m[k+"_pct"]=round(100*mean(a[k]/a["rondas"] for a in por_empresa),3)
                m[k]=sum(a[k] for a in por_empresa)
            totales.append(m)
    return totales,activos


def calcular(casos, etapa,nombres=NOMBRES):
    filas=[]
    for m,raw in casos:
        base=medir(raw,"SW1")
        for nombre in nombres:
            r=base if nombre=="SW1" else medir(raw,nombre)
            filas.append(dict(clave=m["clave"],mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],
                              escala=m["escala"],regla=nombre,delta=r["patrimonio"]-base["patrimonio"],**r))
    resumenes,empresas=resumen(filas,nombres)
    escribir_csv(OUT/("rondas_"+etapa+".csv"),filas)
    escribir_csv(OUT/("resumen_"+etapa+".csv"),resumenes)
    escribir_csv(OUT/("empresas_"+etapa+".csv"),empresas)
    for r in resumenes:
        if r["escala"]=="banda25":
            print(r["regla"],r["rondas"],r["meta23_pct"],r["meta15_pct"],r["bajo_pct"],r["media_medianas"],flush=True)
    return resumenes


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("desarrollo","posterior","adicional"))
    etapa=p.parse_args().etapa
    if etapa == "adicional":
        from nuevas import entradas_nuevas
        fuente=entradas_nuevas()
    else:
        fuente=(c for c in entradas() if (c[0]["inicio"][:4]<'2024')==(etapa=="desarrollo"))
    datos=calcular(fuente,etapa)
    if etapa=="desarrollo":
        principal=[r for r in datos if r["escala"]=="banda25"]
        grupos=(("parcial",{"mitad","mitad_protegida"}),("seis",set(NOMBRES[3:])))
        salida=[]
        for grupo, candidatos in grupos:
            mejor=max((r for r in principal if r["regla"] in candidatos),
                      key=lambda r:(r["meta23_pct"],r["meta15_pct"],-r["bajo_pct"]))
            salida.append(dict(familia=grupo,regla=mejor["regla"],criterio="23.000, luego 15.610, luego pérdidas"))
        escribir_csv(OUT/"seleccion.csv",salida)
