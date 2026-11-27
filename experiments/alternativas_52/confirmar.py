"""Evalúa dos sorteos sin sesiones en común. Usa el segundo para comprobar las variantes."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean, median
from collections import defaultdict

from datos_reserva import reserva
from evaluacion import OUT, agrupar, conocidas, escribir_csv, leer, simular
from modelos import fabricar
from nucleo import AnclaNucleo
from fuentes_feedback23 import sessions

NOMBRES=("SW1","nucleo","reserva_profunda","rango256_coste")

def modelo(nombre):
    return AnclaNucleo() if nombre=="nucleo" else fabricar(nombre)


def rango(f):
    return set(sessions(date.fromisoformat(f["inicio"][:10]),date.fromisoformat(f["fin"][:10])))


def evaluar():
    grupos={"primera":OUT,"segunda":OUT/"confirmacion"}
    existentes={(r["clave"],r["escala"],r["nombre"]):int(r["patrimonio"]) for r in leer(OUT/"rondas_reserva.csv")}
    comparacion={}
    agregados=[]
    antes=defaultdict(set)
    primeras=defaultdict(set)
    for _,m,raw in conocidas():
        if m["escala"]=="banda25":
            antes[m["mercado"]].update(rango(m))
    for tanda,path in grupos.items():
        registros=[]
        for m,raw in reserva(path):
            for nombre in NOMBRES:
                a=simular(modelo(nombre),raw)
                if tanda=="primera" and nombre!="nucleo":
                    assert a["patrimonio"]==existentes[m["clave"],m["escala"],nombre]
                registros.append(dict(clave=m["clave"],mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],
                                      nombre=nombre,escala=m["escala"],sha=sha256(raw).hexdigest(),
                                      **a))
        empresas,resumen=agrupar(registros)
        escribir_csv(path/"comparacion_cuatro.csv",registros)
        escribir_csv(path/"cuatro_empresas.csv",empresas)
        escribir_csv(path/"cuatro_resumen.csv",resumen)
        for reg in registros:
            if reg["escala"]=="banda25":
                agregados.append(dict(tanda=tanda,**reg))
        muestras=leer(path/"sorteo25.csv")
        if tanda=="primera":
            for m in muestras:
                primeras[m["mercado"]].update(rango(m))
        else:
            assert all(not primeras[m["mercado"]]&rango(m) for m in muestras)
        fechas=[len(antes[m["mercado"]]&rango(m)) for m in muestras]
        base={(r["clave"],r["escala"]):r["patrimonio"] for r in registros if r["nombre"]=="SW1"}
        pareadas={}
        for nombre in NOMBRES:
            pares=[(int(r["patrimonio"]),base[r["clave"],r["escala"]]) for r in registros if
                   r["nombre"]==nombre and r["escala"]=="banda25"]
            pareadas[nombre]=[sum(a>b for a,b in pares),sum(a==b for a,b in pares),sum(a<b for a,b in pares)]
        comparacion[tanda]=dict(semilla=muestras[0]["semilla"],desde=min(m["inicio"] for m in muestras)[:10],
                               hasta=max(m["fin"] for m in muestras)[:10],rondas_con_fechas_conocidas=sum(n>0 for n in fechas),
                               sesiones_ya_en_investigacion=sum(fechas),pareadas=pareadas)
        print(tanda)
        for r in resumen:
            if r["escala"]=="banda25":
                print(r["nombre"],r["media"],r["mediana"],r["bajo"],r["meta15"],r["meta23"])
    # Análisis de la ronda que motivó la propuesta. La fecha se excluyó de la segunda tanda.
    _,m,px=next(x for x in conocidas() if x[1]["escala"]=="banda25" and x[1]["clave"].startswith("AAPL_20220712_"))
    assert not any(rango(m)&rango(f) for f in leer(grupos["segunda"]/"sorteo25.csv") if f["mercado"]=="AAPL")
    trayectoria=[]
    for n in ("SW1","nucleo","reserva_profunda"):
        b=modelo(n)
        for tick,p in enumerate(px):
            b.receive(p)
            a=b.account
            trayectoria.append(dict(estrategia=n,tick=tick,precio=p,acciones=a.shares,caja=a.cash,
                                    ordenes=a.orders,patrimonio=a.cash+p*a.shares))
    escribir_csv(OUT/"apple_trayectorias.csv",trayectoria)
    comparacion["apple"]={}
    for n in ("SW1","nucleo","reserva_profunda"):
        sub=[r for r in trayectoria if r["estrategia"]==n]
        comparacion["apple"][n]={"cierre":sub[-1]["patrimonio"],"ticks_sin_acciones":sum(r["acciones"]==0 for r in sub),
                                "ordenes":sub[-1]["ordenes"],"acciones_en_primer_maximo":max(sub,key=lambda r:r["precio"])["acciones"]}
    (OUT/"comparacion_tandas.json").write_text(json.dumps(comparacion,indent=2,ensure_ascii=False)+"\n")
    print(comparacion["apple"])

if __name__=="__main__":
    evaluar()
