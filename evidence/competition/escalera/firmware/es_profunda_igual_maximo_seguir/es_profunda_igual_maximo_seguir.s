# x1 SPI, x2 caja, x3 acciones, x5 máximo, x7 último tramo, x8 precio.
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
contabilidad:
    andi x10, x13, 63
    beq x10, x0, decidir
    andi x9, x13, 128
    bne x9, x0, venta_previa
    addi x9, x2, -5
    jal x0, asequible
cantidad_ejecutada:
    beq x11, x0, decidir
    addi x2, x9, 0
    add x3, x3, x11
    jal x0, decidir
venta_previa:
    # La orden anterior estaba limitada a las acciones disponibles.
    addi x4, x2, 0
    addi x11, x10, 0
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
vender_ocho:
    blt x10, x14, vender_uno
    add x4, x4, x12
    addi x10, x10, -8
    jal x0, vender_ocho
vender_uno:
    beq x10, x0, venta_fin
    add x4, x4, x8
    addi x10, x10, -1
    jal x0, vender_uno
venta_fin:
    addi x14, x0, 5
    blt x4, x14, decidir
    addi x2, x4, -5
    sub x3, x3, x11
decidir:
aplicar_tramo:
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
asequible:
    addi x11, x0, 0
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
lote_ocho:
    blt x10, x14, lote_uno
    blt x9, x12, lote_uno
    sub x9, x9, x12
    addi x11, x11, 8
    addi x10, x10, -8
    jal x0, lote_ocho
lote_uno:
    beq x10, x0, retornar
    blt x9, x8, retornar
    sub x9, x9, x8
    addi x11, x11, 1
    addi x10, x10, -1
    jal x0, lote_uno
retornar:
    beq x13, x0, cantidad_orden
    jal x0, cantidad_ejecutada
