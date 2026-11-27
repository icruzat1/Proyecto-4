"""Ensambla y verifica la variante alcista de seis horizontes en el SoC del curso."""
from pathlib import Path
import sys

from seguimiento import AnclaSeguimiento, ROOT
from diagnostico import OUT

# x7 lleva los ticks del bloque, x15 conserva el régimen.
# RAM 1536..1660: precios; 1712/1716: Ancla; 1724/1728/1732: signo, longitud, puntero.
INICIALIZAR = """    addi x7, x0, 0
    addi x15, x0, 0
    sw x0, 1724(x0)
    sw x0, 1728(x0)
    sw x0, 1732(x0)
"""
SEIS = """    addi x4, x0, 0
    addi x7, x7, 1
    addi x10, x0, 128
    blt x7, x10, seis_fin
    addi x7, x0, 0
    lw x9, 1732(x0)
    lw x14, 1728(x0)
    addi x10, x0, 32
    beq x14, x10, seis_votos
    addi x14, x14, 1
    sw x14, 1728(x0)
    jal x0, seis_guardar
seis_votos:
    addi x11, x0, 0
    addi x14, x0, 4
seis_leer:
    sub x10, x9, x14
    andi x10, x10, 124
    lw x12, 1536(x10)
    sub x12, x8, x12
    addi x4, x0, 2
    blt x12, x4, seis_negativo
    addi x11, x11, 1
    jal x0, seis_avanzar
seis_negativo:
    addi x4, x0, -2
    blt x4, x12, seis_avanzar
    addi x11, x11, -1
seis_avanzar:
    add x14, x14, x14
    addi x4, x0, 129
    blt x14, x4, seis_leer
    addi x4, x0, 0
    addi x12, x0, 4
    blt x11, x12, seis_no_sube
    addi x10, x0, 1
    jal x0, seis_signo
seis_no_sube:
    addi x10, x0, 0
    addi x12, x0, -4
    blt x12, x11, seis_signo
    addi x10, x0, -1
seis_signo:
    lw x11, 1724(x0)
    sw x10, 1724(x0)
    beq x10, x0, seis_guardar
    bne x10, x11, seis_guardar
    beq x10, x15, seis_guardar
    addi x15, x10, 0
    blt x15, x0, seis_guardar
    addi x4, x0, 1
seis_guardar:
    sw x8, 1536(x9)
    addi x9, x9, 4
    andi x9, x9, 124
    sw x9, 1732(x0)
seis_fin:
"""


def generar():
    import re
    base=(ROOT/"sw/trade_ancla.s").read_text(encoding="utf8")
    if re.search(r"\bx(?:7|15)\b", base):
        raise ValueError("El Ancla base ya usa los registros de las seis señales.")
    base=base.replace("1024(x0)","1712(x0)").replace("1048(x0)","1716(x0)")
    cambios=[
        ("esperar:\n",INICIALIZAR+"esperar:\n"),
        ("decidir:\n    addi x13, x0, 0\n","decidir:\n    addi x13, x0, 0\n"+SEIS),
        ("senal:\n","senal:\n    bne x4, x0, comprar\n"),
        ("sobre_media:\n","sobre_media:\n    blt x0, x15, actualizar_media\n")]
    for antes,despues in cambios:
        if base.count(antes)!=1:
            raise ValueError("Revisar el punto de extensión "+antes.strip())
        base=base.replace(antes,despues)
    return base


def main():
    from evaluar import medir
    from datos import controles
    from nuevas import entradas_nuevas
    from historicos import reserva
    sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
    from verificar_hw import verificar_programa
    from assemble import assemble
    fuente=generar()
    if 4*len(assemble(fuente))>=1536:
        raise ValueError("El programa alcanza la zona de datos.")
    series={m["clave"]:raw for m,raw in controles()}
    casos={"practica":series["practica"],"meta_control":series["practica_meta"]}
    casos.update({m["clave"]:r for m,r in entradas_nuevas() if m["escala"]=="banda25"})
    casos.update({m["clave"]:r for m,r in reserva("tesla_2022") if m["escala"]=="banda25"})
    casos["amd_enero"]=series["precios_AMD_3ene2022_20000_ticks"]
    esperados={n:medir(r,"seis_alza")["patrimonio"] for n,r in casos.items()}
    (OUT/"ancla_seis_alza.s").write_text(fuente,encoding="utf8")
    verificar_programa(generar,ROOT/"build/ancla_seguimiento/firmware",OUT,
        lambda:AnclaSeguimiento("seis_alza"),casos,esperados,"ancla_seis_alza_experimental.bin",registrar_cierres=False)


if __name__=="__main__":
    main()
