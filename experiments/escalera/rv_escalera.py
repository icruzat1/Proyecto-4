"""Cuatro tramos de 2.500 con niveles 16,14,10,5 y salidas confirmadas por retroceso."""
from estrategias import ROOT

PRIMER_TRAMO=1664
PASO=36
DATOS=1664
NOMBRE="es_profunda_igual_maximo_seguir"


def generar(umbral=0):
    base=(ROOT/"sw/trade_ancla.s").read_text()
    cuenta=base[base.index("contabilidad:\n"):base.index("\ndecidir:\n")]
    asequible=base[base.index("asequible:\n"):base.index("retornar:\n")]
    init="""# x1 SPI, x2 caja, x3 acciones, x5 máximo, x7 último tramo, x8 precio.
# Cada tramo tiene caja, acciones, modo, mínimo, máximo, entrada, nivel, objetivo y ganancia.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x5, x0, 0
    addi x13, x0, 0
    addi x7, x0, 1664
    addi x4, x7, 0
    addi x9, x0, 1250
    add x9, x9, x9
    addi x10, x0, 256
    addi x12, x0, 1808
iniciar_tramo:
    sw x9, 0(x4)
    sw x0, 4(x4)
    sw x0, 8(x4)
    sw x10, 12(x4)
    sw x0, 16(x4)
    sw x0, 20(x4)
    sw x0, 24(x4)
    sw x0, 28(x4)
    addi x4, x4, 36
    bne x4, x12, iniciar_tramo
    addi x9, x0, 2
    sw x9, 1696(x0)
    addi x9, x0, 3
    sw x9, 1732(x0)
    addi x9, x0, 5
    sw x9, 1768(x0)
    addi x9, x0, 8
    sw x9, 1804(x0)
    sw x0, 1908(x0)
    sw x0, 1912(x0)
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
    lw x9, 1908(x0)
    sw x8, 1908(x0)
    bne x9, x8, tomar_saldos
    beq x13, x0, publicar
tomar_saldos:
    addi x6, x2, 0
    addi x15, x3, 0
"""
    # En la confirmación del objetivo la cartera base se deja de consultar. Cada
    # venta emitida sigue el mismo camino de contabilidad del procesador.
    control=""
    if umbral:
        if umbral not in (16000,23500):
            raise ValueError(umbral)
        alto=(umbral+2048)//4096
        bajo=umbral-4096*alto
        control=f"""    lw x9, 1912(x0)
    bne x9, x0, liquidar_meta
    lui x4, {alto}
    addi x4, x4, {bajo}
    sub x4, x4, x2
    blt x3, x4, valorar
    jal x0, iniciar_cierre
valorar:
    addi x9, x8, 0
    addi x10, x0, 0
    addi x11, x0, 8
bit_precio:
    add x10, x10, x10
    andi x12, x9, 128
    beq x12, x0, otro_bit
    add x10, x10, x3
otro_bit:
    add x9, x9, x9
    addi x11, x11, -1
    bne x11, x0, bit_precio
    blt x10, x4, aplicar_tramo
iniciar_cierre:
    addi x9, x0, 1
    sw x9, 1912(x0)
liquidar_meta:
    addi x13, x0, 0
    beq x3, x0, publicar
    addi x10, x3, 0
    jal x0, codificar_venta
"""
    reglas="""aplicar_tramo:
    beq x15, x3, actualizar_techo
    lw x9, 0(x7)
    sub x10, x2, x6
    add x9, x9, x10
    sw x9, 0(x7)
    lw x9, 4(x7)
    bne x9, x0, saldo_tramo
    sw x8, 20(x7)
    add x10, x8, x8
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    lw x11, 32(x7)
sumar_prima:
    add x10, x10, x8
    addi x11, x11, -1
    bne x11, x0, sumar_prima
    sw x10, 28(x7)
saldo_tramo:
    sub x10, x3, x15
    add x9, x9, x10
    sw x9, 4(x7)
    bne x9, x0, actualizar_techo
    sw x0, 8(x7)
    addi x10, x0, 256
    sw x10, 12(x7)
    sw x0, 16(x7)
    sw x0, 20(x7)
actualizar_techo:
    add x6, x8, x8
    add x6, x6, x6
    add x6, x6, x6
    add x6, x6, x6
    blt x8, x5, buscar
    beq x8, x5, buscar
    addi x5, x8, 0
    sw x6, 1688(x0)
    add x10, x8, x8
    sub x11, x6, x10
    sw x11, 1724(x0)
    add x11, x10, x10
    add x11, x11, x11
    add x11, x11, x10
    sw x11, 1760(x0)
    add x11, x10, x10
    add x11, x11, x8
    sw x11, 1796(x0)
buscar:
    sw x0, 1900(x0)
    sw x0, 1904(x0)
    addi x4, x0, 1664
    addi x15, x0, 1808
leer_tramo:
    lw x10, 8(x4)
    bne x10, x0, estadio
    lw x9, 24(x4)
    blt x9, x6, siguiente_tramo
    addi x10, x0, 1
estadio:
    addi x9, x0, 1
    bne x9, x10, revisar_compra
    lw x9, 12(x4)
    blt x9, x8, comprobar_rebote
    addi x9, x8, 0
    sw x9, 12(x4)
comprobar_rebote:
    sub x11, x8, x9
    addi x12, x0, 2
    blt x11, x12, guardar_modo
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    addi x9, x9, -31
    blt x11, x9, guardar_modo
    addi x10, x0, 2
revisar_compra:
    addi x9, x0, 2
    bne x9, x10, revisar_venta
    lw x11, 0(x4)
    addi x12, x8, 5
    blt x11, x12, lleno
    blt x2, x12, lleno
    sw x4, 1900(x0)
    jal x0, revisar_venta
lleno:
    lw x11, 4(x4)
    beq x11, x0, guardar_modo
    addi x10, x0, 3
revisar_venta:
    lw x11, 4(x4)
    beq x11, x0, guardar_modo
    addi x9, x0, 4
    beq x9, x10, ordenar_venta
    lw x11, 28(x4)
    lw x9, 16(x4)
    blt x6, x11, retroceso
    blt x8, x9, retroceso
    addi x9, x8, 0
    sw x9, 16(x4)
retroceso:
    beq x9, x0, guardar_modo
    sub x11, x9, x8
    addi x12, x0, 2
    blt x11, x12, guardar_modo
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    lw x12, 20(x4)
    addi x12, x12, -31
    blt x11, x12, guardar_modo
    addi x10, x0, 4
ordenar_venta:
    sw x4, 1904(x0)
guardar_modo:
    sw x10, 8(x4)
siguiente_tramo:
    addi x4, x4, 36
    bne x4, x15, leer_tramo
    addi x13, x0, 0
    lw x7, 1904(x0)
    beq x7, x0, comprar_elegido
    lw x10, 4(x7)
codificar_venta:
    addi x11, x0, 63
    blt x10, x11, vender_pocas
    addi x13, x0, 191
    jal x0, publicar
vender_pocas:
    addi x13, x10, 128
    jal x0, publicar
comprar_elegido:
    lw x7, 1900(x0)
    beq x7, x0, publicar
    lw x9, 0(x7)
    blt x9, x2, cap_compra
    addi x9, x2, 0
cap_compra:
    addi x9, x9, -5
    addi x10, x0, 63
    jal x0, asequible
cantidad_orden:
    beq x11, x0, publicar
    addi x13, x11, 64
publicar:
    sw x13, 8(x1)
    jal x0, esperar
"""
    return init+cuenta+"\ndecidir:\n"+control+reglas+asequible+"""retornar:
    beq x13, x0, cantidad_orden
    jal x0, cantidad_ejecutada
"""
