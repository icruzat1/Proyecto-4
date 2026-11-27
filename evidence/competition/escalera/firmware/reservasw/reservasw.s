# Ancla SW1 con presupuesto escalonado para precios 1 a 8.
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
    sw x0, 1024(x0)
    sw x0, 1048(x0)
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
    addi x9, x0, 8
    blt x9, x8, gestionar_posicion
    lw x10, 1048(x0)
    addi x9, x0, 1
    beq x9, x10, presupuesto_crisis
    sw x9, 1048(x0)
    # Primer tick de una caída profunda. Calcular caja/4 una sola vez.
    addi x9, x2, 0
    addi x10, x0, 27
    lui x12, 65536
    addi x15, x0, 5
    jal x0, dividir_crisis
cuarto_caja_listo:
    add x9, x11, x11
    add x10, x9, x11
    andi x12, x2, 3
    addi x14, x0, 2
    blt x12, x14, pisos_listos
    addi x9, x9, 1
    add x10, x10, x12
    addi x10, x10, -1
pisos_listos:
    sw x9, 1872(x0)
    sw x10, 1876(x0)
presupuesto_crisis:
    addi x10, x0, 2
    addi x9, x2, 0
    blt x10, x8, guardar_mitad
    jal x0, comprar_crisis
guardar_mitad:
    lw x11, 1872(x0)
    addi x10, x0, 4
    blt x10, x8, guardar_tres_cuartos
    jal x0, descontar_reserva
guardar_tres_cuartos:
    lw x11, 1876(x0)
descontar_reserva:
    sub x9, x2, x11
comprar_crisis:
    addi x9, x9, -5
    addi x10, x0, 63
    jal x0, asequible
gestionar_posicion:
    lw x9, 1048(x0)
    beq x9, x0, senal
    addi x10, x0, 2
    beq x9, x10, liquidar
    addi x11, x0, 24
    blt x8, x11, actualizar_media
    sw x10, 1048(x0)
liquidar:
    bne x3, x0, vender
    sw x0, 1048(x0)
    jal x0, actualizar_media
senal:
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
    lw x10, 1024(x0)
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
    sw x10, 1024(x0)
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

dividir_crisis:
    addi x11, x0, 0
siguiente_bit:
    add x11, x11, x11
    blt x9, x12, bit_cero
    sub x9, x9, x12
    addi x11, x11, 1
bit_cero:
    add x9, x9, x9
    addi x10, x10, -1
    bne x10, x0, siguiente_bit
    jal x0, cuarto_caja_listo
