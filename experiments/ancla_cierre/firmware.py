"""Genera la variante independiente desde el assembly de Ancla del repositorio."""
from candidato import ROOT

# x7 se conserva entre ticks. 0 opera, 1 vende al ritmo del SPI y 2 queda en caja.
# Para valorar las acciones se recorren los 8 bits del precio de mayor a menor.
# Comparar antes las acciones con el faltante evita multiplicaciones grandes.
CONTROL = """    addi x13, x0, 0
    addi x9, x0, 2
    beq x7, x9, actualizar_media
    beq x7, x0, comprobar_meta
    bne x3, x0, vender
    addi x7, x0, 0
    sw x0, 1048(x0)
comprobar_meta:
    bne x3, x0, valorar_cartera
    lui x4, 6
    addi x4, x4, -1576
    blt x2, x4, reglas_ancla
    addi x7, x0, 2
    jal x0, actualizar_media
valorar_cartera:
    lui x4, 6
    addi x4, x4, -1076
    sub x4, x4, x2
    blt x3, x4, calcular_valor
    jal x0, iniciar_liquidacion
calcular_valor:
    addi x9, x8, 0
    addi x10, x0, 0
    addi x11, x0, 8
bit_precio:
    add x10, x10, x10
    andi x12, x9, 128
    beq x12, x0, proximo_bit
    add x10, x10, x3
proximo_bit:
    add x9, x9, x9
    addi x11, x11, -1
    bne x11, x0, bit_precio
    blt x10, x4, reglas_ancla
iniciar_liquidacion:
    addi x7, x0, 1
    jal x0, vender
reglas_ancla:
"""


def generar():
    import re
    base = (ROOT / 'sw/trade_ancla.s').read_text(encoding='utf-8')
    if re.search(r'\bx7\b', base):
        raise ValueError('La base ya usa el registro de estado x7')
    init = '    sw x0, 1048(x0)\nesperar:'
    decision = 'decidir:\n    addi x13, x0, 0\n'
    if base.count(init) != 1 or base.count(decision) != 1:
        raise ValueError('Revisar la nueva disposición del programa Ancla')
    return base.replace(init, '    addi x7, x0, 0\n' + init).replace(decision, 'decidir:\n' + CONTROL)
