# Ensayo adicional: espera de 384 ticks, no reemplaza las versiones base.
# Swing v3.1 experimental: descuento tranquilo de 6. Original preservada.
# Swing30 v3. El máximo observado de la posición en x6 activa la salida por retroceso.
# Refuerza solo con precio estable o al alza. En modo tranquilo y tras 256 ticks,
# liquida la posición ordinaria si el avance sobre la primera compra es menor que 8.
# 1064: tick actual. 1068: tick de primera ejecución de la posición.
# 1072: primer tick habilitado para reingreso tranquilo después de liquidar.
# x1 SPI, x2 caja, x3 acciones, x4 orden pendiente; x5 precio anterior,
# x6 minimo sin acciones / maximo con acciones, x7 calentamiento, x8 precio.
# En RAM desde 0x400: cuenta mod 256, suma de cambios absolutos, modo, mínimo desde el descuento (0 = desarmado).
# 1040 / 1044: aperturas del bloque actual / anterior. 1048: precio ejecutado de compra.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x4, x0, 0
    lui x15, 0x80020
    addi x7, x0, 0
    addi x5, x0, 0
    addi x6, x0, 0
    sw x0, 1024(x0)
    sw x0, 1028(x0)
    sw x0, 1032(x0)
    sw x0, 1036(x0)
    sw x0, 1052(x0)
    sw x0, 1056(x0)
    sw x0, 1064(x0)
    sw x0, 1072(x0)
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
    lw x9, 1064(x0)
    addi x9, x9, 1
    sw x9, 1064(x0)
contabilidad:
    andi x9, x4, 63
    beq x9, x0, senal
    # Cada orden admite hasta 63 acciones. x12 guarda el valor de 8 acciones.
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
    andi x10, x4, 192
    addi x11, x0, 64
    beq x10, x11, compra_anterior
    addi x11, x0, 128
    beq x10, x11, venta_anterior
    jal x0, senal
compra_anterior:
    addi x10, x2, -5
    addi x11, x0, 0
compra_lotes:
    blt x9, x14, compra_bucle
    blt x10, x12, compra_bucle
    sub x10, x10, x12
    addi x11, x11, 8
    addi x9, x9, -8
    jal x0, compra_lotes
compra_bucle:
    beq x9, x0, compra_fin
    blt x10, x8, compra_fin
    sub x10, x10, x8
    addi x11, x11, 1
    addi x9, x9, -1
    jal x0, compra_bucle
compra_fin:
    beq x11, x0, senal
    add x3, x3, x11
    addi x2, x10, 0
    bne x3, x11, senal
    lw x9, 1064(x0)
    sw x9, 1068(x0)
    sw x8, 1048(x0)
    jal x0, cambio_posicion
venta_anterior:
    blt x3, x9, limitar_venta
    jal x0, venta_preparar
limitar_venta:
    addi x9, x3, 0
venta_preparar:
    beq x9, x0, senal
    addi x11, x9, 0
    addi x10, x2, 0
venta_lotes:
    blt x9, x14, venta_resto
    add x10, x10, x12
    addi x9, x9, -8
    jal x0, venta_lotes
venta_resto:
    beq x9, x0, venta_fin
venta_bucle:
    add x10, x10, x8
    addi x9, x9, -1
    bne x9, x0, venta_bucle
venta_fin:
    addi x14, x0, 5
    blt x10, x14, senal
    addi x2, x10, -5
    sub x3, x3, x11
    bne x3, x0, senal
    sw x0, 1056(x0)
    lw x9, 1064(x0)
    addi x9, x9, 128
    sw x9, 1072(x0)
cambio_posicion:
    addi x6, x8, 0
    sw x0, 1036(x0)
senal:
hw_update:
    sw x8, 0(x15)
hw_esperar:
    lw x10, 8(x15)
    andi x10, x10, 1
    bne x10, x0, hw_esperar
    lw x12, 4(x15)
hw_fin:
    addi x13, x0, 0
    bne x5, x0, medir
    addi x5, x8, 0
    addi x6, x8, 0
    sw x8, 1040(x0)
medir:
    # La orden anterior ya se ejecutó. Guardar el cambio absoluto en x4 hasta decidir.
    sub x4, x8, x5
    blt x4, x0, negativo
    jal x0, acumular
negativo:
    sub x4, x0, x4
acumular:
    lw x11, 1028(x0)
    add x11, x11, x4
    lw x9, 1024(x0)
    bne x9, x0, contar
    lw x14, 1040(x0)
    sw x14, 1044(x0)
    sw x8, 1040(x0)
contar:
    addi x9, x9, 1
    andi x9, x9, 255
    sw x9, 1024(x0)
    bne x9, x0, guardar_recorrido
    addi x10, x0, 320
    addi x14, x0, 0
    blt x11, x10, guardar_modo
    addi x14, x0, 1
guardar_modo:
    sw x14, 1032(x0)
    addi x11, x0, 0
guardar_recorrido:
    sw x11, 1028(x0)
    beq x3, x0, minimo
    blt x6, x8, pivote
    jal x0, preparar
