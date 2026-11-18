# Canal experimental. x2 cuenta tramas, x8 precio, x4 orden.
# x5/x6 mínimos de bloques de 256, x3/x9 aperturas de bloques de 1024.
.text
.global _start
_start:
    lui x1, 0x80010
    addi x2, x0, 0
    addi x4, x0, 0
    addi x7, x0, 0
esperar:
    lw x10, 0(x1)
    andi x10, x10, 1
    beq x10, x0, esperar
    lw x8, 4(x1)
    jal x0, calcular_canal
publicar:
    addi x13, x4, 0
    sw x13, 8(x1)
    addi x2, x2, 1
    jal x0, esperar
