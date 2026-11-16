# Pochoco Trader: reversion, ventana previa 64, umbral 8, posicion objetivo 16.
# Sin MUL/DIV/shifts. Código <0x400; ring64 palabras en 0x400..0x4ff.
# x1 SPI, x2 caja, x3 acciones, x4 orden pendiente, x5 puntero circular,
# x6 suma, x7 precios de calentamiento, x8 precio; x9..x15 temporales.
# Cada precio ejecuta contablemente la orden anterior antes de decidir.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x4, x0, 0
    addi x5, x0, 1024
    addi x6, x0, 0
    addi x7, x0, 0
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
contabilidad:
    andi x9, x4, 63
    beq x9, x0, senal
    andi x10, x4, 192
    addi x11, x0, 64
    beq x10, x11, compra_anterior
    addi x11, x0, 128
    beq x10, x11, venta_anterior
    jal x0, senal
compra_anterior:
    addi x10, x2, -5
    addi x11, x0, 0
compra_bucle:
    beq x9, x0, compra_fin
    blt x10, x8, compra_fin
    sub x10, x10, x8
    addi x3, x3, 1
    addi x11, x11, 1
    addi x9, x9, -1
    jal x0, compra_bucle
compra_fin:
    beq x11, x0, senal
    addi x2, x10, 0
    jal x0, senal
venta_anterior:
    blt x3, x9, limitar_venta
    jal x0, venta_preparar
limitar_venta:
    addi x9, x3, 0
venta_preparar:
    beq x9, x0, senal
    addi x11, x9, 0
    addi x10, x2, 0
venta_bucle:
    add x10, x10, x8
    addi x9, x9, -1
    bne x9, x0, venta_bucle
    addi x14, x0, 5
    blt x10, x14, senal
    addi x2, x10, -5
    sub x3, x3, x11
senal:
    addi x13, x0, 0
    addi x14, x0, 64
    blt x7, x14, calentamiento
escalar:
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    add x12, x12, x12
    add x12, x12, x12
    add x12, x12, x12
    sub x12, x12, x6
decidir:
    addi x10, x12, 512
    blt x0, x10, probar_venta
    addi x9, x0, 16
    sub x9, x9, x3
    beq x9, x0, ventana_llena
    addi x13, x9, 64
    jal x0, ventana_llena
probar_venta:
    addi x10, x0, 512
    blt x12, x10, ventana_llena
    beq x3, x0, ventana_llena
    addi x13, x3, 128
ventana_llena:
    lw x10, 0(x5)
    sub x6, x6, x10
    jal x0, ventana_actualizar
calentamiento:
    addi x7, x7, 1
ventana_actualizar:
    add x6, x6, x8
    sw x8, 0(x5)
    addi x5, x5, 4
    addi x14, x0, 1280
    bne x5, x14, publicar
    addi x5, x0, 1024
publicar:
    addi x4, x13, 0
    sw x13, 8(x1)
    jal x0, esperar
