"""Ensamblar Ancla y Swing30 v3 en una imagen con selección antes de la ronda."""
import re

from assemble import assemble, strip_comment

RAM_DATOS = 1792
DESPLAZAMIENTO = RAM_DATOS - 1024

CABECERA = """\
.text
.global _start
_start:
    # SW1 elige Ancla y SW2 Swing30 v3. Se recuerda el último pulsador.
    # Si ambos están pulsados o no se pulsa ninguno, se conserva la selección.
    lui x1, 0x80010
    lui x14, 0x80000
    addi x12, x0, 1
    sw x12, 4(x14)
selector_espera:
    lw x9, 8(x14)
    andi x9, x9, 3
    addi x11, x0, 1
    beq x9, x11, selector_ancla
    addi x11, x0, 2
    beq x9, x11, selector_swing
    jal x0, selector_estado
selector_ancla:
    addi x12, x0, 1
    sw x12, 4(x14)
    jal x0, selector_estado
selector_swing:
    addi x12, x0, 2
    sw x12, 4(x14)
selector_estado:
    lw x9, 0(x1)
    andi x9, x9, 1
    beq x9, x0, selector_espera
    # PRICE aún no se ha leído. La estrategia elegida procesa ese primer tick.
    addi x11, x0, 2
    beq x12, x11, swing__start
    jal x0, ancla__start
"""


def trasladar(source, prefix):
    labels = []
    for line in source.splitlines():
        match = re.match(r"\s*([A-Za-z_]\w*):", strip_comment(line))
        if match:
            labels.append(match.group(1))
    if '_start' not in labels or len(labels) != len(set(labels)):
        raise ValueError(f'Etiquetas inválidas en {prefix}.')
    label_pattern = re.compile(r'\b(?:' + '|'.join(map(re.escape, labels)) + r')\b')
    data_pattern = re.compile(r'(?<!\w)(-?(?:0[xX][0-9a-fA-F]+|\d+))\(x0\)')
    comment_address = re.compile(r'\b(?:1024|1028|1032|1036|1040|1044|1048|1052|1056|1060|1064|1068|1072)\b')
    translated = []
    for line in source.splitlines():
        code, sep, comment = line.partition('#')
        if code.strip().startswith('.'):
            if code.strip() not in ('.text', '.global _start'):
                raise ValueError(f'Directiva no compatible en {prefix}.')
            continue
        code = label_pattern.sub(lambda match: prefix + match.group(), code)

        def move_address(match):
            address = int(match.group(1), 0)
            if not 1024 <= address <= 1072 or address % 4:
                raise ValueError(f'Dirección de datos inesperada {address}.')
            return f'{address + DESPLAZAMIENTO}(x0)'

        code = data_pattern.sub(move_address, code)
        comment = comment_address.sub(lambda match: str(int(match.group()) + DESPLAZAMIENTO), comment)
        translated.append(code + (sep + comment if sep else ''))
    return '\n'.join(translated)


def generar(ancla, swing):
    result = (CABECERA + '\n# Datos de ambas estrategias desde 1792, fuera del código.\n'
              + trasladar(ancla, 'ancla_') + '\n'
              + trasladar(swing, 'swing_') + '\n')
    if len(assemble(result)) * 4 > RAM_DATOS:
        raise ValueError('El código combinado invade la RAM de datos.')
    return result
