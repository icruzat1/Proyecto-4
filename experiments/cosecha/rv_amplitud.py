"""Ancla con amplitud observada sobre el Espino original. Código bajo 1792; datos arriba."""
import re
from politicas import ROOT

INICIO_DATOS = 1792


def generar():
    fuente = (ROOT/"sw/trade_ancla.s").read_text(encoding="utf-8")
    arranque = "    sw x0, 1048(x0)\nesperar:"
    fuente = fuente.replace(arranque,"""    addi x7, x0, 0
    addi x9, x0, 8
    sw x9, 1064(x0)
    sw x0, 1068(x0)
    addi x9, x0, 256
    sw x9, 1072(x0)
    sw x0, 1080(x0)
    sw x0, 1084(x0)
    sw x0, 1088(x0)
    sw x0, 1092(x0)
    addi x9, x0, -1
    sw x9, 1096(x0)
"""+arranque)
    fuente = fuente.replace("    addi x9, x0, 1\n    sw x9, 1048(x0)",
        "    addi x9, x0, -1\n    sw x9, 1096(x0)\n    addi x9, x0, 1\n    sw x9, 1048(x0)")
    fuente = fuente.replace("    beq x9, x0, senal","""    beq x9, x0, decision_adaptada
    addi x10, x0, -1
    sw x10, 1096(x0)""")
    # Al completar una liquidación de emergencia Ancla original decide una vez
    # en la misma llamada. Su etiqueta 'senal' sigue atendiendo ese tick.
    nueva = """    jal x0, actualizar_media
decision_adaptada:
    lw x9, 1096(x0)
    blt x9, x0, distancia_adaptada
    blt x9, x3, recortar
    addi x9, x0, -1
    sw x9, 1096(x0)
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
    lw x4, 1064(x0)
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
    lw x15, 1092(x0)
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
    lw x10, 1080(x0)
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
"""
    fuente = fuente.replace("actualizar_media:\n",nueva+"\nactualizar_media:\n")
    bloque = """    lw x9, 1068(x0)
    blt x8, x9, revisar_minimo_bloque
    sw x8, 1068(x0)
revisar_minimo_bloque:
    lw x9, 1072(x0)
    blt x9, x8, contar_bloque
    sw x8, 1072(x0)
contar_bloque:
    addi x7, x7, 1
    addi x9, x0, 256
    bne x7, x9, emitir_adaptada
    addi x7, x0, 0
    lw x9, 1068(x0)
    lw x10, 1072(x0)
    sub x9, x9, x10
    sw x8, 1068(x0)
    sw x8, 1072(x0)
    addi x10, x0, 2
    blt x10, x9, suavizar_amplitud
    addi x9, x0, 2
suavizar_amplitud:
    lw x10, 1064(x0)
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
    sw x11, 1064(x0)
    add x4, x8, x8
    add x4, x4, x4
    add x4, x4, x4
    add x4, x4, x4
    lw x10, 1088(x0)
    bne x10, x0, actualizar_rapida
    sw x4, 1080(x0)
    sw x4, 1084(x0)
    jal x0, bloque_cerrado
actualizar_rapida:
    lw x10, 1080(x0)
    add x9, x10, x10
    add x9, x9, x10
    add x9, x9, x4
    addi x9, x9, 2
    addi x10, x0, 12
    lui x12, 2
    addi x15, x0, 2
    jal x0, dividir_binario
rapida_lista:
    sw x11, 1080(x0)
    lw x10, 1084(x0)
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
    sw x11, 1084(x0)
bloque_cerrado:
    lw x9, 1088(x0)
    addi x10, x0, 4
    beq x9, x10, clasificar
    addi x9, x9, 1
    sw x9, 1088(x0)
    blt x9, x10, emitir_adaptada
clasificar:
    lw x9, 1080(x0)
    lw x10, 1084(x0)
    sub x9, x9, x10
    lw x10, 1064(x0)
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
    lw x12, 1092(x0)
    addi x11, x0, -1
    sw x11, 1092(x0)
    beq x11, x12, emitir_adaptada
    addi x9, x3, 0
    addi x10, x0, 20
    lui x12, 256
    addi x15, x0, 4
    jal x0, dividir_binario
mitad_lista:
    sw x11, 1096(x0)
    jal x0, emitir_adaptada
posicion_sin_tope:
    sw x11, 1092(x0)
    addi x9, x0, -1
    sw x9, 1096(x0)
emitir_adaptada:
"""
    fuente = fuente.replace("    sw x13, 8(x1)",bloque+"    sw x13, 8(x1)")
    fuente += """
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
    jal x0, mitad_lista
"""
    fuente = re.sub(r"\b(10[0-9]{2})\(x0\)",lambda m:f"{int(m[1])+INICIO_DATOS-1024}(x0)",fuente)
    return "# Distancias variables. RAM desde 1792; reserva durante caídas y entrada en recuperaciones.\n"+fuente
