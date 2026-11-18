# Señal compartida. x8 precio, x2 tick, x4 orden previa.
calcular_canal:
    bne x7, x0, bloques
    addi x5, x8, 0
    addi x3, x8, 0
    addi x7, x0, 1
bloques:
    andi x10, x2, 255
    bne x10, x0, minimo
    addi x6, x5, 0
    addi x5, x8, 0
    andi x10, x2, 1023
    bne x10, x0, minimo
    addi x9, x3, 0
    addi x3, x8, 0
minimo:
    blt x5, x8, distancia
    addi x5, x8, 0
distancia:
    addi x10, x5, 0
    blt x5, x6, diferencias
    addi x10, x6, 0
diferencias:
    sub x10, x8, x10
    sub x14, x8, x9
    addi x11, x0, 896
    addi x12, x0, 1024
fila:
    lw x13, 0(x11)
    blt x13, x10, siguiente_fila
    addi x11, x0, 960
columna:
    lw x13, 0(x11)
    blt x13, x14, siguiente_columna
    lw x13, 0(x12)
    beq x13, x0, publicar
    addi x4, x13, 0
    jal x0, publicar
siguiente_fila:
    addi x11, x11, 4
    addi x12, x12, 64
    jal x0, fila
siguiente_columna:
    addi x11, x11, 4
    addi x12, x12, 4
    jal x0, columna
