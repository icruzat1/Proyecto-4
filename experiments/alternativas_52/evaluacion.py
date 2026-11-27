"""Elige con fechas anteriores a 2024. La evaluación posterior recibe solo nombres fijados."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import mean, median
import sys

from modelos import FAMILIAS, ROOT, fabricar

sys.path.insert(0,str(ROOT/"experiments/ancla_defensa"))
from atribuir import conocidas, simular
from datos import ESCALAS, escribir_csv, leer
from historicos import MERCADOS

OUT = ROOT/"evidence/competition/alternativas_52"
CONTROLES = ("SW1","ancla_pct")


def agrupar(casos):
    grupos = defaultdict(list)
    for r in casos:
        grupos[r["escala"],r["nombre"],r["mercado"]].append(r)
    empresas, agrupado = [], defaultdict(list)
    for (e,n,m), rs in grupos.items():
        saldos = [r["patrimonio"] for r in rs]
        dato=dict(escala=e,nombre=n,mercado=m,rondas=len(rs),media=round(mean(saldos),2),mediana=median(saldos),
                  bajo=sum(s<10000 for s in saldos),meta15=sum(s>=15610 for s in saldos),
                  meta23=sum(s>=23000 for s in saldos),meta30=sum(s>=30000 for s in saldos),
                  caida_mediana=median(r["caida_pct"] for r in rs),
                  comision_mediana=median(r["comisiones"] for r in rs))
        agrupado[e,n].append(dato)
        empresas.append(dato)
    resumen=[]
    for (e,n), emp in agrupado.items():
        rs=[r for r in casos if r["escala"]==e and r["nombre"]==n]
        t=dict(escala=e,nombre=n,empresas=len(emp),rondas=len(rs),
               media=round(mean(r["patrimonio"] for r in rs),2),
               media_equilibrada=round(mean(a["media"] for a in emp),2),
               mediana=median(r["patrimonio"] for r in rs),
               mediana_equilibrada=round(mean(a["mediana"] for a in emp),2),
               caida_mediana=round(median(r["caida_pct"] for r in rs),2),
               peor_caida=max(r["caida_pct"] for r in rs),comision_mediana=median(r["comisiones"] for r in rs))
        for k in ("bajo","meta15","meta23","meta30"):
            t[k]=sum(a[k] for a in emp)
            t[k+"_pct"]=round(100*mean(a[k]/a["rondas"] for a in emp),4)
        t["puntuacion"]=round(t["meta15_pct"]+t["meta23_pct"]-t["bajo_pct"],4)
        resumen.append(t)
    return empresas,resumen


def medir_ventana(entrada):
    m, raw, nombres, excluir = entrada
    h=sha256(raw).hexdigest()
    borde=round(100*(raw.count(1)+raw.count(255))/len(raw),3)
    return [dict(clave=m["clave"],mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],
                 escala=m["escala"],apertura=raw[0],cierre=raw[-1],borde_pct=borde,sha=h,
                 nombre=n,**simular(fabricar(n,excluir),raw)) for n in nombres]


def elegir(tabla):
    por_nombre=defaultdict(list)
    for r in tabla:
        if r["escala"] in ESCALAS[:2]:
            assert r["empresas"]==len(MERCADOS)
            por_nombre[r["nombre"]].append(r)
    def clave(n):
        filas=por_nombre[n]
        assert len(filas)==2
        return (mean(r["puntuacion"] for r in filas),mean(r["mediana_equilibrada"] for r in filas))
    elegidas=[]
    for familia,nombres in FAMILIAS.items():
        n=max(nombres,key=clave)
        elegidas.append(dict(familia=familia,nombre=n,puntuacion=round(clave(n)[0],4),
                             mediana_eq=round(clave(n)[1],2)))
    ganador=max((r["nombre"] for r in elegidas),key=clave)
    for r in elegidas:
        r["principal"]=int(r["nombre"]==ganador)
    escribir_csv(OUT/"seleccion.csv",elegidas)


def main(etapa, procesos, destino, sorteo):
    if etapa=="anterior":
        nombres=CONTROLES+tuple(n for ns in FAMILIAS.values() for n in ns)
    else:
        nombres=CONTROLES+tuple(r["nombre"] for r in leer(OUT/"seleccion.csv"))
    if etapa=="reserva":
        from datos_reserva import reserva
        casos=reserva(sorteo)
    else:
        casos=((m,raw) for _,m,raw in conocidas() if m["inicio"][:10]>="2022-01-01"
               and (m["inicio"][:10]<"2024-01-01")==(etapa=="anterior"))
    trabajos=[(m,raw,nombres,m["mercado"] if etapa=="anterior" else None) for m,raw in casos]
    if not trabajos:
        raise ValueError("No hay rondas en "+etapa)
    assert all(m["inicio"][:10]>="2022-01-01" and m["mercado"] in MERCADOS and len(raw)==20000
               for m,raw,_,_ in trabajos)
    if etapa=="anterior":
        assert all(m["fin"][:10]<"2024-01-01" for m,_,_,_ in trabajos)
    if procesos==1:
        filas=[r for trabajo in trabajos for r in medir_ventana(trabajo)]
    else:
        with ProcessPoolExecutor(max_workers=procesos) as pool:
            filas=[r for bloque in pool.map(medir_ventana,trabajos,chunksize=3) for r in bloque]
    assert len({(r["clave"],r["escala"],r["nombre"]) for r in filas})==len(filas)
    if etapa!="reserva":
        ant=[r for grupo in ("anterior","posterior","adicional") for r in
             leer(OUT.parent/"ancla_defensa"/("rondas_"+grupo+".csv"))]
        base={(r["clave"],r["escala"]):r for r in ant if r["regla"]=="SW1"
              and r["inicio"][:10]>="2022-01-01" and
              (r["inicio"][:10]<"2024-01-01")==(etapa=="anterior")}
        control=[r for r in filas if r["nombre"]=="SW1"]
        assert len(base)==len(control)
        for r in control:
            antiguo=base[r["clave"],r["escala"]]
            assert all(r[k]==int(antiguo[k]) for k in ("patrimonio","ordenes","comisiones","comprar_mantener"))
    empresas,resumen=agrupar(filas)
    for archivo,datos in (("rondas",filas),("empresas",empresas),("resumen",resumen)):
        escribir_csv(destino/(archivo+"_"+etapa+".csv"),datos)
    if etapa=="anterior":
        elegir(resumen)
    for r in resumen:
        if r["escala"]=="banda25":
            print(r["nombre"],r["rondas"],r["mediana"],r["bajo"],r["meta15"],r["meta23"],r["comision_mediana"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("anterior","posterior","reserva"))
    p.add_argument("--procesos",type=int,default=4)
    p.add_argument("--sorteo",type=Path,default=OUT,help="Directorio con el manifiesto y los precios de la reserva")
    p.add_argument("--destino",type=Path,help="Directorio para los resultados del sorteo")
    a=p.parse_args()
    destino=a.destino or (a.sorteo if a.etapa=="reserva" else OUT)
    destino.mkdir(parents=True,exist_ok=True)
    main(a.etapa,a.procesos,destino,a.sorteo)
