"""Atribuye el cambio de cierre, la exposición y las comisiones sin mezclar ventanas repetidas."""
from collections import defaultdict
from datetime import date
import json
from statistics import mean, median
from evaluar_cosecha import ROOT, OUT, leer, escribir_csv, simular, crear, puntaje
from evaluacion import conocidas
from fuentes_feedback23 import sessions
from amplitud import NOMBRES, AnclaAmplitud

MERCADOS=("NFLX","AAPL","TSLA","AMD","META")


def dias(r):
    return set(sessions(date.fromisoformat(r["inicio"][:10]),date.fromisoformat(r["fin"][:10])))


def main():
    elegido=leer(OUT/"seleccion_amplitud.csv")[0]["nombre"]
    etiquetas=("SW1","retener_1_16","osc_64_8_16_0",elegido,"rango256_coste","reserva_profunda")
    etapas=("desarrollo","validacion_a","validacion_b","contraste_c")
    fechas={}
    for e in etapas:
        fechas[e]={m:set() for m in MERCADOS}
        for r in leer(OUT/e/"sorteo25.csv"):
            sesiones=dias(r)
            assert len(sesiones)==52 and not (sesiones & fechas[e][r["mercado"]])
            fechas[e][r["mercado"]]|=sesiones
    for m in MERCADOS:
        assert not any(fechas["desarrollo"][m]&fechas[g][m] for g in etapas[1:])
        assert not fechas["validacion_a"][m]&fechas["validacion_b"][m]
    solape={}
    for m in MERCADOS:
        solape[m]=len(fechas["contraste_c"][m]&(fechas["validacion_a"][m]|fechas["validacion_b"][m]))
    datos={}
    for e in etapas[1:]:
        base={(r["nombre"],r["clave"],r["escala"]):r for r in leer(OUT/e/"amplitud_rondas.csv")}
        if e!="contraste_c":
            for r in leer(OUT/e/"rondas.csv"):
                ident=r["nombre"],r["clave"],r["escala"]
                if ident in base:
                    assert base[ident]["patrimonio"]==r["patrimonio"]
                base[ident]=r
        datos[e]=list(base.values())
    resumen=[]
    empresas=[]
    for agrupar in (("validacion_a",),("validacion_b",),("validacion_a","validacion_b"),("contraste_c",)):
        muestra="+".join(agrupar)
        for escala in ("banda25","banda50"):
            filas=[r for e in agrupar for r in datos[e] if r["escala"]==escala]
            base={r["clave"]:int(r["patrimonio"]) for r in filas if r["nombre"]=="SW1"}
            for n in etiquetas:
                sub=[r for r in filas if r["nombre"]==n]
                w=[int(r["patrimonio"]) for r in sub]
                d=[int(r["patrimonio"])-base[r["clave"]] for r in sub]
                resumen.append(dict(muestra=muestra,escala=escala,nombre=n,n=len(w),media=round(mean(w),2),
                    mediana=median(w),meta15=sum(x>=15610 for x in w),meta23=sum(x>=23000 for x in w),
                    perdida=sum(x<10000 for x in w),mejor=sum(x>0 for x in d),igual=d.count(0),
                    peor=sum(x<0 for x in d),dif_media=round(mean(d),2),dif_mediana=median(d),
                    drawdown_mediano=median(float(r["caida_pct"]) for r in sub),
                    comision_mediana=median(int(r["comisiones"]) for r in sub),
                    comision_media=round(mean(int(r["comisiones"]) for r in sub),2),
                    mejor_cierre=max(w),peor_cierre=min(w),rondas_con_piso=sum(int(r["piso_ticks"])>0 for r in sub),
                    score=round(mean(puntaje(int(r["patrimonio"]),base[r["clave"]]) for r in sub),2)))
                for m in MERCADOS:
                    l=[int(r["patrimonio"]) for r in sub if r["mercado"]==m]
                    assert len(l)==5*len(agrupar)
                    empresas.append(dict(muestra=muestra,escala=escala,nombre=n,mercado=m,n=len(l),media=round(mean(l),2)))
    escribir_csv(OUT/"resumen_pareado.csv",resumen)
    escribir_csv(OUT/"medias_mercado.csv",empresas)
    _,m,px=next(row for row in conocidas() if row[1]["clave"].startswith("AAPL_20220712_") and row[1]["escala"]=="banda25")
    primer_maximo=px.index(max(px))
    apple={}
    for n in etiquetas:
        fabrica=lambda:AnclaAmplitud(*NOMBRES[n]) if n in NOMBRES else crear(n)
        b=fabrica()
        a=b.account
        previo=a.shares
        operaciones=[]
        sin=0
        pico=10000
        acciones_pico=None
        for i,p in enumerate(px):
            b.receive(p)
            if a.shares!=previo:
                operaciones.append((i,p,a.shares-previo))
            if i==primer_maximo:
                acciones_pico=a.shares
            previo=a.shares
            sin+=int(a.shares==0)
            pico=max(pico,a.cash+p*a.shares)
        sin_tarifa=fabrica()
        sin_tarifa.account.commission=0
        apple[n]=dict(cierre=a.cash+p*a.shares,sin_tarifa=simular(sin_tarifa,px)["patrimonio"],ordenes=a.orders,
                      comision=a.orders*a.commission,sin_acciones=sin,pico=pico,
                      acciones_pico_precio=acciones_pico,operaciones=operaciones)
    (OUT/"diagnostico.json").write_text(json.dumps(dict(apple=apple,fecha_apple=m["inicio"],solape_sesiones=solape),
                  indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    for n,r in apple.items():
        print(n,r["cierre"],r["comision"],r["sin_tarifa"],r["sin_acciones"],r["acciones_pico_precio"])
    print("Coincidencias de C con A/B, de 260 sesiones por empresa",solape)


if __name__=="__main__":
    main()
