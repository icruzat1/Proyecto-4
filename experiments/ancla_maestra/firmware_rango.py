"""Construye la imagen individual de dos tramos y coteja el SoC en simulación."""
import argparse
from pathlib import Path
import re
import sys

from reglas_maestra import AnclaRango, ROOT


EXTREMOS = """    # x7 y x15 conservan piso y techo desde el primer precio.
    blt x8, x7, nuevo_piso
    jal x0, probar_techo
nuevo_piso:
    addi x7, x8, 0
probar_techo:
    blt x15, x8, nuevo_techo
    jal x0, modo_ancla
nuevo_techo:
    addi x15, x8, 0
modo_ancla:
"""

SENAL = """    # x9 distancia de Ancla, x4 amplitud. La venta ordinaria tiene prioridad.
    sub x4, x15, x7
    addi x11, x0, 32
    blt x9, x11, zona_compra
    beq x3, x0, zona_compra
    blt x4, x11, vender
    sub x12, x15, x8
    add x12, x12, x12
    add x12, x12, x12
    blt x4, x12, actualizar_media
    jal x0, vender
zona_compra:
    blt x4, x11, compra_ordinaria
    blt x5, x8, compra_ordinaria
    sub x12, x8, x7
    add x12, x12, x12
    add x12, x12, x12
    blt x4, x12, compra_ordinaria
    addi x9, x2, -1505
    jal x0, dimensionar
compra_ordinaria:
    addi x10, x0, -4
    blt x10, x9, actualizar_media
    lui x11, 2
    addi x11, x11, -1687
    sub x9, x2, x11
dimensionar:
    addi x10, x0, 63
    jal x0, asequible
"""


def generar():
    base = (ROOT / "sw/trade_ancla.s").read_text(encoding="utf8")
    if re.search(r"\bx(?:7|15)\b", base):
        raise ValueError("La versión de Ancla ya ocupa los registros destinados al rango.")
    primero = "    addi x5, x8, 0\ncontabilidad:"
    decidir = "decidir:\n    addi x13, x0, 0\n"
    limites = ("    addi x10, x0, -4\n", "cantidad_orden:\n", "sobre_media:\n", "vender:\n")
    if any(base.count(m) != 1 for m in (primero, decidir, *limites)):
        raise ValueError("Revisar los puntos de extensión del firmware de Ancla.")
    base = base.replace(primero,"    addi x7, x8, 0\n    addi x15, x8, 0\n"+primero)
    base = base.replace(decidir,decidir+EXTREMOS)
    i, j, k, l = (base.index(m) for m in limites)
    return base[:i] + SENAL + base[j:k] + base[l:]


def verificar():
    from medir import OUT, medir
    from datos import controles
    from historicos import reserva
    sys.path.insert(0, str(ROOT/"experiments/ancla_cierre"))
    from verificar_hw import verificar_programa
    casos={m["clave"]:raw for m,raw in controles()}
    ejemplos={m["clave"]:raw for m,raw in reserva("tesla_2022") if m["escala"]=="extremos100"}
    # Un histórico real elegido por fecha y nombre de activo, independiente del resultado.
    primero=min(ejemplos)
    seleccion={"practica":casos["practica"],"meta":casos["practica_meta"],
               "amd_enero":casos["precios_AMD_3ene2022_20000_ticks"],primero:ejemplos[primero]}
    esperados={k:medir(v,"tramos_rango")["patrimonio"] for k,v in seleccion.items()}
    assert esperados["practica"]==11104 and esperados["meta"]==12394
    return verificar_programa(generar,ROOT/"build/ancla_maestra/rango",OUT,AnclaRango,
                              seleccion,esperados,"ancla_rango_experimental.bin",registrar_cierres=False)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--assembly",type=Path,help="Guardar solo el programa de Espino.")
    args=ap.parse_args()
    if args.assembly:
        args.assembly.write_text(generar(),encoding="utf8")
    else:
        verificar()
