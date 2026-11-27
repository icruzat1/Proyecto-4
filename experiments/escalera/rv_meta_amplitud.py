"""Emite el cierre de toda la posición sobre la imagen original de Amplitud."""
from rv_amplitud import generar as amplitud


def generar():
    fuente=amplitud()
    comienzo="    sw x0, 1816(x0)\nesperar:"
    assert fuente.count(comienzo)==1
    fuente=fuente.replace(comienzo,"    sw x0, 1896(x0)\n"+comienzo)
    punto="decidir:\n    addi x13, x0, 0\n"
    assert fuente.count(punto)==1
    return fuente.replace(punto,"""decidir:
    addi x13, x0, 0
    lw x9, 1896(x0)
    bne x9, x0, liquidar_objetivo
    lui x4, 4
    addi x4, x4, -384
    sub x4, x4, x2
    blt x3, x4, valorar_objetivo
    jal x0, marcar_objetivo
valorar_objetivo:
    addi x9, x8, 0
    addi x10, x0, 0
    addi x11, x0, 8
bit_objetivo:
    add x10, x10, x10
    andi x12, x9, 128
    beq x12, x0, siguiente_objetivo
    add x10, x10, x3
siguiente_objetivo:
    add x9, x9, x9
    addi x11, x11, -1
    bne x11, x0, bit_objetivo
    blt x10, x4, amplitud_normal
marcar_objetivo:
    addi x9, x0, 1
    sw x9, 1896(x0)
liquidar_objetivo:
    beq x3, x0, emitir_adaptada
    addi x13, x0, 191
    addi x10, x0, 63
    blt x10, x3, emitir_adaptada
    addi x13, x3, 128
    jal x0, emitir_adaptada
amplitud_normal:
""")
