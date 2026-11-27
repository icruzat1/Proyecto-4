"""Combina Ancla, Swing v2.1, Swing v3.1 y Swing v3 en una sola imagen."""
from assemble import assemble
from generar_selector3 import CABECERA, MODO_ADDR, RAM_DATOS, canon, generar as generar_tres, reemplazar_unico


def generar(ancla, v21, v31, v3):
    esperado_v3 = reemplazar_unico(v31, "    addi x10, x0, -384\n", "    addi x10, x0, -320\n")
    if canon(esperado_v3) != canon(v3):
        raise ValueError("Swing v3 difiere de v3.1 fuera del descuento de entrada esperado.")

    source = generar_tres(ancla, v21, v31)
    header = CABECERA.replace("SW1=Ancla, SW2=Swing30 v2, SW3=Swing30 v3",
                               "SW1=Ancla, SW2=Swing v2.1, SW3=Swing v3.1, SW4=Swing v3")
    header = header.replace("andi x9, x9, 7", "andi x9, x9, 15")
    header = header.replace("    bne x9, x11, selector_estado\n",
                            "    beq x9, x11, selector_registrar\n"
                            "    addi x11, x0, 8\n"
                            "    bne x9, x11, selector_estado\n")
    source = reemplazar_unico(source, CABECERA, header)
    original = "swing_comprobar_descuento:\n    addi x10, x0, -384\n"
    alternate = (original + f"    lw x11, {MODO_ADDR}(x0)\n"
                 "    addi x14, x0, 8\n"
                 "    bne x11, x14, swing_descuento_listo\n"
                 "    addi x10, x0, -320\n"
                 "swing_descuento_listo:\n")
    source = reemplazar_unico(source, original, alternate)
    if len(assemble(source)) * 4 > RAM_DATOS:
        raise ValueError("El código combinado invade la RAM de datos.")
    return source
