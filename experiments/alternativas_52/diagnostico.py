"""Separa el coste de las órdenes, la escala del SPI y las fechas en común."""
from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
from statistics import mean, median
from evaluacion import OUT, conocidas, leer, simular
from datos import escribir_csv
from datos_reserva import reserva
from modelos import fabricar
from fuentes_feedback23 import sessions

NOMBRES=("SW1","reserva_profunda","rango256_coste","tabla1024_lenta")

def main():
    lectura=leer(OUT/"rondas_reserva.csv")
    fechas=leer(OUT/"sorteo25.csv")
    resultados={(r["clave"],r["nombre"]):r for r in lectura if r["escala"]=="banda25"}
    reps={r["clave"]:r for r in fechas}
    assert len(resultados)==25*11
    antiguos=defaultdict(set)
    apple=None
    for _,m,raw in conocidas():
        if m["escala"]!="banda25":
            continue
        if m["inicio"][:10]>="2024-01-01":
            antiguos[m["mercado"]].update(sessions(date.fromisoformat(m["inicio"][:10]),date.fromisoformat(m["fin"][:10])))
        if m["clave"].startswith("AAPL_20220712_"):
            apple=raw
    salida=[]
    for m,raw in reserva():
        if m["escala"]!="banda25":
            continue
        base=resultados[m["clave"],"SW1"]
        assert base["sha"]==sha256(raw).hexdigest()
        rueda={}
        for n in NOMBRES:
            b=fabricar(n)
            b.account.commission=0
            rueda[n]=simular(b,raw)
        dd=sessions(date.fromisoformat(m["inicio"][:10]),date.fromisoformat(m["fin"][:10]))
        assert len(dd)==52
        fila=dict(mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],ticks=len(raw),sesiones=len(dd),
                  sesiones_en_panel_auxiliar=len(set(dd)&antiguos[m["mercado"]]),minimo=min(raw),
                  maximo=max(raw),ticks_en_1=raw.count(1),ticks_en_255=raw.count(255),
                  mantener=int(base["comprar_mantener"]))
        for n in NOMBRES:
            r=resultados[m["clave"],n]
            fila[n]=int(r["patrimonio"])
            fila[n+"_ordenes"]=int(r["ordenes"])
            fila[n+"_comision"]=int(r["comisiones"])
            fila[n+"_sin_comision"]=rueda[n]["patrimonio"]
        salida.append(fila)
    escribir_csv(OUT/"resultados25.csv",salida)
    bases=[(r["clave"],int(r["patrimonio"])) for r in resultados.values() if r["nombre"]=="SW1"]
    grandes={k for k,p in sorted(bases,key=lambda t:t[1],reverse=True)[:2]}
    resumen={}
    for n in NOMBRES:
        pares=[(v,int(resultados[k,"SW1"]["patrimonio"])) for k in reps for v in [int(resultados[k,n]["patrimonio"])]]
        resto=[int(resultados[k,n]["patrimonio"]) for k in reps if k not in grandes]
        comisiones=[r[n+"_comision"] for r in salida]
        deltas=[r[n+"_sin_comision"]-r[n] for r in salida]
        resumen[n]=dict(media_23_sin_dos_extremos_SW1=round(mean(resto),2),
                        supera_sw1=sum(a>b for a,b in pares),empata_sw1=sum(a==b for a,b in pares),
                        bajo_sw1=sum(a<b for a,b in pares),comision_mediana=median(comisiones),
                        sin_ordenes=sum(c==0 for c in comisiones),diferencia_mediana_sin_tarifa=median(deltas))
    assert apple is not None
    normal=simular(fabricar("SW1"),apple)
    sin=fabricar("SW1");sin.account.commission=0
    resumen["apple_julio"]=dict(con_tarifa=normal,sin_tarifa=simular(sin,apple))
    resumen["claves_dos_extremos"]=sorted(grandes)
    resumen["solapan_auxiliar"]=sum(r["sesiones_en_panel_auxiliar"]>0 for r in salida)
    resumen["sesiones_solapadas"]=sum(r["sesiones_en_panel_auxiliar"] for r in salida)
    resumen["observaciones"]=500000
    (OUT/"diagnostico25.json").write_text(json.dumps(resumen,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(resumen,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
