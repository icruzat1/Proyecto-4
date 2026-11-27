.text
.global _start
_start:
    # SW1=Ancla, SW2=Swing v2.1, SW3=Swing v3.1, SW4=Swing v3. Pulsadores de un solo bit.
    # Ninguno o varios conservan la última selección válida; Ancla es el inicio.
    lui x1, 0x80010
    lui x14, 0x80000
    addi x12, x0, 1
    sw x12, 4(x14)
selector_espera:
    lw x9, 8(x14)
    andi x9, x9, 15
    addi x11, x0, 1
    beq x9, x11, selector_registrar
    addi x11, x0, 2
    beq x9, x11, selector_registrar
    addi x11, x0, 4
    beq x9, x11, selector_registrar
    addi x11, x0, 8
    bne x9, x11, selector_estado
selector_registrar:
    addi x12, x9, 0
    sw x12, 4(x14)
selector_estado:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, selector_espera
    # PRICE permanece pendiente para la estrategia. La elección queda fija.
    sw x12, 1844(x0)
    addi x11, x0, 1
    beq x12, x11, ancla__start
    jal x0, swing__start

# Datos de estrategias desde 1792; modo fijo en 1844.
# Ancla, Espino RV32E. x1 SPI; x2 caja; x3 acciones; x13 orden previa;
# x5 media lenta entera; x6 precio inicial; x8 precio.
# RAM: 1792 error acumulado; 1816 modo normal, acumulación o liquidación.
ancla__start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x13, x0, 0
    addi x6, x0, 0
    sw x0, 1792(x0)
    sw x0, 1816(x0)
ancla_esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, ancla_esperar
    lw x8, 4(x1)
    bne x6, x0, ancla_contabilidad
    addi x6, x8, 0
    addi x5, x8, 0
ancla_contabilidad:
    andi x10, x13, 63
    beq x10, x0, ancla_decidir
    andi x9, x13, 128
    bne x9, x0, ancla_venta_previa
    addi x9, x2, -5
    jal x0, ancla_asequible
ancla_cantidad_ejecutada:
    beq x11, x0, ancla_decidir
    addi x2, x9, 0
    add x3, x3, x11
    jal x0, ancla_decidir
ancla_venta_previa:
    # La orden anterior estaba limitada a las acciones disponibles.
    addi x4, x2, 0
    addi x11, x10, 0
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
ancla_vender_ocho:
    blt x10, x14, ancla_vender_uno
    add x4, x4, x12
    addi x10, x10, -8
    jal x0, ancla_vender_ocho
ancla_vender_uno:
    beq x10, x0, ancla_venta_fin
    add x4, x4, x8
    addi x10, x10, -1
    jal x0, ancla_vender_uno
ancla_venta_fin:
    addi x14, x0, 5
    blt x4, x14, ancla_decidir
    addi x2, x4, -5
    sub x3, x3, x11
ancla_decidir:
    addi x13, x0, 0
    addi x9, x0, 8
    blt x9, x8, ancla_gestionar_posicion
    addi x9, x0, 1
    sw x9, 1816(x0)
    addi x10, x8, 5
    blt x2, x10, ancla_actualizar_media
    addi x13, x0, 127
    jal x0, ancla_actualizar_media
ancla_gestionar_posicion:
    lw x9, 1816(x0)
    beq x9, x0, ancla_senal
    addi x10, x0, 2
    beq x9, x10, ancla_liquidar
    addi x11, x0, 24
    blt x8, x11, ancla_actualizar_media
    sw x10, 1816(x0)
ancla_liquidar:
    bne x3, x0, ancla_vender
    sw x0, 1816(x0)
ancla_senal:
    # d = 2*(precio-media) + limitar(media-apertura, -24, +24).
    sub x9, x5, x6
    addi x10, x0, 24
    blt x10, x9, ancla_limite_alto
    addi x10, x0, -24
    blt x9, x10, ancla_limitar
    jal x0, ancla_distancia
ancla_limite_alto:
    addi x10, x0, 24
ancla_limitar:
    addi x9, x10, 0
ancla_distancia:
    sub x10, x8, x5
    add x10, x10, x10
    add x9, x9, x10
    addi x10, x0, -4
    blt x10, x9, ancla_sobre_media
ancla_comprar:
    addi x9, x2, -1500
    addi x9, x9, -1505
    addi x10, x0, 63
    jal x0, ancla_asequible
ancla_cantidad_orden:
    beq x11, x0, ancla_actualizar_media
    addi x13, x11, 64
    jal x0, ancla_actualizar_media
ancla_sobre_media:
    addi x10, x0, 32
    blt x9, x10, ancla_actualizar_media
