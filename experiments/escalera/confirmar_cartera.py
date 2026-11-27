"""Calibra exclusivamente en ventanas anteriores sin piso y evalúa el segundo sorteo."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from statistics import mean
from confirmacion import PERFILES,SIEMPRE,construir
from evaluar_tramos import OUT,ROOT,ETAPAS,CAUSALES,leer,escribir_csv,reserva,simular,agrupar
from replicar import R, SEMILLAS

COMPARAR=("SW1","amplitud","reservaamp","reservasw","recarga")
E=OUT/"confirmacion"


def medir(t):
    e,m,v,nombres=t
    return [dict(etapa=e,clave=m["clave"],mercado=m["mercado"],inicio=m["inicio"],fin=m["fin"],escala=m["escala"],
                 nombre=n,piso=v.count(1),minimo=min(v),**simular(construir(n),v)) for n in nombres]


def puntuar(w,b):
    return (max(-4000,min(4000,w-b))+2000*(int(w>=15610)-int(b>=15610))
            +3000*(int(w>=23000)-int(b>=23000))-2200*(int(w<10000)-int(b<10000)))


def seleccionar(filas):
    bases={(r["etapa"],r["clave"],r["escala"],r["nombre"]):r["patrimonio"] for r in filas if r["nombre"] in ("SW1","amplitud")}
    lista=[]
    for n in (*PERFILES,*SIEMPRE):
        grupos=defaultdict(list)
        for r in filas:
            if r["nombre"]!=n:
                continue
            k=r["etapa"],r["clave"],r["escala"]
            puntos=mean(puntuar(r["patrimonio"],bases[k+(c,)]) for c in ("SW1","amplitud"))
            grupos[r["etapa"],r["escala"],r["mercado"]].append(puntos)
        assert len(grupos)==20
        por_epoca=[mean(mean(v) for (g,_,_),v in grupos.items() if g==e) for e in ("formacion","seleccion")]
        nota=(mean(por_epoca)+min(por_epoca))/2
        lista.append(dict(nombre=n,formacion=por_epoca[0],seleccion=por_epoca[1],nota=nota,virtual_activa=int(n in SIEMPRE)))
    lista.sort(key=lambda r:-r["nota"])
    escribir_csv(OUT/"ranking_confirmacion.csv",lista)
    elegida=next(x for x in lista if not x["virtual_activa"])
    (OUT/"filtro_congelado.json").write_text(json.dumps(dict(perfil=elegida,
        sha_modelo=sha256((ROOT/"experiments/escalera/confirmacion.py").read_bytes()).hexdigest(),
        sha_sorteo=sha256((E/"sorteo25.csv").read_bytes()).hexdigest()),indent=2)+"\n")
    print(elegida, "control sin filtro:",next(x for x in lista if x["virtual_activa"]))


def main(etapa,procesos):
    if etapa=="ajuste":
        dirs=[(e,ETAPAS[e]) for e in ("formacion","seleccion")]
        nombres=COMPARAR+tuple(PERFILES)+tuple(SIEMPRE)
    else:
        nam=json.loads((OUT/"filtro_congelado.json").read_text())["perfil"]["nombre"]
        base=PERFILES[nam][0]
        nombres=COMPARAR+(nam,"cf_"+base+"_siempre")
        if etapa=="reserva_e":
            dirs=[("E",E)]
        elif etapa=="replicas":
            dirs=[(str(s),R/str(s)) for s in SEMILLAS]
        elif etapa=="oficial_d":
            dirs=[("D",ETAPAS["oficial"])]
        else:
            dirs=[(etapa,ETAPAS[etapa])]
    trabajos=[(e,m,v,nombres) for e,d in dirs for m,v in reserva(d)
              if m["escala"] in CAUSALES and (etapa!="ajuste" or 1 not in v)]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for lote in pool.map(medir,trabajos,chunksize=1) for r in lote]
    escribir_csv(OUT/("filtro_"+etapa+"_rondas.csv"),filas)
    if etapa=="ajuste":
        seleccionar(filas)
        return
    empresas,resumen=[],[]
    for e,_ in dirs:
        rs=[r for r in filas if r["etapa"]==e]
        emp,res=agrupar(rs)
        empresas.extend(dict(tanda=e,**r) for r in emp)
        resumen.extend(dict(tanda=e,**r) for r in res)
    escribir_csv(OUT/("filtro_"+etapa+"_empresas.csv"),empresas)
    escribir_csv(OUT/("filtro_"+etapa+"_resumen.csv"),resumen)
    if etapa!="replicas":
        for x in resumen:
            if x["escala"]=="banda25":
                print(x["nombre"],x["media"],x["mediana"],x["meta15"],x["meta23"],x["bajo"])
        print("Medias por mercado, cinco ventanas por empresa")
        for mercado in ("NFLX","AAPL","TSLA","AMD","META"):
            print(mercado,{v["nombre"]:v["media"] for v in empresas if v["mercado"]==mercado and v["escala"]=="banda25"})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("ajuste","reserva_e","oficial_d","replicas","anterior_c","historico_1","historico_2"))
    p.add_argument("--procesos",type=int,default=5)
    a=p.parse_args()
    main(a.etapa,a.procesos)
