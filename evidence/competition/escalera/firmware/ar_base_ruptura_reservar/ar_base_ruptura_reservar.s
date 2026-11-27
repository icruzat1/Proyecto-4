# Recarga al superar la referencia rápida y reserva de caja para precios 1 a 8.
# Distancias variables. RAM desde 1792; reserva durante caídas y entrada en recuperaciones.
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
    sw x0, 1792(x0)
    addi x7, x0, 0
    addi x9, x0, 8
    sw x9, 1832(x0)
    sw x0, 1836(x0)
    addi x9, x0, 256
    sw x9, 1840(x0)
    sw x0, 1848(x0)
    sw x0, 1852(x0)
    sw x0, 1856(x0)
    sw x0, 1860(x0)
    addi x9, x0, -1
    sw x9, 1864(x0)
    sw x0, 1816(x0)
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
    addi x9, x0, -1
    sw x9, 1864(x0)
    lw x10, 1816(x0)
    addi x9, x0, 1
    beq x9, x10, presupuesto_crisis
    sw x9, 1816(x0)
    # Primer tick de una caída profunda. Calcular caja/4 una sola vez.
    addi x9, x2, 0
    addi x10, x0, 27
    lui x12, 65536
    addi x15, x0, 5
    jal x0, dividir_binario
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
    jal x0, limitar_compra
gestionar_posicion:
    lw x9, 1816(x0)
    beq x9, x0, decision_adaptada
    addi x10, x0, -1
    sw x10, 1864(x0)
    addi x10, x0, 2
    beq x9, x10, liquidar
    addi x11, x0, 24
    blt x8, x11, actualizar_media
    sw x10, 1816(x0)
liquidar:
    bne x3, x0, vender
    sw x0, 1816(x0)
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
    jal x0, actualizar_media
decision_adaptada:
    lw x9, 1864(x0)
    blt x9, x0, distancia_adaptada
    blt x9, x3, recortar
    addi x9, x0, -1
    sw x9, 1864(x0)
    jal x0, distancia_adaptada
recortar:
    sub x10, x3, x9
    addi x14, x0, 63
    blt x14, x10, recorte_maximo
    addi x13, x10, 128
    jal x0, actualizar_media
recorte_maximo:
    addi x13, x0, 191
    jal x0, actualizar_media
distancia_adaptada:
    lw x15, 1860(x0)
    addi x9, x0, 1
    bne x15, x9, regla_anterior
    add x11, x8, x8
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    lw x9, 1848(x0)
    blt x11, x9, regla_anterior
    addi x9, x2, -1005
    jal x0, limitar_compra
regla_anterior:
    lw x4, 1832(x0)
    add x10, x4, x4
    add x10, x10, x4
    sub x9, x5, x6
    blt x10, x9, tope_alto
    sub x11, x0, x10
    blt x11, x9, sumar_distancia
    addi x9, x11, 0
    jal x0, sumar_distancia
tope_alto:
    addi x9, x10, 0
sumar_distancia:
    sub x10, x8, x5
    add x10, x10, x10
    add x9, x9, x10
    lw x15, 1860(x0)
    addi x10, x0, -2
    blt x10, x9, probar_rebote
    sub x10, x0, x9
    add x10, x10, x10
    addi x10, x10, 1
    blt x10, x4, probar_rebote
    jal x0, comprar_adaptado
probar_rebote:
    addi x10, x0, 1
    bne x15, x10, salida_adaptada
    bne x3, x0, actualizar_media
    add x11, x8, x8
    add x11, x11, x11
    add x11, x11, x11
    add x11, x11, x11
    lw x10, 1848(x0)
    blt x11, x10, actualizar_media
    add x12, x4, x4
    add x12, x12, x12
    add x12, x12, x12
    add x12, x12, x12
    add x12, x10, x12
    blt x12, x11, actualizar_media
comprar_adaptado:
    beq x15, x0, comprar
    blt x15, x0, reservar_siete
    addi x9, x2, -1005
    jal x0, limitar_compra
reservar_siete:
    lui x9, 2
    addi x9, x9, -1187
    sub x9, x2, x9
limitar_compra:
    addi x10, x0, 63
    jal x0, asequible