minimo:
    blt x8, x6, pivote
    jal x0, preparar
pivote:
    addi x6, x8, 0
preparar:
    addi x14, x0, 64
    blt x7, x14, calentamiento
escalar:
decidir:
    addi x11, x0, 32
    blt x4, x11, pausa_leer
    addi x10, x0, 5
    sw x10, 1052(x0)
pausa_leer:
    lw x10, 1052(x0)
    beq x10, x0, pausa_lista
    addi x10, x10, -1
    sw x10, 1052(x0)
    addi x13, x0, 1
pausa_lista:
    sw x13, 1060(x0)
    addi x13, x0, 0
    beq x3, x0, modo
    lw x10, 1056(x0)
    bne x10, x0, vender

    lw x10, 1048(x0)
    addi x11, x0, 76
    blt x11, x10, stop_ordinario
    addi x10, x10, 64
    blt x8, x10, refuerzo
    jal x0, vender
stop_ordinario:
    # Tras ganar 16 por acción, empieza a liquidar si el precio cede 8 desde el máximo.
    addi x11, x10, 16
    blt x6, x11, stop_por_perdida
    addi x11, x6, -8
    blt x11, x8, stop_por_perdida
    jal x0, vender
stop_por_perdida:
    addi x10, x10, -20
    blt x10, x8, modo
    jal x0, vender
modo:
    lw x9, 1032(x0)
    beq x9, x0, tranquilo
    sw x0, 1036(x0)
    beq x3, x0, seguir_subida
    addi x10, x0, 240
    blt x8, x10, comprobar_retroceso
    jal x0, vender
comprobar_retroceso:
    addi x10, x0, 16
    blt x10, x8, retroceso
    jal x0, refuerzo
retroceso:
    addi x10, x6, -24
    blt x10, x8, refuerzo
    jal x0, vender
seguir_subida:
    addi x10, x0, 240
    blt x8, x10, comprobar_piso
    jal x0, publicar
comprobar_piso:
    addi x10, x0, 16
    blt x10, x8, comprobar_subida
    jal x0, comprar
comprobar_subida:
    addi x10, x6, 24
    blt x8, x10, publicar
    jal x0, comprar
tranquilo:
    beq x3, x0, buscar_rebote
    lw x10, 1048(x0)
    addi x11, x10, 8
    blt x8, x11, posicion_sin_avance
    addi x10, x10, 12
    blt x8, x10, refuerzo
    addi x11, x0, 512
    blt x12, x11, refuerzo
    jal x0, vender
posicion_sin_avance:
    lw x10, 1068(x0)
    addi x10, x10, 384
    lw x11, 1064(x0)
    blt x11, x10, refuerzo
    jal x0, vender
buscar_rebote:
    blt x12, x0, bajo_media
    jal x0, desarmar
bajo_media:
    lw x11, 1036(x0)
    beq x11, x0, comprobar_descuento
    blt x8, x11, guardar_minimo
    addi x10, x11, 3
    blt x8, x10, publicar
    blt x5, x8, comprobar_tendencia
    jal x0, publicar
comprobar_tendencia:
    lw x10, 1044(x0)
    addi x10, x10, -16
    blt x10, x8, comprar
    jal x0, desarmar
comprobar_descuento:
    addi x10, x0, -384
    blt x10, x12, publicar
guardar_minimo:
    sw x8, 1036(x0)
    jal x0, publicar
refuerzo:
    addi x10, x0, 63
    beq x3, x10, refuerzo_precio
    addi x10, x0, 126
    beq x3, x10, refuerzo_precio
    addi x10, x0, 189
    bne x3, x10, publicar
refuerzo_precio:
    blt x8, x5, publicar
    lw x10, 1060(x0)
    bne x10, x0, publicar
    lw x10, 1048(x0)
    blt x8, x10, publicar
    addi x10, x10, 4
    blt x10, x8, publicar
    add x10, x8, x8
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    addi x10, x10, 5
    blt x2, x10, publicar
    addi x13, x0, 127
    jal x0, publicar
comprar:
    lw x10, 1032(x0)
    bne x10, x0, compra_habilitada
    lw x10, 1072(x0)
    lw x11, 1064(x0)
    blt x11, x10, desarmar
compra_habilitada:
    lw x10, 1060(x0)
    bne x10, x0, desarmar
    addi x13, x0, 127
desarmar:
    sw x0, 1036(x0)
    jal x0, publicar
vender:
    addi x10, x0, 1
    sw x10, 1056(x0)
    addi x10, x0, 63
    blt x3, x10, vender_cantidad
    addi x13, x0, 191
    jal x0, publicar
vender_cantidad:
    addi x13, x3, 128
    jal x0, publicar
calentamiento:
    addi x7, x7, 1
    jal x0, enviar
publicar:
    bne x3, x0, enviar
    addi x10, x0, 76
    blt x10, x8, enviar
    lw x10, 1060(x0)
    bne x10, x0, enviar
    addi x13, x0, 127
enviar:
    addi x5, x8, 0
    addi x4, x13, 0
    sw x13, 8(x1)
    jal x0, esperar