ancla_vender:
    beq x3, x0, ancla_actualizar_media
    addi x10, x0, 63
    blt x3, x10, ancla_venta_parcial
    addi x13, x0, 191
    jal x0, ancla_actualizar_media
ancla_venta_parcial:
    addi x13, x3, 128
ancla_actualizar_media:
    sub x9, x8, x5
    lw x10, 1792(x0)
    add x10, x10, x9
    addi x11, x0, 128
    blt x10, x11, ancla_media_inferior
    addi x5, x5, 1
    addi x10, x10, -128
    jal x0, ancla_publicar
ancla_media_inferior:
    addi x11, x0, -128
    blt x11, x10, ancla_publicar
    addi x5, x5, -1
    addi x10, x10, 128
ancla_publicar:
    sw x10, 1792(x0)
    sw x13, 8(x1)
    jal x0, ancla_esperar

# Entrada x9 presupuesto, x10 tope. Salida x9 sobrante, x11 cantidad.
# El llamador elige entre dos retornos directos, pues Espino no tiene JALR.
ancla_asequible:
    addi x11, x0, 0
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
ancla_lote_ocho:
    blt x10, x14, ancla_lote_uno
    blt x9, x12, ancla_lote_uno
    sub x9, x9, x12
    addi x11, x11, 8
    addi x10, x10, -8
    jal x0, ancla_lote_ocho
ancla_lote_uno:
    beq x10, x0, ancla_retornar
    blt x9, x8, ancla_retornar
    sub x9, x9, x8
    addi x11, x11, 1
    addi x10, x10, -1
    jal x0, ancla_lote_uno
ancla_retornar:
    # x13 aún contiene la compra previa en contabilidad; en decidir ya se puso a cero.
    beq x13, x0, ancla_cantidad_orden
    jal x0, ancla_cantidad_ejecutada
# Swing v3.1 experimental: descuento tranquilo de 6. Original preservada.
# Swing30 v3. El máximo observado de la posición en x6 activa la salida por retroceso.
# Refuerza solo con precio estable o al alza. En modo tranquilo y tras 256 ticks,
# liquida la posición ordinaria si el avance sobre la primera compra es menor que 8.
# 1832: tick actual. 1836: tick de primera ejecución de la posición.
# 1840: primer tick habilitado para reingreso tranquilo después de liquidar.
# x1 SPI, x2 caja, x3 acciones, x4 orden pendiente; x5 precio anterior,
# x6 minimo sin acciones / maximo con acciones, x7 calentamiento, x8 precio.
# En RAM desde 0x400: cuenta mod 256, suma de cambios absolutos, modo, mínimo desde el descuento (0 = desarmado).
# 1808 / 1812: aperturas del bloque actual / anterior. 1816: precio ejecutado de compra.
swing__start:
    lui x1, 0x80010
    lui x2, 2
    addi x2, x2, 1808
    addi x3, x0, 0
    addi x4, x0, 0
    lui x15, 0x80020
    addi x7, x0, 0
    addi x5, x0, 0
    addi x6, x0, 0
    sw x0, 1792(x0)
    sw x0, 1796(x0)
    sw x0, 1800(x0)
    sw x0, 1804(x0)
    sw x0, 1820(x0)
    sw x0, 1824(x0)
    sw x0, 1832(x0)
    sw x0, 1840(x0)
swing_esperar:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, swing_esperar
    lw x8, 4(x1)
    lw x9, 1832(x0)
    addi x9, x9, 1
    sw x9, 1832(x0)
swing_contabilidad:
    andi x9, x4, 63
    beq x9, x0, swing_senal
    # Cada orden admite hasta 63 acciones. x12 guarda el valor de 8 acciones.
    add x12, x8, x8
    add x12, x12, x12
    add x12, x12, x12
    addi x14, x0, 8
    andi x10, x4, 192
    addi x11, x0, 64
    beq x10, x11, swing_compra_anterior
    addi x11, x0, 128
    beq x10, x11, swing_venta_anterior
    jal x0, swing_senal
swing_compra_anterior:
    addi x10, x2, -5
    addi x11, x0, 0
swing_compra_lotes:
    blt x9, x14, swing_compra_bucle
    blt x10, x12, swing_compra_bucle
    sub x10, x10, x12
    addi x11, x11, 8
    addi x9, x9, -8
    jal x0, swing_compra_lotes
swing_compra_bucle:
    beq x9, x0, swing_compra_fin
    blt x10, x8, swing_compra_fin
    sub x10, x10, x8
    addi x11, x11, 1
    addi x9, x9, -1
    jal x0, swing_compra_bucle
