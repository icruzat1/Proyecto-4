"""Comprueba diez semillas fijadas y la dependencia de los resultados del piso SPI."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
from statistics import mean,median
from types import SimpleNamespace
from competir import ROOT,OUT,CAUSALES,ejecutar,leer,escribir_csv,reserva,agrupar
from datos_reserva import preparar

SEMILLAS=tuple(range(2026112602,2026112612))
R=OUT/"replicas"
CLAVES=("SW1","amplitud","ar_base_ruptura_reservar","es_profunda_igual_maximo_seguir")


def armar(t):
    sem,a=t
    d=R/str(sem)
    if not (d/"sorteo25.npz").exists():
        preparar(SimpleNamespace(**a,destino=d,semilla=sem,desde=date(2024,2,2),hasta=date(2026,11,25),excluir=[]))
    assert sum(1 for _ in reserva(d))==75
    return sem


def main(args):
    R.mkdir(exist_ok=True)
    if args.preparar:
        if any(getattr(args,n) is None for n in ("panel","tesla","amd","meta")):
            raise ValueError("Se requieren los cuatro archivos de origen verificados.")
        insumos={n:getattr(args,n) for n in ("panel","tesla","amd","meta")}
        with ProcessPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(armar,[(s,insumos) for s in SEMILLAS]))==list(SEMILLAS)
    trabajos=[(str(s),m,v,CLAVES) for s in SEMILLAS for m,v in reserva(R/str(s)) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=args.procesos) as pool:
        todo=[r for b in pool.map(ejecutar,trabajos,chunksize=2) for r in b]
    escribir_csv(R/"rondas.csv",todo)
    res=[]
    empresas=[]
    for s in SEMILLAS:
        sub=[r for r in todo if r["etapa"]==str(s)]
        emp,tabla=agrupar(sub)
        res.extend(dict(semilla=s,**r) for r in tabla)
        empresas.extend(dict(semilla=s,**r) for r in emp)
    escribir_csv(R/"resumen.csv",res)
    escribir_csv(R/"empresas.csv",empresas)
    for s in SEMILLAS:
        print(s,[(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"]) for r in res
                 if r["semilla"]==s and r["escala"]=="banda25" and r["nombre"] in CLAVES[:3]])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preparar",action="store_true")
    for nombre in ("panel","amd","meta","tesla"):
        p.add_argument("--"+nombre,type=Path)
    p.add_argument("--procesos",type=int,default=5)
    main(p.parse_args())
