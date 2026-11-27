# Ancla, Espino RV32E. x1 SPI; x2 caja; x3 acciones; x13 orden previa;
# x5 media lenta entera; x6 precio inicial; x8 precio.
# RAM: 1024 error acumulado; 1048 modo normal, acumulación o liquidación.
.text
.global _start
_start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x13, x0, 0
    addi x6, x0, 0
    sw x0, 1712(x0)
    sw x0, 1716(x0)
    addi x7, x0, 0
    addi x15, x0, 0
    sw x0, 1724(x0)
    sw x0, 1728(x0)
    sw x0, 1732(x0)
    sw x0, 1740(x0)
    sw x0, 1744(x0)
esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, esperar
    lw x8, 4(x1)
    bne x6, x0, contabilidad
    addi x6, x8, 0
    addi x5, x8, 0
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
    addi x13, x0, 0
    addi x4, x0, 0
    addi x7, x7, 1
    addi x10, x0, 128
    blt x7, x10, seis_fin
    addi x7, x0, 0
    lw x9, 1732(x0)
    lw x14, 1728(x0)
    addi x10, x0, 32
    beq x14, x10, seis_votos
    addi x14, x14, 1
    sw x14, 1728(x0)
    jal x0, seis_guardar
seis_votos:
    addi x11, x0, 0
    addi x14, x0, 4
seis_leer:
    sub x10, x9, x14
    andi x10, x10, 124
    lw x12, 1536(x10)
    sub x12, x8, x12
    addi x4, x0, 2
    blt x12, x4, seis_negativo
    addi x11, x11, 1
    jal x0, seis_avanzar
seis_negativo:
    addi x4, x0, -2
    blt x4, x12, seis_avanzar
    addi x11, x11, -1
seis_avanzar:
    add x14, x14, x14
    addi x4, x0, 129
    blt x14, x4, seis_leer
    addi x4, x0, 0
    addi x12, x0, 4
    blt x11, x12, seis_no_sube
    addi x10, x0, 1
    jal x0, seis_signo
seis_no_sube:
    addi x10, x0, 0
    addi x12, x0, -4
    blt x12, x11, seis_signo
    addi x10, x0, -1
seis_signo:
    lw x11, 1724(x0)
    sw x10, 1724(x0)
    beq x10, x0, seis_guardar
    bne x10, x11, seis_guardar
    beq x10, x15, seis_guardar
    addi x15, x10, 0
    blt x15, x0, seis_guardar
    addi x4, x0, 1
seis_guardar:
    sw x8, 1536(x9)
    addi x9, x9, 4
    andi x9, x9, 124
    sw x9, 1732(x0)
seis_fin:
    beq x3, x0, proteccion_limpiar
    lw x9, 1716(x0)
    bne x9, x0, proteccion_limpiar
    addi x9, x0, 8
    blt x9, x8, proteccion_lista
proteccion_limpiar:
    sw x0, 1740(x0)
    sw x0, 1744(x0)
proteccion_lista:
    addi x9, x0, 8
    blt x9, x8, gestionar_posicion
    addi x9, x0, 1
    sw x9, 1716(x0)
    addi x10, x8, 5
    blt x2, x10, actualizar_media
    addi x13, x0, 127
    jal x0, actualizar_media
gestionar_posicion:
    lw x9, 1716(x0)
    beq x9, x0, senal
    addi x10, x0, 2
    beq x9, x10, liquidar
    addi x11, x0, 24
    blt x8, x11, actualizar_media
    sw x10, 1716(x0)
liquidar:
    bne x3, x0, vender
    sw x0, 1716(x0)
senal:
    lw x9, 1740(x0)
    beq x9, x0, proteccion_seguir
    lw x10, 1744(x0)
    bne x10, x0, vender
    blt x8, x9, proteccion_medir
    sw x8, 1740(x0)
    jal x0, proteccion_seguir
proteccion_medir:
    sub x10, x9, x8
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    blt x10, x9, proteccion_seguir
    addi x10, x0, 1
    sw x10, 1744(x0)
    jal x0, vender
proteccion_seguir:
    bne x4, x0, comprar
    # d = 2*(precio-media) + limitar(media-apertura, -24, +24).
    sub x9, x5, x6
    addi x10, x0, 24
    blt x10, x9, limite_alto
    addi x10, x0, -24
    blt x9, x10, limitar
    jal x0, distancia
limite_alto:
    addi x10, x0, 24
limitar:
    addi x9, x10, 0
distancia:
    sub x10, x8, x5
    add x10, x10, x10
    add x9, x9, x10
    addi x10, x0, -4
    blt x10, x9, sobre_media
comprar:
    addi x9, x2, -1500
    addi x9, x9, -1505
    addi x10, x0, 63
    jal x0, asequible
cantidad_orden:
    beq x11, x0, actualizar_media
    addi x13, x11, 64
    jal x0, actualizar_media
sobre_media:
    addi x10, x0, 32
    blt x9, x10, actualizar_media
    blt x15, x0, vender
    beq x15, x0, vender
    beq x3, x0, actualizar_media
    lw x9, 1740(x0)
    bne x9, x0, actualizar_media
    sw x8, 1740(x0)
    jal x0, actualizar_media
vender:
    beq x3, x0, actualizar_media
    addi x10, x0, 63
    blt x3, x10, venta_parcial
    addi x13, x0, 191
    jal x0, actualizar_media
venta_parcial:
    addi x13, x3, 128
actualizar_media:
    sub x9, x8, x5
    lw x10, 1712(x0)
    add x10, x10, x9
    addi x11, x0, 128
    blt x10, x11, media_inferior
    addi x5, x5, 1
    addi x10, x10, -128
    jal x0, publicar
media_inferior:
    addi x11, x0, -128
    blt x11, x10, publicar
    addi x5, x5, -1
    addi x10, x10, 128
publicar:
    sw x10, 1712(x0)
    sw x13, 8(x1)
    jal x0, esperar

# Entrada x9 presupuesto, x10 tope. Salida x9 sobrante, x11 cantidad.
# El llamador elige entre dos retornos directos, pues Espino no tiene JALR.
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
    # x13 aún contiene la compra previa en contabilidad; en decidir ya se puso a cero.
    beq x13, x0, cantidad_orden
    jal x0, cantidad_ejecutada