swing_compra_fin:
    beq x11, x0, swing_senal
    add x3, x3, x11
    addi x2, x10, 0
    bne x3, x11, swing_senal
    lw x9, 1832(x0)
    sw x9, 1836(x0)
    sw x8, 1816(x0)
    jal x0, swing_cambio_posicion
swing_venta_anterior:
    blt x3, x9, swing_limitar_venta
    jal x0, swing_venta_preparar
swing_limitar_venta:
    addi x9, x3, 0
swing_venta_preparar:
    beq x9, x0, swing_senal
    addi x11, x9, 0
    addi x10, x2, 0
swing_venta_lotes:
    blt x9, x14, swing_venta_resto
    add x10, x10, x12
    addi x9, x9, -8
    jal x0, swing_venta_lotes
swing_venta_resto:
    beq x9, x0, swing_venta_fin
swing_venta_bucle:
    add x10, x10, x8
    addi x9, x9, -1
    bne x9, x0, swing_venta_bucle
swing_venta_fin:
    addi x14, x0, 5
    blt x10, x14, swing_senal
    addi x2, x10, -5
    sub x3, x3, x11
    bne x3, x0, swing_senal
    sw x0, 1824(x0)
    lw x9, 1832(x0)
    addi x9, x9, 128
    sw x9, 1840(x0)
swing_cambio_posicion:
    addi x6, x8, 0
    sw x0, 1804(x0)
swing_senal:
swing_hw_update:
    sw x8, 0(x15)
swing_hw_esperar:
    lw x10, 8(x15)
    andi x10, x10, 1
    bne x10, x0, swing_hw_esperar
    lw x12, 4(x15)
swing_hw_fin:
    addi x13, x0, 0
    bne x5, x0, swing_medir
    addi x5, x8, 0
    addi x6, x8, 0
    sw x8, 1808(x0)
swing_medir:
    # La orden anterior ya se ejecutó. Guardar el cambio absoluto en x4 hasta decidir.
    sub x4, x8, x5
    blt x4, x0, swing_negativo
    jal x0, swing_acumular
swing_negativo:
    sub x4, x0, x4
swing_acumular:
    lw x11, 1796(x0)
    add x11, x11, x4
    lw x9, 1792(x0)
    bne x9, x0, swing_contar
    lw x14, 1808(x0)
    sw x14, 1812(x0)
    sw x8, 1808(x0)
swing_contar:
    addi x9, x9, 1
    andi x9, x9, 255
    sw x9, 1792(x0)
    bne x9, x0, swing_guardar_recorrido
    addi x10, x0, 320
    addi x14, x0, 0
    blt x11, x10, swing_guardar_modo
    addi x14, x0, 1
swing_guardar_modo:
    sw x14, 1800(x0)
    addi x11, x0, 0
swing_guardar_recorrido:
    sw x11, 1796(x0)
    beq x3, x0, swing_minimo
    blt x6, x8, swing_pivote
    jal x0, swing_preparar
swing_minimo:
    blt x8, x6, swing_pivote
    jal x0, swing_preparar
swing_pivote:
    addi x6, x8, 0
swing_preparar:
    addi x14, x0, 64
    blt x7, x14, swing_calentamiento
swing_escalar:
swing_decidir:
    addi x11, x0, 32
    blt x4, x11, swing_pausa_leer
    addi x10, x0, 5
    sw x10, 1820(x0)
swing_pausa_leer:
    lw x10, 1820(x0)
    beq x10, x0, swing_pausa_lista
    addi x10, x10, -1
    sw x10, 1820(x0)
    addi x13, x0, 1
swing_pausa_lista:
    sw x13, 1828(x0)
    addi x13, x0, 0
    beq x3, x0, swing_modo
    lw x10, 1824(x0)
    bne x10, x0, swing_vender

    lw x10, 1816(x0)
    addi x11, x0, 76
    blt x11, x10, swing_stop_ordinario
    addi x10, x10, 64
    blt x8, x10, swing_refuerzo
    jal x0, swing_vender
swing_stop_ordinario:
    # SW2 usa la salida ordinaria de v2; SW3 activa el retroceso de v3.
    lw x11, 1844(x0)
    addi x14, x0, 2
    beq x11, x14, swing_stop_por_perdida
    # Tras ganar 16 por acción, empieza a liquidar si el precio cede 8 desde el máximo.
    addi x11, x10, 16
    blt x6, x11, swing_stop_por_perdida
    addi x11, x6, -8
    blt x11, x8, swing_stop_por_perdida
    jal x0, swing_vender
