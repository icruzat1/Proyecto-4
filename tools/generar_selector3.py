"""Genera un selector de Ancla, Swing30 v2 y v3 sin duplicar el código Swing."""
from assemble import assemble, strip_comment
from generar_selector import RAM_DATOS, trasladar

# Las estrategias trasladadas usan hasta 1840; esta palabra conserva la elección.
MODO_ADDR = 1844

CABECERA = """\
.text
.global _start
_start:
    # SW1=Ancla, SW2=Swing30 v2, SW3=Swing30 v3. Pulsadores de un solo bit.
    # Ninguno o varios conservan la última selección válida; Ancla es el inicio.
    lui x1, 0x80010
    lui x14, 0x80000
    addi x12, x0, 1
    sw x12, 4(x14)
selector_espera:
    lw x9, 8(x14)
    andi x9, x9, 7
    addi x11, x0, 1
    beq x9, x11, selector_registrar
    addi x11, x0, 2
    beq x9, x11, selector_registrar
    addi x11, x0, 4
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
"""


def canon(source):
    lines = (" ".join(strip_comment(line).split()) for line in source.splitlines())
    return "\n".join(line for line in lines if line) + "\n"


def reemplazar_unico(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Las fuentes Swing ya no contienen el bloque esperado.")
    return source.replace(old, new, 1)


def verificar_swing(v2, v3):
    """Exige que v2 difiera de v3 únicamente en los dos bloques documentados.

    El cálculo absoluto de v3 conserva el mismo valor que v2, con una instrucción
    menos; la salida por retroceso adicional se habilita solo para v3.
    """
    candidate = canon(v3)
    candidate = reemplazar_unico(candidate, """medir:
sub x4, x8, x5
blt x4, x0, negativo
jal x0, acumular
negativo:
sub x4, x0, x4
acumular:
lw x11, 1028(x0)
add x11, x11, x4
""", """medir:
sub x10, x8, x5
blt x10, x0, negativo
jal x0, acumular
negativo:
sub x10, x0, x10
acumular:
lw x11, 1028(x0)
add x11, x11, x10
""")
    candidate = reemplazar_unico(candidate, """decidir:
addi x11, x0, 32
blt x4, x11, pausa_leer
""", """decidir:
sub x10, x8, x5
blt x10, x0, salto_negativo
jal x0, salto_magnitud
salto_negativo:
sub x10, x0, x10
salto_magnitud:
addi x11, x0, 32
blt x10, x11, pausa_leer
""")
    candidate = reemplazar_unico(candidate, """stop_ordinario:
addi x11, x10, 16
blt x6, x11, stop_por_perdida
addi x11, x6, -8
blt x11, x8, stop_por_perdida
jal x0, vender
stop_por_perdida:
addi x10, x10, -20
""", """stop_ordinario:
addi x10, x10, -20
""")
    if candidate != canon(v2):
        raise ValueError("Las fuentes Swing difieren fuera de los bloques autorizados.")


def generar(ancla, v2, v3):
    verificar_swing(v2, v3)
    translated_ancla = trasladar(ancla, 'ancla_')
    translated_swing = trasladar(v3, 'swing_')
    if f'{MODO_ADDR}(x0)' in translated_ancla or f'{MODO_ADDR}(x0)' in translated_swing:
        raise ValueError('La palabra reservada para el modo ya está en uso.')
    marker = 'swing_stop_ordinario:\n'
    guard = (marker + '    # SW2 usa la salida ordinaria de v2; SW3 activa el retroceso de v3.\n'
             f'    lw x11, {MODO_ADDR}(x0)\n'
             '    addi x14, x0, 2\n'
             '    beq x11, x14, swing_stop_por_perdida\n')
    translated_swing = reemplazar_unico(translated_swing, marker, guard)
    result = (CABECERA + '\n# Datos de estrategias desde 1792; modo fijo en 1844.\n'
              + translated_ancla + '\n' + translated_swing + '\n')
    if len(assemble(result)) * 4 > RAM_DATOS:
        raise ValueError('El código combinado invade la RAM de datos.')
    if not RAM_DATOS <= MODO_ADDR <= 2044:
        raise ValueError('La palabra de modo está fuera de la RAM.')
    return result
