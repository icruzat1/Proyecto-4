"""Resume sorteos sin sumar como rondas independientes las observaciones que comparten sesiones."""
import csv
from collections import defaultdict
from datetime import date
import json
from statistics import mean,median
from evaluar_tramos import OUT,ETAPAS,CAUSALES,leer,escribir_csv,reserva
from confirmar_cartera import E,construir
from replicar import R,SEMILLAS
from fuentes_feedback23 import sessions


def cobertura(dir_):
    sets=defaultdict(set)
    for r in leer(dir_/"sorteo25.csv"):
        dias=set(sessions(date.fromisoformat(r["inicio"][:10]),date.fromisoformat(r["fin"][:10])))
        assert len(dias)==52 and not sets[r["mercado"]]&dias
        sets[r["mercado"]]|=dias
    assert all(len(v)==260 for v in sets.values()) and len(sets)==5
    return sets


def main():
    d,e=cobertura(ETAPAS["oficial"]),cobertura(E)
    train=[cobertura(ETAPAS[k]) for k in ("formacion","seleccion")]
    rep=[cobertura(R/str(s)) for s in SEMILLAS]
    for m in d:
        aprendizaje=train[0][m]|train[1][m]
        assert not any(aprendizaje & v[m] for v in [d,e,*rep])
    solape={m:dict(comunes_D_E=len(d[m]&e[m]),sesiones_unicas_10=len(set.union(*(x[m] for x in rep)))) for m in d}
    res=leer(OUT/"filtro_replicas_resumen.csv")
    rbase=leer(R/"resumen.csv")
    res.extend(dict(r,tanda=r["semilla"]) for r in rbase if r["nombre"]=="es_profunda_igual_maximo_seguir")
    res.extend(r for r in leer(OUT/"metas_repetidas_resumen.csv") if r["tanda"]!="E" and r["nombre"].startswith("cierre_"))
    comparaciones=[]
    for escala in CAUSALES:
        ns=list(dict.fromkeys(r["nombre"] for r in res if r["escala"]==escala))
        t={(r["tanda"],r["nombre"]):r for r in res if r["escala"]==escala}
        for n in ns:
            filas=[v for (s,nombre),v in t.items() if nombre==n]
            assert len(filas)==10
            info=dict(escala=escala,nombre=n)
            for campo in ("media","mediana","meta15","meta23","bajo","caida_mediana","comision_mediana"):
                nums=[float(r[campo]) for r in filas]
                info[campo]=round(mean(nums),2)
                info["min_"+campo]=min(nums)
                info["max_"+campo]=max(nums)
            for c in ("SW1","amplitud"):
                for campo in ("media","mediana","meta15","meta23","bajo"):
                    dif=[float(x[campo])-float(t[x["tanda"],c][campo]) for x in filas]
                    info[c+"_"+campo+"_sup"]=sum(y>0 for y in dif)
                    info[c+"_"+campo+"_ig"]=dif.count(0)
            comparaciones.append(info)
    escribir_csv(OUT/"sensibilidad_diez.csv",comparaciones)
    subgrupos=[]
    for etapa,nombre in (("D","oficial_d"),("E","reserva_e"),("10","replicas")):
        filas=leer(OUT/("filtro_"+nombre+"_rondas.csv"))
        for esc in CAUSALES:
            base=[r for r in filas if r["escala"]==esc]
            for sector in ("todas","sin1","mas8","hasta8"):
                elegidas=[r for r in base if sector=="todas" or (sector=="sin1" and int(r["minimo"])>1) or
                          (sector=="mas8" and int(r["minimo"])>8) or (sector=="hasta8" and int(r["minimo"])<=8)]
                if not elegidas:
                    continue
                for n in dict.fromkeys(r["nombre"] for r in elegidas):
                    xs=[int(r["patrimonio"]) for r in elegidas if r["nombre"]==n]
                    subgrupos.append(dict(tanda=etapa,escala=esc,grupo=sector,nombre=n,rondas=len(xs),media=round(mean(xs),2),
                         mediana=median(xs),meta15=sum(v>=15610 for v in xs),meta23=sum(v>=23000 for v in xs),bajo=sum(v<10000 for v in xs)))
    escribir_csv(OUT/"sensibilidad_piso.csv",subgrupos)
    # Verifica las políticas de reserva exactamente por tick en las 25 ventanas de E
    # y en el primer vector sin disparo de cada empresa y banda en D.
    casos=[]
    seleccion=set()
    for etiqueta,dir_ in (("E",E),("D",ETAPAS["oficial"])):
        for m,px in reserva(dir_):
            k=(m["mercado"],m["escala"])
            if m["escala"] not in CAUSALES or min(px)<=8 or (etiqueta=="D" and k in seleccion):
                continue
            if etiqueta=="D":
                seleccion.add(k)
            for x,y in (("SW1","reservasw"),("amplitud","reservaamp")):
                a,b=construir(x),construir(y)
                for p in px:
                    assert a.receive(p)==b.receive(p)
                    assert (a.account.cash,a.account.shares)==(b.account.cash,b.account.shares)
            casos.append([etiqueta,m["clave"],m["escala"]])
    (OUT/"cobertura_y_paridad.json").write_text(json.dumps(dict(solape=solape,casos_sin_disparo=casos),ensure_ascii=False,indent=2)+"\n")
    print(solape,"series cotejadas",len(casos))
    for r in comparaciones:
        if r["escala"]=="banda25":
            print(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"])


if __name__=="__main__":
    main()
