"""Repite los dos cierres de patrimonio fijados antes de puntuar la reserva."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from competir import OUT, CAUSALES, ejecutar, reserva, agrupar, escribir_csv
from replicar import R,SEMILLAS
from confirmar_cartera import E

TRAMOS="es_profunda_igual_maximo_seguir"


def main(procesos):
    nombres=tuple(f"cierre_{t}_{n}" for n in ("SW1","amplitud",TRAMOS) for t in (16000,23500))+(TRAMOS,)
    dir_=[(str(s),R/str(s)) for s in SEMILLAS]+[("E",E)]
    trabajos=[(e,m,p,nombres) for e,d in dir_ for m,p in reserva(d) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for grupo in pool.map(ejecutar,trabajos,chunksize=2) for r in grupo]
    escribir_csv(OUT/"metas_repetidas_rondas.csv",filas)
    em,tot=[],[]
    for e,_ in dir_:
        rs=[r for r in filas if r["etapa"]==e]
        empresas,tabla=agrupar(rs)
        em.extend(dict(tanda=e,**x) for x in empresas)
        tot.extend(dict(tanda=e,**x) for x in tabla)
    escribir_csv(OUT/"metas_repetidas_empresas.csv",em)
    escribir_csv(OUT/"metas_repetidas_resumen.csv",tot)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--procesos",type=int,default=4)
    main(p.parse_args().procesos)
