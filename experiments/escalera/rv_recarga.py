"""Amplitud con recarga alcista y reserva escalonada. Usa el mismo ISA del curso."""
from estrategias import ROOT
from rv_amplitud import generar as base_amplitud, INICIO_DATOS

NOMBRE="ar_base_ruptura_reservar"


def generar():
    fuente=base_amplitud()
    # La comparación de tendencia se hace antes de los disparadores ordinarios de Amplitud.
    marca="distancia_adaptada:\n"
    assert fuente.count(marca)==1
    fuente=fuente.replace(marca,marca+"""    lw x15, 1860(x0)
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
""")
    ini=fuente.index("    addi x9, x0, 1\n    sw x9, 1816(x0)\n",fuente.index("\ndecidir:\n"))
    fin=fuente.index("gestionar_posicion:\n",ini)
    fuente=fuente[:ini]+"""    lw x10, 1816(x0)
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
"""+fuente[fin:]
    marca="    sw x0, 1816(x0)\nsenal:"
    assert fuente.count(marca)==1
    fuente=fuente.replace(marca,"    sw x0, 1816(x0)\n    jal x0, actualizar_media\nsenal:")
    marca="    jal x0, mitad_lista\n"
    assert fuente.count(marca)==1
    fuente=fuente.replace(marca,"""    addi x14, x0, 4
    beq x15, x14, mitad_lista
    jal x0, cuarto_caja_listo
""")
    return "# Recarga al superar la referencia rápida y reserva de caja para precios 1 a 8.\n"+fuente


def solo_reserva():
    """Elimina la compra adicional en alza; conserva exactamente las entradas normales de Amplitud."""
    fuente=generar()
    inicio=fuente.index("distancia_adaptada:\n")+len("distancia_adaptada:\n")
    fin=fuente.index("regla_anterior:\n",inicio)+len("regla_anterior:\n")
    return fuente[:inicio]+fuente[fin:]


def reserva_sw1():
    """Traslada únicamente el presupuesto para precios 1–8 a Ancla original."""
    normal=(ROOT/"sw/trade_ancla.s").read_text()
    adaptada=solo_reserva()
    a=adaptada.index("    lw x10, 1816(x0)\n",adaptada.index("\ndecidir:\n"))
    b=adaptada.index("gestionar_posicion:\n",a)
    crisis=adaptada[a:b].replace("1816(x0)","1048(x0)").replace("jal x0, dividir_binario","jal x0, dividir_crisis")
    crisis=crisis.replace("    jal x0, limitar_compra\n","    addi x10, x0, 63\n    jal x0, asequible\n")
    a=normal.index("    addi x9, x0, 1\n    sw x9, 1048(x0)\n",normal.index("\ndecidir:\n"))
    b=normal.index("gestionar_posicion:\n",a)
    normal=normal[:a]+crisis+normal[b:]
    normal=normal.replace("    sw x0, 1048(x0)\nsenal:", "    sw x0, 1048(x0)\n    jal x0, actualizar_media\nsenal:")
    i=adaptada.index("dividir_binario:\n")
    j=adaptada.index("    addi x14, x0, 1\n",i)
    division=adaptada[i:j].replace("dividir_binario:","dividir_crisis:")
    return "# Ancla SW1 con presupuesto escalonado para precios 1 a 8.\n"+normal+"\n"+division+"    jal x0, cuarto_caja_listo\n"
