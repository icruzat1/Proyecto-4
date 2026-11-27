"""Firmware de la finalista. x15 guarda la primera compra ejecutada de la posición."""
import re

from reglas import ROOT
from firmware import generar as generar_cierre


def generar_ocho():
    fuente = generar_cierre()
    if re.search(r"\bx15\b", fuente):
        raise ValueError("Ancla base ya utiliza el registro de entrada.")
    cambios = [
        ("    addi x6, x0, 0\n", "    addi x6, x0, 0\n    addi x15, x0, 0\n"),
        ("cantidad_ejecutada:\n    beq x11, x0, decidir\n",
         "cantidad_ejecutada:\n    beq x11, x0, decidir\n    bne x3, x0, compra_con_posicion\n"
         "    addi x15, x8, 0\ncompra_con_posicion:\n"),
        ("    sub x3, x3, x11\ndecidir:", "    sub x3, x3, x11\n    bne x3, x0, decidir\n"
         "    addi x15, x0, 0\ndecidir:"),
        ("gestionar_posicion:\n    lw x9, 1048(x0)\n",
         "gestionar_posicion:\n    lw x9, 1048(x0)\n    addi x10, x0, 3\n"
         "    bne x9, x10, posicion_ancla\n    bne x3, x0, vender\n"
         "    sw x0, 1048(x0)\n    jal x0, senal\nposicion_ancla:\n"),
        ("senal:\n",
         "senal:\n    beq x3, x0, senal_ancla\n    addi x9, x15, 8\n"
         "    blt x8, x9, senal_ancla\n    addi x9, x0, 3\n    sw x9, 1048(x0)\n"
         "    jal x0, vender\nsenal_ancla:\n")
    ]
    for original,nuevo in cambios:
        if fuente.count(original) != 1:
            raise ValueError("La base de Ancla cambió en " + original.splitlines()[0])
        fuente=fuente.replace(original,nuevo)
    return fuente
