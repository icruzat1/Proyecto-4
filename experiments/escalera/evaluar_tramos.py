"""Desarrollo en dos períodos y evaluación posterior de parámetros congelados."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import itertools
import json
from statistics import mean,median

from estrategias import ROOT, CONTROLES, FAMILIAS, MODELOS, Escalera, Pivotes, fabricar
from evaluar_cosecha import CAUSALES, agrupar, escribir_csv, leer, reserva, simular

OUT=ROOT/"evidence/competition/escalera"
ANT=OUT.parent/"cosecha"
ETAPAS={"formacion":ANT/"desarrollo","seleccion":ANT/"validacion_a","oficial":OUT/"reserva",
        "anterior_c":ANT/"contraste_c","historico_1":OUT.parent/"alternativas_52",
        "historico_2":OUT.parent/"alternativas_52/confirmacion"}


def comprimir(precios):
    return [(p,sum(1 for _ in grupo)) for p,grupo in itertools.groupby(precios)]


def simular_eventos(bot,series,inicio,fin):
    """Un precio repetido no altera estos dos modelos cuando no hay orden pendiente."""
    a=bot.account
    pico=10000
    caida=0
    for p,repeticiones in series:
        for _ in range(repeticiones):
            orden=bot.receive(p)
            patrimonio=a.cash+p*a.shares
            pico=max(pico,patrimonio)
            caida=max(caida,(pico-patrimonio)/pico)
            if not orden:
                break
    if isinstance(bot,Escalera):
        assert sum(bot.caja)==a.cash and sum(bot.acciones)==a.shares
    q,resto=divmod(10000-a.commission,inicio)
    return dict(patrimonio=patrimonio,ordenes=a.orders,comisiones=a.commission*a.orders,
                comprar_mantener=resto+q*fin,caida_pct=round(100*caida,2))


def ventana(trabajo):
    etapa,m,px,nombres=trabajo
    salida=[]
    serie=comprimir(px)
    for n in nombres:
        b=fabricar(n)
        if isinstance(b,(Escalera,Pivotes)):
            dato=simular_eventos(b,serie,px[0],px[-1])
        else:
            dato=simular(b,px)
        salida.append(dict(etapa=etapa,nombre=n,clave=m["clave"],escala=m["escala"],mercado=m["mercado"],
                           inicio=m["inicio"],fin=m["fin"],piso=px.count(1),**dato))
    return salida


def indice(w,base):
    return (max(-5000,min(5000,w-base))+1500*sum(int(w>=t)-int(base>=t) for t in (15610,23000))
            -2500*(int(w<10000)-int(base<10000)))


def elegir(filas):
    bases={(r["etapa"],r["escala"],r["clave"],r["nombre"]):r["patrimonio"] for r in filas if r["nombre"] in ("SW1","amplitud")}
    por_nombre={}
    for r in filas:
        if r["nombre"] not in MODELOS:
            continue
        k=r["etapa"],r["escala"],r["clave"]
        v=mean(indice(r["patrimonio"],bases[k+(c,)]) for c in ("SW1","amplitud"))
        por_nombre.setdefault(r["nombre"],{}).setdefault(r["etapa"],[]).append(v)
    ranking=[]
    for familia,modelos in FAMILIAS.items():
        for n in modelos:
            periodos=por_nombre[n]
            assert all(len(periodos[e])==50 for e in ("formacion","seleccion"))
            a,b=(mean(periodos[e]) for e in ("formacion","seleccion"))
            ranking.append(dict(familia=familia,nombre=n,formacion=a,seleccion=b,nota=(mean((a,b))+min(a,b))/2))
    ranking.sort(key=lambda r:-r["nota"])
    escribir_csv(OUT/"ranking_desarrollo.csv",ranking)
    mejores=[]
    for f in ranking:
        if not any(v["familia"]==f["familia"] for v in mejores):
            mejores.append(dict(f,principal=int(not mejores)))
    escribir_csv(OUT/"congeladas.csv",mejores)
    print("Candidatas congeladas:",mejores)
    return mejores


def medir(etapa,procesos=5):
    entrenamiento=etapa=="desarrollo"
    etapas=("formacion","seleccion") if entrenamiento else (etapa,)
    if entrenamiento:
        nombres=CONTROLES+tuple(MODELOS)
    else:
        nombres=CONTROLES+tuple(r["nombre"] for r in leer(OUT/"congeladas.csv"))
    trabajos=[(e,m,raw,nombres) for e in etapas for m,raw in reserva(ETAPAS[e]) if m["escala"] in CAUSALES]
    assert len(trabajos)==50*len(etapas)
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        datos=[r for lote in pool.map(ventana,trabajos,chunksize=1) for r in lote]
    for e in etapas:
        filas=[r for r in datos if r["etapa"]==e]
        por_emp,res=agrupar(filas)
        for n,tabla in (("rondas",filas),("empresas",por_emp),("resumen",res)):
            escribir_csv(OUT/(e+"_"+n+".csv"),tabla)
        if not entrenamiento:
            for v in res:
                if v["escala"]=="banda25":
                    print(v["nombre"],v["media"],v["mediana"],v["meta15"],v["meta23"],v["bajo"])
    if entrenamiento:
        mejores=elegir(datos)
        fuentes={p:sha256((ROOT/"experiments/escalera"/p).read_bytes()).hexdigest() for p in ("estrategias.py","protocolo.md")}
        huellas={e:sha256((ETAPAS[e]/"sorteo25.csv").read_bytes()).hexdigest() for e in (*etapas,"oficial")}
        (OUT/"congeladas.json").write_text(json.dumps(dict(parametros=mejores,fuentes=fuentes,manifiestos=huellas),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("etapa",choices=("desarrollo","oficial","anterior_c","historico_1","historico_2"))
    p.add_argument("--procesos",default=5,type=int)
    a=p.parse_args()
    medir(a.etapa,a.procesos)
