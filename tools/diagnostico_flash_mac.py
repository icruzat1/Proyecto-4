#!/usr/bin/env python3
"""Diagnose or program the Go Board from an interactive macOS terminal."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import mkdtemp

from project import check_program_result

PROJECT = Path(__file__).resolve().parents[1]
BITSTREAM = PROJECT / 'evidence/synthesis/window/full/trade.bin'
READ_SIZE = 65536
SYNC = bytes.fromhex('7eaa997e')


def read_flash(programmer, directory, label, slow=False):
    dump = directory / f'{label}.bin'
    options = ['-s'] if slow else []
    try:
        result = subprocess.run(
            [str(programmer), *options, '-R', str(READ_SIZE), str(dump)],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        print(f'{label}: tiempo de espera agotado.')
        return None
    output = result.stdout + result.stderr
    (directory / f'{label}.log').write_text(output, encoding='utf-8')
    signals = re.findall(r'flash ID:[^\n]+|cdone:[^\n]+|Can.t find[^\n]+|ABORT\.?', output)
    print(f'{label}: salida {result.returncode}. {" | ".join(signals)}')
    if result.returncode or not dump.is_file() or dump.stat().st_size != READ_SIZE:
        return None
    data = dump.read_bytes()
    print(f'  Primeros 16 bytes: {data[:16].hex(" ")}. '
          f'Bytes distintos: {len(set(data))}. SHA-256: {hashlib.sha256(data).hexdigest()}')
    booted = bool(signals and signals[-1].lower().strip() == 'cdone: high')
    return data, booted


def program_flash(programmer, directory, previous, image=BITSTREAM, selftest=False, diagnostic=False):
    firmware = image.read_bytes()
    if diagnostic:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'd17bc05e3a8f90672f47dba2eee82f3010d8e882656e1ab75708d27e26b3c37b'}
    elif selftest:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '741cf5b89afc7df3dd90ffcdc2e23bc0d0547a05c1ebccf231dead2e938fc564'}
    else:
        manifest = json.loads(image.with_name('resources.json').read_text(encoding='utf-8'))
    if (len(firmware) != manifest['bitstream_bytes'] or len(firmware) > READ_SIZE
            or hashlib.sha256(firmware).hexdigest() != manifest['bitstream_sha256']):
        raise RuntimeError('El bitstream window no coincide con su manifiesto.')
    expected = firmware.ljust(READ_SIZE, b'\xff')
    if previous != expected:
        if previous[len(firmware):] != expected[len(firmware):]:
            raise RuntimeError('Hay datos después del bitstream en la zona de borrado.')
        print(f'Respaldo de la flash anterior: {directory / "lectura_normal.bin"}', flush=True)
        print('Grabando el bitstream y verificando con iceprog...', flush=True)
        log = directory / 'program.log'
        with log.open('wb') as output:
            result = subprocess.run([str(programmer), str(image)], stdout=output,
                                    stderr=subprocess.STDOUT, timeout=90, check=False)
        if result.returncode:
            raise RuntimeError(f'iceprog terminó con código {result.returncode}. Consulta {log}.')
        check_program_result(log.read_text(encoding='utf-8', errors='replace'))

    verified = read_flash(programmer, directory, 'verificacion_final')
    if verified != (expected, True):
        raise RuntimeError('La lectura final o CDONE no coinciden con lo esperado.')
    if diagnostic:
        print('Diagnóstico cargado. Indique cuáles de D1, D2, D3 y D4 están encendidos.')
        print('Para restaurar la variante de competencia ejecute este script con --program.')
    elif selftest:
        print('Prueba interna cargada. Revise LEDs: D2 encendido = PASS; D1 encendido = FAIL.')
        print('Para restaurar la variante de competencia ejecute este script con --program.')
    else:
        print('Proyecto 4 cargado: flash verificada byte por byte y CDONE en alto.')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--program', action='store_true',
                        help='Graba la variante window tras respaldar y verificar la lectura.')
    modes.add_argument('--selftest', action='store_true',
                       help='Carga una prueba interna; restaurar después con --program.')
    modes.add_argument('--diagnostic', action='store_true',
                       help='Carga diagnóstico de LEDs; restaurar después con --program.')
    args = parser.parse_args()
    storage = PROJECT / 'build/flash_mac' if args.program or args.selftest or args.diagnostic else Path('/tmp')
    storage.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix='p4_flash_', dir=str(storage)))
    print(f'Registros y respaldo de lectura: {directory}', flush=True)
    suites = [Path.home() / '.apio/packages/oss-cad-suite', Path.home() / 'oss-cad-suite']
    programmers = [suite / 'bin/iceprog' for suite in suites if (suite / 'bin/iceprog').is_file()]
    if not programmers:
        print('No se encontró iceprog en las instalaciones de APIO y OSS CAD Suite.')
        return 1

    first_read = read_flash(programmers[0], directory, 'lectura_normal')
    second_read = read_flash(programmers[-1], directory, 'lectura_lenta', slow=True)
    if first_read is None or second_read is None:
        print('Diagnóstico: no se completaron ambas lecturas USB.')
        return 1
    first, first_booted = first_read
    second, second_booted = second_read
    if first != second:
        print('Diagnóstico: las lecturas difieren. La comunicación no es reproducible.')
        return 1
    if len(set(first)) == 1:
        print('Diagnóstico: lectura uniforme. No se obtuvo evidencia de un bitstream en flash.')
        return 1

    known = [BITSTREAM, PROJECT.parent / 'Proyecto 1/top.bin',
             PROJECT.parent / 'Proyecto 1/_build/default/hardware.bin']
    matches = [path for path in known if path.is_file() and first.startswith(path.read_bytes())]
    for path in matches:
        print(f'Coincide byte por byte: {path.relative_to(PROJECT.parent)}')
    if SYNC in first[:32]:
        print('Diagnóstico: lectura repetible con datos de configuración iCE40. '
              'El resultado de la consulta de identificación se puede investigar por separado.')
        if args.program or args.selftest or args.diagnostic:
            if not first_booted or not second_booted:
                print('Carga cancelada: CDONE no subió tras las dos lecturas.')
                return 1
            image = (PROJECT / 'evidence/selftest/diagnostic.bin' if args.diagnostic else
                     PROJECT / 'evidence/selftest/selftest.bin' if args.selftest else BITSTREAM)
            return program_flash(programmers[0], directory, first, image, args.selftest, args.diagnostic)
        return 0
    print('Diagnóstico: lectura repetible, pero sin cabecera de configuración reconocida.')
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f'ERROR: {error}')