swing_stop_por_perdida:
    addi x10, x10, -20
    blt x10, x8, swing_modo
    jal x0, swing_vender
swing_modo:
    lw x9, 1800(x0)
    beq x9, x0, swing_tranquilo
    sw x0, 1804(x0)
    beq x3, x0, swing_seguir_subida
    addi x10, x0, 240
    blt x8, x10, swing_comprobar_retroceso
    jal x0, swing_vender
swing_comprobar_retroceso:
    addi x10, x0, 16
    blt x10, x8, swing_retroceso
    jal x0, swing_refuerzo
swing_retroceso:
    addi x10, x6, -24
    blt x10, x8, swing_refuerzo
    jal x0, swing_vender
swing_seguir_subida:
    addi x10, x0, 240
    blt x8, x10, swing_comprobar_piso
    jal x0, swing_publicar
swing_comprobar_piso:
    addi x10, x0, 16
    blt x10, x8, swing_comprobar_subida
    jal x0, swing_comprar
swing_comprobar_subida:
    addi x10, x6, 24
    blt x8, x10, swing_publicar
    jal x0, swing_comprar
swing_tranquilo:
    beq x3, x0, swing_buscar_rebote
    lw x10, 1816(x0)
    addi x11, x10, 8
    blt x8, x11, swing_posicion_sin_avance
    addi x10, x10, 12
    blt x8, x10, swing_refuerzo
    addi x11, x0, 512
    blt x12, x11, swing_refuerzo
    jal x0, swing_vender
swing_posicion_sin_avance:
    lw x10, 1836(x0)
    addi x10, x10, 256
    lw x11, 1832(x0)
    blt x11, x10, swing_refuerzo
    jal x0, swing_vender
swing_buscar_rebote:
    blt x12, x0, swing_bajo_media
    jal x0, swing_desarmar
swing_bajo_media:
    lw x11, 1804(x0)
    beq x11, x0, swing_comprobar_descuento
    blt x8, x11, swing_guardar_minimo
    addi x10, x11, 3
    blt x8, x10, swing_publicar
    blt x5, x8, swing_comprobar_tendencia
    jal x0, swing_publicar
swing_comprobar_tendencia:
    lw x10, 1812(x0)
    addi x10, x10, -16
    blt x10, x8, swing_comprar
    jal x0, swing_desarmar
swing_comprobar_descuento:
    addi x10, x0, -384
    lw x11, 1844(x0)
    addi x14, x0, 8
    bne x11, x14, swing_descuento_listo
    addi x10, x0, -320
swing_descuento_listo:
    blt x10, x12, swing_publicar
swing_guardar_minimo:
    sw x8, 1804(x0)
    jal x0, swing_publicar
swing_refuerzo:
    addi x10, x0, 63
    beq x3, x10, swing_refuerzo_precio
    addi x10, x0, 126
    beq x3, x10, swing_refuerzo_precio
    addi x10, x0, 189
    bne x3, x10, swing_publicar
swing_refuerzo_precio:
    blt x8, x5, swing_publicar
    lw x10, 1828(x0)
    bne x10, x0, swing_publicar
    lw x10, 1816(x0)
    blt x8, x10, swing_publicar
    addi x10, x10, 4
    blt x10, x8, swing_publicar
    add x10, x8, x8
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    addi x10, x10, 5
    blt x2, x10, swing_publicar
    addi x13, x0, 127
    jal x0, swing_publicar
swing_comprar:
    lw x10, 1800(x0)
    bne x10, x0, swing_compra_habilitada
    lw x10, 1840(x0)
    lw x11, 1832(x0)
    blt x11, x10, swing_desarmar
swing_compra_habilitada:
    lw x10, 1828(x0)
    bne x10, x0, swing_desarmar
    addi x13, x0, 127
swing_desarmar:
    sw x0, 1804(x0)
    jal x0, swing_publicar
swing_vender:
    addi x10, x0, 1
    sw x10, 1824(x0)
    addi x10, x0, 63
    blt x3, x10, swing_vender_cantidad
    addi x13, x0, 191
    jal x0, swing_publicar
swing_vender_cantidad:
    addi x13, x3, 128
    jal x0, swing_publicar
swing_calentamiento:
    addi x7, x7, 1
    jal x0, swing_enviar
swing_publicar:
    bne x3, x0, swing_enviar
    addi x10, x0, 76
    blt x10, x8, swing_enviar
    lw x10, 1828(x0)
    bne x10, x0, swing_enviar
    addi x13, x0, 127
swing_enviar:
    addi x5, x8, 0
    addi x4, x13, 0
    sw x13, 8(x1)
    jal x0, swing_esperar