salida_adaptada:
    add x10, x4, x4
    add x10, x10, x10
    blt x9, x10, actualizar_media
    jal x0, vender

actualizar_media:
    sub x9, x8, x5
    lw x10, 1792(x0)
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
    sw x10, 1792(x0)
    lw x9, 1836(x0)
    blt x8, x9, revisar_minimo_bloque
    sw x8, 1836(x0)
revisar_minimo_bloque:
    lw x9, 1840(x0)
    blt x9, x8, contar_bloque
    sw x8, 1840(x0)
contar_bloque:
    addi x7, x7, 1
    addi x9, x0, 256
    bne x7, x9, emitir_adaptada
    addi x7, x0, 0
    lw x9, 1836(x0)
    lw x10, 1840(x0)
    sub x9, x9, x10
    sw x8, 1836(x0)
    sw x8, 1840(x0)
    addi x10, x0, 2
    blt x10, x9, suavizar_amplitud
    addi x9, x0, 2
suavizar_amplitud:
    lw x10, 1832(x0)
    add x9, x9, x10
    add x9, x9, x10
    add x9, x9, x10
    addi x9, x9, 2
    addi x10, x0, 7
    addi x12, x0, 256
    addi x15, x0, 1
    jal x0, dividir_binario
amplitud_lista:
    addi x9, x0, 48
    blt x11, x9, guardar_amplitud
    addi x11, x0, 48
guardar_amplitud:
    sw x11, 1832(x0)
    add x4, x8, x8
    add x4, x4, x4
    add x4, x4, x4
    add x4, x4, x4
    lw x10, 1856(x0)
    bne x10, x0, actualizar_rapida
    sw x4, 1848(x0)
    sw x4, 1852(x0)
    jal x0, bloque_cerrado
actualizar_rapida:
    lw x10, 1848(x0)
    add x9, x10, x10
    add x9, x9, x10
    add x9, x9, x4
    addi x9, x9, 2
    addi x10, x0, 12
    lui x12, 2
    addi x15, x0, 2
    jal x0, dividir_binario
rapida_lista:
    sw x11, 1848(x0)
    lw x10, 1852(x0)
    add x9, x10, x10
    add x9, x9, x9
    add x9, x9, x9
    add x9, x9, x9
    sub x9, x9, x10
    add x9, x9, x4
    addi x9, x9, 8
    addi x10, x0, 12
    lui x12, 8
    addi x15, x0, 3
    jal x0, dividir_binario
lenta_lista:
    sw x11, 1852(x0)
bloque_cerrado:
    lw x9, 1856(x0)
    addi x10, x0, 4
    beq x9, x10, clasificar
    addi x9, x9, 1
    sw x9, 1856(x0)
    blt x9, x10, emitir_adaptada
clasificar:
    lw x9, 1848(x0)
    lw x10, 1852(x0)
    sub x9, x9, x10
    lw x10, 1832(x0)
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    addi x11, x0, 1
    blt x9, x10, comprobar_bajista
    jal x0, posicion_sin_tope
comprobar_bajista:
    sub x10, x0, x10
    addi x11, x0, 0
    blt x10, x9, posicion_sin_tope
    lw x12, 1860(x0)
    addi x11, x0, -1
    sw x11, 1860(x0)
    beq x11, x12, emitir_adaptada
    addi x9, x3, 0
    addi x10, x0, 20
    lui x12, 256
    addi x15, x0, 4
    jal x0, dividir_binario
mitad_lista:
    sw x11, 1864(x0)
    jal x0, emitir_adaptada
posicion_sin_tope:
    sw x11, 1860(x0)
    addi x9, x0, -1
    sw x9, 1864(x0)
emitir_adaptada:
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

# x12 es el bit más alto del dividendo; x10 cuenta los bits de cociente.
# Las 20.000 órdenes de hasta 63 acciones acotan las acciones a menos de 2^21.
dividir_binario:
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
    addi x14, x0, 1
    beq x15, x14, amplitud_lista
    addi x14, x0, 2
    beq x15, x14, rapida_lista
    addi x14, x0, 3
    beq x15, x14, lenta_lista
    addi x14, x0, 4
    beq x15, x14, mitad_lista
    jal x0, cuarto_caja_listo
