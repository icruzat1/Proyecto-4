"""Firmware experimental de cada alternativa. Reutiliza la contabilidad de Ancla en RV32E."""
from politicas import ROOT


def retencion():
    base = (ROOT/"sw/trade_ancla.s").read_text(encoding="utf-8")
    arranque = "    sw x0, 1048(x0)\nesperar:"
    assert base.count(arranque)==1 and base.count("    sw x13, 8(x1)")==1
    base = base.replace(arranque, """    sw x0, 1072(x0)
    sw x0, 1076(x0)
    sw x0, 1080(x0)
"""+arranque)
    # El registro x10 ya se guardó en publicar. La comparación considera el
    # redondeo hacia abajo de origen/16 y (máximo-origen)/2, sin usar división.
    filtro = """    lw x9, 1048(x0)
    bne x9, x0, reiniciar_retencion
    beq x3, x0, reiniciar_retencion
    lw x9, 1072(x0)
    bne x9, x0, seguir_maximo
    andi x11, x13, 128
    beq x11, x0, emitir_spi
    sw x8, 1072(x0)
    sw x8, 1076(x0)
    jal x0, retener
seguir_maximo:
    lw x10, 1076(x0)
    blt x8, x10, evaluar_retroceso
    sw x8, 1076(x0)
    addi x10, x8, 0
evaluar_retroceso:
    lw x11, 1080(x0)
    bne x11, x0, vender_retenidas
    sub x11, x10, x8
    addi x12, x0, 2
    blt x11, x12, retener
    add x12, x11, x11
    sub x14, x10, x9
    addi x14, x14, -1
    blt x12, x14, retener
    add x12, x12, x12
    add x12, x12, x12
    add x12, x12, x12
    addi x9, x9, -15
    blt x12, x9, retener
    addi x14, x0, 1
    sw x14, 1080(x0)
vender_retenidas:
    addi x13, x0, 191
    addi x12, x0, 63
    blt x12, x3, emitir_spi
    addi x13, x3, 128
    jal x0, emitir_spi
retener:
    addi x13, x0, 0
    jal x0, emitir_spi
reiniciar_retencion:
    sw x0, 1072(x0)
    sw x0, 1076(x0)
    sw x0, 1080(x0)
emitir_spi:
"""
    return base.replace("    sw x13, 8(x1)",filtro+"    sw x13, 8(x1)")


def oscilador():
    base = (ROOT/"sw/trade_ancla.s").read_text(encoding="utf-8")
    cuenta = base[base.index("contabilidad:\n"):base.index("\ndecidir:\n")]
    lotes = base[base.index("asequible:\n"):]
    return """# Oscilador. x5 referencia, x6 error, x7 modo, x15 entrada.
# Se entra con descuento de 8, se sale a +16 o -64 respecto del primer fill.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x5, x0, 0
    addi x6, x0, 0
    addi x7, x0, 0
    addi x13, x0, 0
    addi x15, x0, 0
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
    bne x5, x0, contabilidad
    addi x5, x8, 0
"""+cuenta+"""
decidir:
    addi x13, x0, 0
    addi x9, x0, 2
    bne x7, x9, preparar_entrada
    bne x3, x0, ajustar_referencia
    addi x7, x0, 0
    addi x15, x0, 0
preparar_entrada:
    bne x7, x0, seguir_posicion
    addi x9, x5, -8
    blt x9, x8, ajustar_referencia
    addi x7, x0, 1
seguir_posicion:
    beq x3, x0, ajustar_referencia
    bne x15, x0, limites
    addi x15, x8, 0
limites:
    addi x9, x15, 16
    blt x8, x9, perdida
    jal x0, iniciar_salida
perdida:
    addi x9, x15, -64
    blt x9, x8, ajustar_referencia
iniciar_salida:
    addi x7, x0, 2
ajustar_referencia:
    sub x9, x8, x5
    add x6, x6, x9
    addi x9, x0, 64
    blt x6, x9, negativo
    addi x6, x6, -64
    addi x5, x5, 1
    jal x0, actuar
negativo:
    addi x9, x0, -64
    blt x9, x6, actuar
    addi x6, x6, 64
    addi x5, x5, -1
actuar:
    beq x7, x0, emitir
    addi x9, x0, 1
    bne x7, x9, vender
    addi x9, x2, -5
    addi x10, x0, 63
    jal x0, asequible
cantidad_orden:
    beq x11, x0, emitir
    addi x13, x11, 64
    jal x0, emitir
vender:
    beq x3, x0, emitir
    addi x10, x0, 63
    blt x3, x10, venta_final
    addi x13, x0, 191
    jal x0, emitir
venta_final:
    addi x13, x3, 128
emitir:
    sw x13, 8(x1)
    jal x0, esperar
"""+lotes
