# Giro32-R independiente en Espino RV32E. Solo recibe precios SPI y emite una orden.
# x2 caja, x3 acciones, x4 anterior, x5 fase 0..31, x6 apertura, x7 mínimo,
# x8 precio, x13 orden pendiente, x14 máximo. RAM: extremos cerrados,
# régimen (1 bajista, 2 alcista), entrada pagada y máximo desde la compra (1040). Máximo un lote.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x4, x0, 0
    addi x5, x0, 0
    addi x6, x0, 0
    addi x7, x0, 255
    addi x14, x0, 0
    addi x13, x0, 0
    sw x0, 1024(x0)
    sw x0, 1028(x0)
    sw x0, 1032(x0)
    sw x0, 1036(x0)
    sw x0, 1040(x0)
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
    andi x9, x13, 63
    beq x9, x0, extremos
    andi x10, x13, 128
    bne x10, x0, venta
    addi x10, x2, -5
    addi x11, x0, 0
asequible:
    beq x9, x0, fin_compra
    blt x10, x8, fin_compra
    sub x10, x10, x8
    addi x11, x11, 1
    addi x9, x9, -1
    jal x0, asequible
fin_compra:
    beq x11, x0, extremos
    addi x2, x10, 0
    add x3, x3, x11
    sw x8, 1036(x0)
    sw x8, 1040(x0)
    jal x0, extremos
venta:
    addi x10, x2, 0
    addi x11, x9, 0
ingreso:
    beq x9, x0, fin_venta
    add x10, x10, x8
    addi x9, x9, -1
    jal x0, ingreso
fin_venta:
    addi x9, x0, 5
    blt x10, x9, extremos
    addi x2, x10, -5
    sub x3, x3, x11
extremos:
    bne x5, x0, minimo
    addi x6, x8, 0
minimo:
    blt x7, x8, maximo
    addi x7, x8, 0
maximo:
    blt x8, x14, decidir
    addi x14, x8, 0
decidir:
    addi x13, x0, 0
    lw x9, 1032(x0)
    bne x3, x0, salida
    addi x10, x0, 1
    bne x9, x10, actualizar
    blt x4, x8, comprobar_rebote
    jal x0, actualizar
comprobar_rebote:
    lw x10, 1024(x0)
    blt x10, x7, margen_rebote
    addi x10, x7, 0
margen_rebote:
    addi x10, x10, 3
    blt x8, x10, actualizar
    addi x13, x0, 127
    jal x0, actualizar
salida:
    lw x11, 1040(x0)
    blt x8, x11, stop_inicial
    addi x11, x8, 0
    sw x11, 1040(x0)
stop_inicial:
    lw x10, 1036(x0)
    addi x12, x10, -12
    blt x12, x8, proteger
    jal x0, vender
proteger:
    addi x12, x10, 24
    blt x11, x12, comprobar_ganancia
    addi x12, x11, -12
    blt x12, x8, comprobar_ganancia
    jal x0, vender
comprobar_ganancia:
    addi x12, x10, 16
    blt x8, x12, actualizar
    addi x10, x0, 2
    bne x9, x10, actualizar
    blt x8, x4, comprobar_retroceso
    jal x0, actualizar
comprobar_retroceso:
    lw x10, 1028(x0)
    blt x14, x10, margen_retroceso
    addi x10, x14, 0
margen_retroceso:
    addi x11, x8, 3
    blt x10, x11, actualizar
vender:
    addi x13, x3, 128
actualizar:
    addi x9, x0, 31
    bne x5, x9, siguiente
    sw x7, 1024(x0)
    sw x14, 1028(x0)
    sub x9, x14, x7
    addi x10, x0, 8
    addi x12, x0, 0
    blt x9, x10, cerrar
    sub x11, x8, x6
    add x11, x11, x11
    blt x11, x9, comprobar_baja
    addi x12, x0, 2
    jal x0, cerrar
comprobar_baja:
    sub x11, x0, x11
    blt x11, x9, cerrar
    addi x12, x0, 1
cerrar:
    sw x12, 1032(x0)
    addi x7, x0, 255
    addi x14, x0, 0
    addi x5, x0, 0
    jal x0, publicar
siguiente:
    addi x5, x5, 1
publicar:
    addi x4, x8, 0
    sw x13, 8(x1)
    jal x0, esperar
