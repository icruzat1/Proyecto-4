# Canal experimental. x2 cuenta tramas, x8 precio, x4 orden.
# x5/x6 mínimos de bloques de 256, x3/x9 aperturas de bloques de 1024.
.text
.global _start
_start:
    lui x1, 0x80010
    addi x2, x0, 0
    addi x4, x0, 0
    addi x7, x0, 0
    lui x10, 2
    addi x10, x10, 1808
    sw x10, 1984(x0)
    sw x0, 1988(x0)
    sw x0, 1992(x0)
esperar:
    lw x10, 0(x1)
    andi x10, x10, 1
    beq x10, x0, esperar
    lw x8, 4(x1)
    # Ejecutar la orden emitida un tick antes, a este precio.
    lw x10, 1984(x0)
    lw x11, 1988(x0)
    andi x12, x4, 63
    beq x12, x0, valorar
    andi x13, x4, 192
    addi x14, x0, 64
    beq x13, x14, comprar
    blt x12, x11, vender
    addi x12, x11, 0
vender:
    beq x12, x0, valorar
    addi x14, x10, 0
    addi x15, x12, 0
ingresar:
    add x14, x14, x8
    addi x15, x15, -1
    bne x15, x0, ingresar
    addi x14, x14, -5
    blt x14, x0, valorar
    addi x10, x14, 0
    sub x11, x11, x12
    jal x0, guardar
comprar:
    addi x14, x10, -5
    addi x15, x0, 0
comprar_lote:
    blt x14, x8, compra_fin
    sub x14, x14, x8
    addi x15, x15, 1
    blt x15, x12, comprar_lote
compra_fin:
    beq x15, x0, valorar
    add x11, x11, x15
    addi x10, x14, 0
guardar:
    sw x10, 1984(x0)
    sw x11, 1988(x0)
valorar:
    lw x12, 1992(x0)
    bne x12, x0, reserva
    # Multiplicar las acciones por los ocho bits del precio, con sumas.
    addi x13, x0, 0
    andi x14, x8, 128
    beq x14, x0, bit_128
    add x13, x13, x11
bit_128:
    add x13, x13, x13
    andi x14, x8, 64
    beq x14, x0, bit_64
    add x13, x13, x11
bit_64:
    add x13, x13, x13
    andi x14, x8, 32
    beq x14, x0, bit_32
    add x13, x13, x11
bit_32:
    add x13, x13, x13
    andi x14, x8, 16
    beq x14, x0, bit_16
    add x13, x13, x11
bit_16:
    add x13, x13, x13
    andi x14, x8, 8
    beq x14, x0, bit_8
    add x13, x13, x11
bit_8:
    add x13, x13, x13
    andi x14, x8, 4
    beq x14, x0, bit_4
    add x13, x13, x11
bit_4:
    add x13, x13, x13
    andi x14, x8, 2
    beq x14, x0, bit_2
    add x13, x13, x11
bit_2:
    add x13, x13, x13
    andi x14, x8, 1
    beq x14, x0, bit_1
    add x13, x13, x11
bit_1:
    add x13, x13, x10
    lui x14, 2
    addi x14, x14, -192
    blt x14, x13, calcular_canal
    addi x12, x0, 2
reserva:
    # Estado 1: esperar/comprar a 1–2. Estado 2: liquidar por lotes.
    beq x11, x0, reserva_vacia
    addi x14, x0, 18
    blt x8, x14, reserva_decidir
    addi x12, x0, 2
    jal x0, reserva_decidir
reserva_vacia:
    addi x12, x0, 1
reserva_decidir:
    sw x12, 1992(x0)
    addi x4, x0, 0
    addi x14, x0, 2
    beq x12, x14, reserva_venta
    blt x14, x8, publicar
    addi x4, x0, 127
    jal x0, publicar
reserva_venta:
    addi x4, x0, 191
    addi x14, x0, 63
    blt x14, x11, publicar
    addi x4, x11, 128
publicar:
    addi x13, x4, 0
    sw x13, 8(x1)
    addi x2, x2, 1
    jal x0, esperar
