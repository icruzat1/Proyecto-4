"""Prueba la reducción parcial contra SW1 sin ajustar sus umbrales."""
from argparse import ArgumentParser
from pathlib import Path

from historicos import GRUPOS, OUT, agrupados, preparar, reserva
from medir import medir
from datos import escribir_csv, panel

REGLAS = ("SW1", "tramos_rango", "proteccion")


def comparar(etapa, confirmacion=False):
    if etapa in ("diseno","evaluacion"):
        entrada=panel(etapa)
    else:
        entrada=reserva(etapa)
    nombres=("SW1","tramos_rango","segundo_confirmado") if confirmacion else REGLAS
    familia="confirmado_" if confirmacion else "proteccion_"
    filas=[dict(**m,regla=regla,**medir(raw,regla)) for m,raw in entrada for regla in nombres]
    escribir_csv(OUT/(familia+etapa+".csv"),filas)
    escribir_csv(OUT/("resumen_"+familia+etapa+".csv"),agrupados(filas,nombres))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    comandos=p.add_subparsers(dest="tarea",required=True)
    fuente=comandos.add_parser("preparar")
    fuente.add_argument("carpeta",type=Path)
    fuente.add_argument("--confirmar",action="store_true")
    ensayo=comandos.add_parser("evaluar")
    ensayo.add_argument("etapa",choices=("diseno","evaluacion",*GRUPOS))
    ensayo.add_argument("--confirmar",action="store_true")
    args=p.parse_args()
    if args.tarea=="preparar":
        preparar(args.carpeta,"confirmacion" if args.confirmar else "anteriores")
    else:
        comparar(args.etapa,args.confirmar)
