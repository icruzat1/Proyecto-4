"""Selecciona en dos épocas y compara las alternativas congeladas en el sorteo oficial."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from statistics import mean

from estrategias import CONTROLES, FAMILIAS, MODELOS, Escalera, Pivotes, fabricar
from evaluar_tramos import ROOT,OUT,ETAPAS,CAUSALES,leer,escribir_csv,reserva,agrupar,simular,indice,comprimir,simular_eventos
from cierres import Cierre
from tendencia import AmplitudRecuperacion,PERFILES


def construir(n):
    if n.startswith("cierre_"):
        _,objetivo,nombre=n.split("_",2)
        return Cierre(nombre,int(objetivo))
    if n in PERFILES:
        return AmplitudRecuperacion(*PERFILES[n])
    return fabricar(n)


def variantes(etapa):
    if etapa=="ajuste":
        return ("SW1","amplitud")+tuple(PERFILES)
    primeras=leer(OUT/"congeladas.csv")
    escala=primeras[0]["nombre"]
    segundas=leer(OUT/"congeladas_tendencia.csv")
    cierres=tuple(f"cierre_{t}_{n}" for n in ("SW1","amplitud",escala) for t in (16000,23500))
    return tuple(dict.fromkeys((*CONTROLES,*(r["nombre"] for r in primeras),
                                *(r["nombre"] for r in segundas),*cierres)))


def ejecutar(trabajo):
    e,m,px,nombres=trabajo
    serie=comprimir(px)
    salida=[]
    for n in nombres:
        b=construir(n)
        if isinstance(b,(Escalera,Pivotes)):
            datos=simular_eventos(b,serie,px[0],px[-1])
        else:
            datos=simular(b,px)
        salida.append(dict(etapa=e,nombre=n,clave=m["clave"],escala=m["escala"],mercado=m["mercado"],
                           inicio=m["inicio"],fin=m["fin"],piso=px.count(1),activacion=getattr(b,"primer_cruce",None),**datos))
    return salida


def ofensiva(w,base):
    return (2*(int(w>=15610)-int(base>=15610))+3*(int(w>=23000)-int(base>=23000))-
            (int(w<10000)-int(base<10000))+max(-5000,min(5000,w-base))/5000)


def seleccionar(filas):
    claves=("etapa","escala","clave")
    ctrl={(tuple(r[k] for k in claves),r["nombre"]):r["patrimonio"] for r in filas if r["nombre"] in ("amplitud","SW1")}
    ranking=[]
    for n in PERFILES:
        sub=[r for r in filas if r["nombre"]==n]
        linea=dict(nombre=n)
        for etiqueta,indice_func in (("equilibrada",indice),("ofensiva",ofensiva)):
            valores={}
            for r in sub:
                k=tuple(r[v] for v in claves)
                v=mean(indice_func(r["patrimonio"],ctrl[k,j]) for j in ("amplitud","SW1"))
                valores.setdefault(r["etapa"],[]).append(v)
            assert set(valores)=={"formacion","seleccion"} and all(len(g)==50 for g in valores.values())
            a,b=(mean(valores[z]) for z in ("formacion","seleccion"))
            linea[etiqueta]=(mean((a,b))+min(a,b))/2
        ranking.append(linea)
    escribir_csv(OUT/"ranking_tendencia.csv",sorted(ranking,key=lambda r:-r["equilibrada"]))
    mejores=[dict(objetivo=k,**max(ranking,key=lambda r:r[k])) for k in ("equilibrada","ofensiva")]
    escribir_csv(OUT/"congeladas_tendencia.csv",mejores)
    hashes={p:sha256((ROOT/"experiments/escalera"/p).read_bytes()).hexdigest()
            for p in ("tendencia.py","protocolo_tendencia.md","protocolo_cierres.md","cierres.py")}
    (OUT/"seleccion_tendencia.json").write_text(json.dumps(dict(perfiles=mejores,sha256=hashes),indent=2)+"\n")
    print(mejores)


def main(etapa,procesos):
    etapas=("formacion","seleccion") if etapa=="ajuste" else (etapa,)
    nombres=variantes(etapa)
    trabajos=[(e,m,raw,nombres) for e in etapas for m,raw in reserva(ETAPAS[e]) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for lote in pool.map(ejecutar,trabajos) for r in lote]
    if etapa=="ajuste":
        escribir_csv(OUT/"ajuste_tendencia.csv",filas)
        seleccionar(filas)
        return
    emp,res=agrupar(filas)
    for k,v in (("rondas",filas),("empresas",emp),("resumen",res)):
        escribir_csv(OUT/(etapa+"_"+k+".csv"),v)
    print("Estrategia, media, mediana, cierres >=15610, cierres >=23000, pérdidas")
    for r in res:
        if r["escala"]=="banda25":
            print(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("ajuste","oficial","anterior_c","historico_1","historico_2"))
    p.add_argument("--procesos",type=int,default=5)
    a=p.parse_args()
    main(a.etapa,a.procesos)
