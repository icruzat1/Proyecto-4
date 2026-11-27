# Rango de cuatro bloques de 256 ticks. RAM 1024--1036: máximos, 1044--1056: mínimos.
# 1040: precio de la primera compra. 1060 y 1064: techo y suelo anteriores.
# 1068: posición objetivo. Las decisiones de un tick se ejecutan al siguiente.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x5, x0, 0
    addi x6, x0, 256
    addi x7, x0, 0
    addi x13, x0, 0
    addi x15, x0, 0
    sw x0, 1040(x0)
    sw x0, 1060(x0)
    sw x0, 1064(x0)
    sw x0, 1068(x0)
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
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
    bne x3, x0, acumular_acciones
    sw x8, 1040(x0)
acumular_acciones:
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
    lw x9, 1060(x0)
    lw x10, 1064(x0)
    sub x11, x9, x10
    addi x14, x0, 4
    blt x11, x14, extremos
    sub x12, x8, x10
    add x12, x12, x12
    add x12, x12, x12
    blt x11, x12, evaluar_venta
    addi x14, x0, 1
    sw x14, 1068(x0)
    jal x0, extremos
evaluar_venta:
    sub x12, x9, x8
    add x12, x12, x12
    add x12, x12, x12
    blt x11, x12, extremos
    beq x3, x0, salir
    lw x12, 1040(x0)
    addi x14, x12, 2
    blt x8, x14, deterioro
    jal x0, salir
deterioro:
    add x11, x11, x11
    add x11, x11, x8
    blt x11, x12, salir
    jal x0, extremos
salir:
    sw x0, 1068(x0)
extremos:
    blt x8, x5, revisar_minimo
    addi x5, x8, 0
revisar_minimo:
    blt x6, x8, contador
    addi x6, x8, 0
contador:
    addi x7, x7, 1
    addi x9, x0, 256
    bne x7, x9, emitir
    addi x7, x0, 0
    addi x9, x0, 1024
    addi x10, x0, 1036
desplazar:
    lw x11, 4(x9)
    sw x11, 0(x9)
    lw x11, 24(x9)
    sw x11, 20(x9)
    addi x9, x9, 4
    bne x9, x10, desplazar
    sw x5, 1036(x0)
    sw x6, 1056(x0)
    addi x5, x0, 0
    addi x6, x0, 256
    addi x9, x0, 4
    beq x15, x9, preparar_limites
    addi x15, x15, 1
    bne x15, x9, emitir
preparar_limites:
    addi x9, x0, 1024
    addi x10, x0, 1040
    addi x11, x0, 0
    addi x12, x0, 256
leer_limites:
    lw x14, 0(x9)
    blt x14, x11, minimo_cuatro
    addi x11, x14, 0
minimo_cuatro:
    lw x14, 20(x9)
    blt x12, x14, siguiente
    addi x12, x14, 0
siguiente:
    addi x9, x9, 4
    bne x9, x10, leer_limites
    sw x11, 1060(x0)
    sw x12, 1064(x0)
emitir:
    addi x13, x0, 0
    lw x9, 1068(x0)
    beq x9, x0, vender
    addi x9, x2, -5
    addi x10, x0, 63
    jal x0, asequible
cantidad_orden:
    beq x11, x0, publicar
    addi x13, x11, 64
    jal x0, publicar
vender:
    beq x3, x0, publicar
    addi x10, x0, 63
    blt x3, x10, venta_parcial
    addi x13, x0, 191
    jal x0, publicar
venta_parcial:
    addi x13, x3, 128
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
