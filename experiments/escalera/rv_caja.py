"""Protege saldo confirmado después de que Amplitud propone su orden."""
from rv_amplitud import generar as amplitud


def generar():
    fuente = amplitud()
    inicio = "    sw x0, 1816(x0)\nesperar:"
    assert fuente.count(inicio) == 1
    fuente = fuente.replace(inicio, "    sw x0, 1896(x0)\n    sw x0, 1900(x0)\n" + inicio)
    punto = "emitir_adaptada:\n    sw x13, 8(x1)"
    assert fuente.count(punto) == 1
    return fuente.replace(punto, """emitir_adaptada:
    # x14 es el piso confirmado y x15 la siguiente reserva en ejecución.
    lw x14, 1896(x0)
    lw x15, 1900(x0)
    bne x15, x0, reunir_efectivo
    lui x9, 4
    addi x9, x9, -384
    lui x15, 4
    addi x15, x15, -734
    beq x14, x0, comprobar_patrimonio
    lui x15, 6
    addi x15, x15, -1526
    beq x14, x15, limitar_excedente
    lui x9, 6
    addi x9, x9, -1076
comprobar_patrimonio:
    sub x4, x9, x2
    blt x3, x4, valorar_acciones
    jal x0, iniciar_reserva
valorar_acciones:
    addi x9, x8, 0
    addi x10, x0, 0
    addi x11, x0, 8
bit_patrimonio:
    add x10, x10, x10
    andi x12, x9, 128
    beq x12, x0, siguiente_bit_precio
    add x10, x10, x3
siguiente_bit_precio:
    add x9, x9, x9
    addi x11, x11, -1
    bne x11, x0, bit_patrimonio
    blt x10, x4, limitar_excedente
iniciar_reserva:
    sw x15, 1900(x0)
reunir_efectivo:
    blt x2, x15, vender_para_piso
    sw x15, 1896(x0)
    addi x14, x15, 0
    jal x0, terminar_intento
vender_para_piso:
    bne x3, x0, dimensionar_venta
terminar_intento:
    sw x0, 1900(x0)
    jal x0, limitar_excedente
dimensionar_venta:
    sub x9, x15, x2
    addi x9, x9, 5
    addi x11, x0, 63
    blt x11, x3, dividir_faltante
    addi x11, x3, 0
dividir_faltante:
    addi x10, x0, 0
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
venta_por_ocho:
    addi x4, x11, -8
    blt x4, x0, venta_por_unidad
    blt x9, x12, venta_por_unidad
    sub x9, x9, x12
    addi x10, x10, 8
    addi x11, x11, -8
    jal x0, venta_por_ocho
venta_por_unidad:
    beq x11, x0, proponer_venta
    blt x0, x9, agregar_unidad
    jal x0, proponer_venta
agregar_unidad:
    sub x9, x9, x8
    addi x10, x10, 1
    addi x11, x11, -1
    jal x0, venta_por_unidad
proponer_venta:
    addi x13, x10, 128
limitar_excedente:
    beq x14, x0, emitir_caja
    beq x13, x0, emitir_caja
    andi x11, x13, 63
    sub x9, x2, x14
    addi x9, x9, -5
    andi x4, x13, 128
    beq x4, x0, limitar_recompra
    add x9, x9, x11
    blt x9, x0, suprimir_orden
    jal x0, emitir_caja
limitar_recompra:
    addi x10, x0, 0
    addi x12, x0, 2040
compra_por_ocho:
    addi x4, x11, -8
    blt x4, x0, compra_por_unidad
    blt x9, x12, compra_por_unidad
    sub x9, x9, x12
    addi x10, x10, 8
    addi x11, x11, -8
    jal x0, compra_por_ocho
compra_por_unidad:
    addi x12, x0, 255
    beq x11, x0, proponer_compra
    blt x9, x12, proponer_compra
    sub x9, x9, x12
    addi x10, x10, 1
    addi x11, x11, -1
    jal x0, compra_por_unidad
proponer_compra:
    beq x10, x0, suprimir_orden
    addi x13, x10, 64
    jal x0, emitir_caja
suprimir_orden:
    addi x13, x0, 0
emitir_caja:
    sw x13, 8(x1)""")
