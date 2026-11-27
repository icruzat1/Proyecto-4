#!/usr/bin/env python3
"""Diagnose or program the Go Board from an interactive macOS terminal."""

import argparse
import glob
import select
import termios
import time
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import mkdtemp

from project import check_program_result

PROJECT = Path(__file__).resolve().parents[1]
BITSTREAM = PROJECT / 'evidence/synthesis/window/full/trade.bin'
COMPETITION_BITSTREAM = PROJECT / 'evidence/synthesis/window/reset63/trade.bin'
ACTIVITY_TEST = PROJECT / 'evidence/selftest/activity/test.bin'
ACTIVITY_COMPETITION = PROJECT / 'evidence/synthesis/activity/candidata/trade.bin'
CHANNEL100R_TEST = PROJECT / 'evidence/selftest/channel100r/test.bin'
CHANNEL100R_COMPETITION = PROJECT / 'evidence/synthesis/channel100r/candidata/trade.bin'
ANCLA_TEST = PROJECT / 'evidence/selftest/ancla/test.bin'
ANCLA_PRACTICA_TEST = PROJECT / 'evidence/selftest/ancla_practica/test.bin'
ANCLA_COMPETITION = PROJECT / 'evidence/synthesis/ancla/candidata/trade.bin'
SELECTOR_COMPETITION = PROJECT / 'evidence/synthesis/selector/candidata/trade.bin'
SELECTOR3_COMPETITION = PROJECT / 'evidence/synthesis/selector3/candidata/trade.bin'
SELECTOR3_DISPLAY = PROJECT / 'evidence/synthesis/selector3_display/candidata/trade.bin'
SELECTOR4_DISPLAY = PROJECT / 'evidence/synthesis/selector4_display/candidata/trade.bin'
SWING30P_TEST = PROJECT / 'evidence/selftest/swing30p/test.bin'
SWING30P_COMPETITION = PROJECT / 'evidence/synthesis/swing30p/candidata/trade.bin'
SWING30_TEST = PROJECT / 'evidence/selftest/swing30/test.bin'
SWING30_COMPETITION = PROJECT / 'evidence/synthesis/swing30/candidata/trade.bin'
SWING30_V2_COMPETITION = PROJECT / 'evidence/synthesis/swing30_v2/candidata/trade.bin'
SWING30_V2_TEST = PROJECT / 'evidence/selftest/swing30_v2/test.bin'
SWING30_V3_COMPETITION = PROJECT / 'evidence/synthesis/swing30_v3/candidata/trade.bin'
SWING30_V3_TEST = PROJECT / 'evidence/selftest/swing30_v3/test.bin'
SWING30_V2_1_EXPERIMENTAL = PROJECT / 'evidence/synthesis/swing30_v2_1/experimental/trade.bin'
SWING30_V3_1_EXPERIMENTAL = PROJECT / 'evidence/synthesis/swing30_v3_1/experimental/trade.bin'
SWING21_TEST = PROJECT / 'evidence/selftest/swing21/test.bin'
SWING21_COMPETITION = PROJECT / 'evidence/synthesis/swing21/experimental/trade.bin'
SWING_TEST = PROJECT / 'evidence/selftest/swing/test.bin'
SWING_COMPETITION = PROJECT / 'evidence/synthesis/swing/candidata/trade.bin'
SCALED_TEST = PROJECT / 'evidence/selftest/scaled/test.bin'
SCALED_COMPETITION = PROJECT / 'evidence/synthesis/scaled/candidata/trade.bin'
FILTERED_TEST = PROJECT / 'evidence/selftest/filtered/test.bin'
FILTERED_COMPETITION = PROJECT / 'evidence/synthesis/filtered/candidata/trade.bin'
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


def program_flash(programmer, directory, previous, image=BITSTREAM, selftest=False, diagnostic=False, trading=False, trading_diagnostic=False, response=False, observer=False, progress=False, traffic=False, startup=False, bus=False, uart=False, uart_cal=False, uart_state=False, uart_buy=False, uart_progress=False, uart_slow=False, uart_start=False, uart_count=False, uart_step=False, uart_reset=False, trading_reset=False, trading_reset63=False):
    firmware = image.read_bytes()
    if trading_reset63:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '020b5acc2bcc4bbe8353d1147edfb159b4e67acdb8df527f08aae40c2266e0bd'}
    elif trading_reset:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '7a8b924aeffade6b0c3afbbf3a8729fb8795d398e9232f4c256923791e6d452e'}
    elif uart_reset:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '5f0edccfc6d976273fef96e73cc21e62fb24b3ba0679a3b65cd0062b83687bd8'}
    elif uart_step:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'c264a33b0911d083653a46c1216212be6d7ae65fb4001059767b3d32cb9096c0'}
    elif uart_count:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '94b2f1d30f45d09d5a488e87a91363d5d8be5b1fbccd02876e7c60157789dffc'}
    elif uart_start:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'dcae90156dd1df137f25b536d39871a41ddc2c5b1471fe6bdc110972a77b9c67'}
    elif uart_slow:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'd6844cbea579c5f0b18aed327f1ca1e3e63d5193a0a0419d138057398a85ca75'}
    elif uart_progress:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '5a11be485233adfd370b4f2319ad967fb92fbf9cf0e1a0db60e5f5e3f1d52321'}
    elif uart_buy:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '0efe4e5f4a9e64a3612efa38ad42f654b166a81e243668bb051208fc5518e428'}
    elif uart_state:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '498af6e6ccfe5821999bc378906ead21d630d73b8ae2163c02a8ee8ed2a0da14'}
    elif uart_cal:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '0dd288805ed784a6d6c68d1a76936bae38c8be045fb3a72619ce8e4b7a83b843'}
    elif uart:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '8f10be6b78950c8b84f15914bb4e09418ffc60549d20ae68ff0e6d3fff56c514'}
    elif bus:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '6bc29306896c61afdcde390d00bce81b252dd00a2b65cd3b73c3f91812d4a552'}
    elif startup:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'ebe5391c3652b3f389ceaa559c4ddca1875380ffbd01a737b1d6501a08615f32'}
    elif traffic:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '3715a825a0e6ffaa1c3cc861cff30203f8ad591ca308eb1a452198ec11c6c184'}
    elif progress:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'eb26b1d4af5fa6682c8d143ec22a1661658a6fdda9fb800586dbff54af720492'}
    elif observer:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'd70d722083f39ffb142852d2e0dc718b39ffebb722ecfe8de68a5384e5e602a9'}
    elif response:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '4be19a42939ca3bb6ff380d78b2bdd235d5c803a0773cc39043a4d7483471dd5'}
    elif trading_diagnostic:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    'd00e415f32d735ff5421fdcc33a3f69dae30b26c0ca568f98eb3126fa95d6295'}
    elif trading:
        manifest = {'bitstream_bytes': 32220, 'bitstream_sha256':
                    '09cc531b2b1f97bfdf2cf42c4c5d864b2d0dff1148f5d631dca7b57ece9c324a'}
    elif diagnostic:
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
    if image in (SWING30_V2_TEST, SWING30_V3_TEST):
        version = 'v3' if image == SWING30_V3_TEST else 'v2'
        print(f'Autoprueba Swing30 {version} cargada. D2 señala 288 respuestas correctas y D1 señala un fallo.')
        print(f'Para recibir los precios de la maestra, cargue la imagen con --program-swing30-{version}.')
    elif image in (SWING30_V2_1_EXPERIMENTAL, SWING30_V3_1_EXPERIMENTAL):
        version = 'v2.1' if image == SWING30_V2_1_EXPERIMENTAL else 'v3.1'
        print(f'Swing30 {version} experimental cargada. Es una imagen independiente, no el selector.')
        print('Para recuperar Ancla/S2/S3, usar --program-selector3-display.')
    elif image == SELECTOR4_DISPLAY:
        print('Selector cargado. SW1: Ancla (A); SW2: Swing v2.1 (S2); SW3: Swing v3.1 (S3); SW4: Swing v3 (S4).')
        print('Elija antes del primer precio. La selección queda fija hasta reiniciar.')
    elif image == SELECTOR3_DISPLAY:
        print('Selector cargado. SW1: Ancla (A); SW2: Swing30 v2 (S2); SW3: Swing30 v3 (S3).')
        print('La S usa el mismo patrón que el 5 en el display de siete segmentos.')
    elif image == SELECTOR3_COMPETITION:
        print('Selector cargado. Antes del primer precio: SW1 Ancla, SW2 Swing30 v2, SW3 Swing30 v3.')
        print('D1, D2 y D3 indican la estrategia. La selección queda fija hasta reiniciar la placa.')
    elif image == SELECTOR_COMPETITION:
        print('Selector cargado. Antes del primer precio, SW1 elige Ancla y SW2 elige Swing30 v3.')
        print('D1 indica Ancla y D2 indica Swing. La selección queda fija hasta reiniciar la placa.')
    elif image in (ANCLA_TEST, ANCLA_PRACTICA_TEST):
        print('Autoprueba Ancla cargada. Solo D2 indica 288 respuestas correctas. D1 indica fallo.')
        print('Con D2, --program-ancla carga la versión de competencia. --program-swing30 recupera Swing30.')
    elif image == SWING30P_TEST:
        print('Autoprueba Swing30 protegida cargada. D2 indica 288 respuestas correctas, D1 indica fallo.')
        print('Con D2, --program-swing30p carga la candidata. --program-swing30 recupera Swing30.')
    elif image == CHANNEL100R_TEST:
        print('Autoprueba Canal100R cargada. Solo D2 indica 288 respuestas correctas. D1 indica fallo.')
        print('Con D2, --program-canal100r carga la candidata. --program-swing30 recupera Swing30.')
    elif image == SWING30_TEST:
        print('Autoprueba Swing30 cargada. Solo D2 indica 288/288 respuestas y patrimonio de control 32.010. D1 indica fallo.')
        print('Con D2, use --program-swing30 para la maestra. --program-swing21 recupera Swing21.')
    elif image == SWING21_TEST:
        print('Prueba swing21 cargada. Solo D2 encendido indica 288/288 respuestas correctas; D1 indica fallo.')
        print('Con D2, use --program-swing21 para cargar la imagen de competencia; --program-oscilacion restaura oscilación.')
    elif image == SWING_TEST:
        print('Prueba de oscilación cargada. D2 indica 288/288 respuestas correctas. D1 indica fallo.')
        print('Con D2, use --program-oscilacion para cargar la versión de competencia.')
    elif image == SCALED_TEST:
        print('Prueba de segunda compra cargada. D2 indica 288 respuestas correctas; D1 indica fallo.')
        print('Con D2, use --program-escalada para cargar la versión de competencia.')
    elif image == FILTERED_TEST:
        print('Prueba de rebote filtrado cargada. D2 indica 288/288 respuestas correctas. D1 indica fallo.')
        print('Con D2, use --program-filtrada para cargar la versión de competencia.')
    elif image == ACTIVITY_TEST:
        print('Prueba de actividad cargada. D2 encendido indica 288/288 respuestas correctas. D1 indica fallo.')
        print('Para volver a la imagen de competencia anterior use --program-reset63.')
    elif uart or uart_cal or uart_state or uart_buy or uart_progress or uart_slow or uart_start or uart_count or uart_step or uart_reset:
        print('Diagnóstico UART cargado; leyendo comunicación serial.')
    elif observer or progress or traffic or startup or bus:
        print('Observador cargado. Indique cuáles de D1, D2, D3 y D4 están encendidos.')
        print('Para restaurar la variante de competencia ejecute este script con --program-reset63.')
    elif response:
        print('Respuesta de compra cargada en LEDs. Lea D1-D4 con SW1 suelto y pulsado.')
        print('Para restaurar la variante de competencia ejecute este script con --program-reset63.')
    elif diagnostic or trading_diagnostic:
        print('Diagnóstico cargado. Indique cuáles de D1, D2, D3 y D4 están encendidos.')
        print('Para restaurar la variante de competencia ejecute este script con --program-reset63.')
    elif selftest or trading or trading_reset or trading_reset63:
        print('Prueba interna cargada. Revise LEDs: D2 encendido = PASS; D1 encendido = FAIL.')
        print('Para restaurar la variante de competencia ejecute este script con --program-reset63.')
    else:
        print('Proyecto 4 cargado: flash verificada byte por byte y CDONE en alto.')
    return 0


def read_uart(directory, calibration=False, slow_status=False):
    """Capture the board's recurring diagnostic on USB serial."""
    ports = sorted(glob.glob('/dev/cu.usbserial*'), reverse=True)
    results = []
    for port in ports:
        fd = None
        saved = None
        try:
            fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            saved = termios.tcgetattr(fd)
            settings = termios.tcgetattr(fd)
            settings[0] = 0
            settings[1] = 0
            settings[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
            settings[3] = 0
            settings[4] = termios.B9600 if calibration or slow_status else termios.B115200
            settings[5] = termios.B9600 if calibration or slow_status else termios.B115200
            settings[6][termios.VMIN] = 0
            settings[6][termios.VTIME] = 0
            termios.tcsetattr(fd, termios.TCSANOW, settings)
            termios.tcflush(fd, termios.TCIFLUSH)
            end = time.monotonic() + 1
            received = bytearray()
            while time.monotonic() < end:
                if select.select([fd], [], [], min(0.1, max(0, end-time.monotonic())))[0]:
                    received.extend(os.read(fd, 4096))
            valid = [byte for byte in received if (byte == 0x55 if calibration else byte & 0xf0 == 0xa0)]
            frequent = max(set(valid), key=valid.count) if valid else None
            results.append({'puerto': port, 'bytes_hex': received.hex(), 'validos': len(valid),
                            'repeticiones': valid.count(frequent) if valid else 0,
                            'estado': f'{frequent:02x}' if valid else None})
        except (OSError, termios.error) as error:
            results.append({'puerto': port, 'error': str(error)})
        finally:
            if fd is not None:
                if saved is not None:
                    termios.tcsetattr(fd, termios.TCSANOW, saved)
                os.close(fd)
    (directory / 'uart.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    matches = [r for r in results if r.get('repeticiones', 0) >= 8]
    if len(matches) == 1:
        print(f"UART recibido en {matches[0]['puerto']}: {matches[0]['estado']}")
        print(f'Registro: {directory / "uart.json"}')
        return 0
    print('No se identificó una señal UART repetida de forma inequívoca.')
    print(f'Registro: {directory / "uart.json"}')
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--program', action='store_true',
                        help='Graba la imagen histórica window (reset de 15 ciclos). Para competencia use --program-reset63.')
    modes.add_argument('--selftest', action='store_true',
                       help='Carga una prueba interna; restaurar después con --program-reset63.')
    modes.add_argument('--diagnostic', action='store_true',
                       help='Carga diagnóstico de LEDs; restaurar después con --program-reset63.')
    modes.add_argument('--selftest-trading', action='store_true',
                       help='Prueba interna de compra y venta; restaurar después con --program-reset63.')
    modes.add_argument('--diagnostic-trading', action='store_true',
                       help='Diagnóstico de compra y venta; restaurar después con --program-reset63.')
    modes.add_argument('--respuesta-compra', action='store_true',
                       help='Muestra el byte de compra en LEDs mediante SW1.')
    modes.add_argument('--observador', action='store_true',
                       help='Muestra el estado interno de compra en los LEDs.')
    modes.add_argument('--avance', action='store_true',
                       help='Comprueba avance y estado interno de compra.')
    modes.add_argument('--trafico', action='store_true',
                       help='Comprueba lectura de precios y ventana.')
    modes.add_argument('--arranque', action='store_true',
                       help='Comprueba reset, CPU y recepción de precios.')
    modes.add_argument('--bus', action='store_true',
                       help='Comprueba accesos del procesador a SPI.')
    modes.add_argument('--uart', action='store_true',
                       help='Comprueba la comunicación serial con la Go Board.')
    modes.add_argument('--uart-calibracion', action='store_true',
                       help='Comprueba UART a 9600 baudios con patrón fijo.')
    modes.add_argument('--uart-estado', action='store_true',
                       help='Lee estado interno de CPU y SPI por UART a 9600 baudios.')
    modes.add_argument('--leer-uart-estado', action='store_true',
                       help='Lee el diagnóstico UART ya cargado, sin reprogramar la placa.')
    modes.add_argument('--uart-compra', action='store_true',
                       help='Carga y lee el bit 6 de la respuesta de compra a 115200 baudios.')
    modes.add_argument('--uart-progreso', action='store_true',
                       help='Observa lecturas de precios y ventana durante el final de la prueba.')
    modes.add_argument('--uart-lento', action='store_true',
                       help='Comprueba el progreso con un intervalo mayor entre precios.')
    modes.add_argument('--uart-inicio', action='store_true',
                       help='Observa lecturas SPI y la primera actualización de la ventana.')
    modes.add_argument('--uart-conteo', action='store_true',
                       help='Cuenta actualizaciones de la ventana durante la prueba.')
    modes.add_argument('--uart-paso', action='store_true',
                       help='Observa el ciclo posterior a la primera actualización.')
    modes.add_argument('--repetir-paso', action='store_true',
                       help='Repite cinco reinicios y lecturas de la imagen uart-paso ya cargada.')
    modes.add_argument('--comparar-reset', action='store_true',
                       help='Carga diagnóstico con arranque más largo y mide cinco reinicios.')
    modes.add_argument('--trading-reset', action='store_true',
                       help='Prueba compra y venta completas con arranque modificado.')
    modes.add_argument('--trading-reset63', action='store_true',
                       help='Prueba compra y venta con reset de 63 ciclos.')
    modes.add_argument('--program-reset63', action='store_true',
                       help='Carga la candidata de competencia con reset de 63 ciclos.')
    modes.add_argument('--prueba-actividad', dest='activity_image', action='store_const', const=ACTIVITY_TEST,
                       help='Prueba interna de 288 transacciones de la estrategia de actividad.')
    modes.add_argument('--program-actividad', dest='activity_image', action='store_const', const=ACTIVITY_COMPETITION,
                       help='Graba la candidata de actividad para recibir precios desde la maestra externa.')
    modes.add_argument('--prueba-filtrada', dest='activity_image', action='store_const', const=FILTERED_TEST,
                       help='Comprueba en la placa 288 respuestas de la estrategia de rebote filtrado.')
    modes.add_argument('--program-filtrada', dest='activity_image', action='store_const', const=FILTERED_COMPETITION,
                       help='Graba la estrategia de rebote filtrado para la maestra externa.')
    modes.add_argument('--prueba-canal100r', dest='activity_image', action='store_const', const=CHANNEL100R_TEST,
                       help='Autoprueba física de 288 respuestas de Canal100R.')
    modes.add_argument('--program-canal100r', dest='activity_image', action='store_const', const=CHANNEL100R_COMPETITION,
                       help='Carga Canal100R para la maestra externa.')
    modes.add_argument('--prueba-ancla', dest='activity_image', action='store_const', const=ANCLA_TEST,
                       help='Autoprueba de 288 tramas de Ancla.')
    modes.add_argument('--prueba-ancla-practica', dest='activity_image', action='store_const',
                       const=ANCLA_PRACTICA_TEST,
                       help='Autoprueba de Ancla con 288 precios de practica.csv.')
    modes.add_argument('--program-ancla', dest='activity_image', action='store_const', const=ANCLA_COMPETITION,
                       help='Carga la versión de Ancla para la maestra.')
    modes.add_argument('--program-selector', dest='activity_image', action='store_const', const=SELECTOR_COMPETITION,
                       help='Carga el selector SW1 Ancla / SW2 Swing30 v3.')
    modes.add_argument('--program-selector3', dest='activity_image', action='store_const', const=SELECTOR3_COMPETITION,
                       help='Carga SW1 Ancla / SW2 Swing30 v2 / SW3 Swing30 v3.')
    modes.add_argument('--program-selector3-display', dest='activity_image', action='store_const', const=SELECTOR3_DISPLAY,
                       help='Carga el selector de tres opciones con indicadores A, S2 y S3.')
    modes.add_argument('--program-selector4-display', dest='activity_image', action='store_const', const=SELECTOR4_DISPLAY,
                       help='Carga el selector de cuatro opciones con indicadores A, S2, S3 y S4.')
    modes.add_argument('--program-swing30-v2', dest='activity_image', action='store_const', const=SWING30_V2_COMPETITION,
                       help='Graba y verifica la imagen Swing30 v2 evaluada con practica.csv.')
    modes.add_argument('--program-swing30-v2-1', dest='activity_image', action='store_const', const=SWING30_V2_1_EXPERIMENTAL,
                       help='Graba Swing v2.1 experimental individual; sustituye temporalmente el selector.')
    modes.add_argument('--prueba-swing30-v2', dest='activity_image', action='store_const', const=SWING30_V2_TEST,
                       help='Autoprueba con 288 precios reales de practica.csv y resultado en D2/D1.')
    modes.add_argument('--program-swing30-v3', dest='activity_image', action='store_const', const=SWING30_V3_COMPETITION,
                       help='Graba y verifica la imagen de competencia Swing30 v3.')
    modes.add_argument('--program-swing30-v3-1', dest='activity_image', action='store_const', const=SWING30_V3_1_EXPERIMENTAL,
                       help='Graba Swing v3.1 experimental individual; sustituye temporalmente el selector.')
    modes.add_argument('--prueba-swing30-v3', dest='activity_image', action='store_const', const=SWING30_V3_TEST,
                       help='Autoprueba de la salida por retroceso con 288 precios de practica.csv.')
    modes.add_argument('--prueba-swing30p', dest='activity_image', action='store_const', const=SWING30P_TEST,
                       help='Autoprueba física de Swing30 protegida.')
    modes.add_argument('--program-swing30p', dest='activity_image', action='store_const', const=SWING30P_COMPETITION,
                       help='Carga Swing30 protegida para la maestra.')
    modes.add_argument('--prueba-swing30', dest='activity_image', action='store_const', const=SWING30_TEST,
                       help='Comprueba 288 respuestas del firmware Swing30 en la placa.')
    modes.add_argument('--program-swing30', dest='activity_image', action='store_const', const=SWING30_COMPETITION,
                       help='Carga Swing30 para recibir los precios de la maestra externa.')
    modes.add_argument('--prueba-swing21', dest='activity_image', action='store_const', const=SWING21_TEST,
                       help='Comprueba 288 respuestas swing21: solo D2 indica éxito, D1 indica fallo.')
    modes.add_argument('--program-swing21', dest='activity_image', action='store_const', const=SWING21_COMPETITION,
                       help='Graba swing21 para la maestra externa; --program-oscilacion restaura la variante anterior.')
    modes.add_argument('--prueba-oscilacion', dest='activity_image', action='store_const', const=SWING_TEST,
                       help='Comprueba 288 respuestas de la variante oscilación en la Go Board.')
    modes.add_argument('--program-oscilacion', dest='activity_image', action='store_const', const=SWING_COMPETITION,
                       help='Graba la candidata oscilación para la maestra externa.')
    modes.add_argument('--prueba-escalada', dest='activity_image', action='store_const', const=SCALED_TEST,
                       help='Cargar prueba interna de la estrategia de segunda compra.')
    modes.add_argument('--program-escalada', dest='activity_image', action='store_const', const=SCALED_COMPETITION,
                       help='Cargar la estrategia de segunda compra para la maestra externa.')
    args = parser.parse_args()
    storage = PROJECT / 'build/flash_mac' if args.activity_image or args.program or args.selftest or args.diagnostic or args.selftest_trading or args.diagnostic_trading or args.respuesta_compra or args.observador or args.avance or args.trafico or args.arranque or args.bus or args.uart or args.uart_calibracion or args.uart_estado or args.uart_compra or args.uart_progreso or args.uart_lento or args.uart_inicio or args.uart_conteo or args.uart_paso or args.repetir_paso or args.comparar_reset or args.trading_reset or args.trading_reset63 or args.program_reset63 else Path('/tmp')
    storage.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix='p4_flash_', dir=str(storage)))
    print(f'Registros y respaldo de lectura: {directory}', flush=True)
    if args.leer_uart_estado:
        return read_uart(directory, slow_status=True)
    suites = [Path.home() / '.apio/packages/oss-cad-suite', Path.home() / 'oss-cad-suite']
    programmers = [suite / 'bin/iceprog' for suite in suites if (suite / 'bin/iceprog').is_file()]
    if not programmers:
        print('No se encontró iceprog en las instalaciones de APIO y OSS CAD Suite.')
        return 1

    if args.repetir_paso or args.comparar_reset:
        if args.comparar_reset:
            image = PROJECT / 'evidence/selftest/uart_reset/uart_reset.bin'
            first = read_flash(programmers[0], directory, 'lectura_normal')
            second = read_flash(programmers[-1], directory, 'lectura_lenta', slow=True)
            if first is None or second is None or first != second or not first[1]:
                print('No se obtuvo una lectura repetible con CDONE alto; carga cancelada.')
                return 1
            program_flash(programmers[0], directory, first[0], image, uart_reset=True)
        else:
            image = PROJECT / 'evidence/selftest/uart_paso/uart_paso.bin'
        expected = image.read_bytes().ljust(READ_SIZE, b'\xff')
        results = []
        for n in range(1, 6):
            print(f'\nReinicio y medición {n}/5:', flush=True)
            iteration = directory / f'iteracion_{n}'
            iteration.mkdir()
            data = read_flash(programmers[0], iteration, 'lectura')
            if data != (expected, True):
                print('Imagen distinta o CDONE bajo; prueba detenida.')
                return 1
            status = read_uart(iteration)
            records = json.loads((iteration / 'uart.json').read_text(encoding='utf-8'))
            matches = [r for r in records if r.get('repeticiones', 0) >= 8]
            results.append(matches[0]['estado'] if status == 0 and len(matches) == 1 else None)
        (directory / 'resumen.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
        print('RESULTADOS:', ', '.join(result or 'SIN LECTURA' for result in results))
        print(f'Registros: {directory}')
        return 0 if all(results) else 1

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

    known = [ANCLA_TEST, ANCLA_PRACTICA_TEST, ANCLA_COMPETITION, SELECTOR_COMPETITION, SELECTOR3_COMPETITION, SELECTOR3_DISPLAY, SELECTOR4_DISPLAY,
             SWING30_V2_TEST, SWING30_V2_COMPETITION, SWING30_V3_TEST, SWING30_V3_COMPETITION,
             SWING30_V2_1_EXPERIMENTAL, SWING30_V3_1_EXPERIMENTAL,
             SWING30P_TEST, SWING30P_COMPETITION, CHANNEL100R_TEST, CHANNEL100R_COMPETITION, SWING30_TEST, SWING30_COMPETITION, SWING21_TEST, SWING21_COMPETITION, SWING_TEST, SWING_COMPETITION, SCALED_TEST, SCALED_COMPETITION, COMPETITION_BITSTREAM, ACTIVITY_COMPETITION, ACTIVITY_TEST, FILTERED_COMPETITION, FILTERED_TEST,
             BITSTREAM, PROJECT.parent / 'Proyecto 1/top.bin',
             PROJECT.parent / 'Proyecto 1/_build/default/hardware.bin']
    matches = [path for path in known if path.is_file() and first.startswith(path.read_bytes())]
    for path in matches:
        print(f'Coincide byte por byte: {path.relative_to(PROJECT.parent)}')
    if SYNC in first[:32]:
        print('Diagnóstico: lectura repetible con datos de configuración iCE40. '
              'El resultado de la consulta de identificación se puede investigar por separado.')
        if args.activity_image or args.program or args.selftest or args.diagnostic or args.selftest_trading or args.diagnostic_trading or args.respuesta_compra or args.observador or args.avance or args.trafico or args.arranque or args.bus or args.uart or args.uart_calibracion or args.uart_estado or args.uart_compra or args.uart_progreso or args.uart_lento or args.uart_inicio or args.uart_conteo or args.uart_paso or args.trading_reset or args.trading_reset63 or args.program_reset63:
            if not first_booted or not second_booted:
                print('Carga cancelada: CDONE no subió tras las dos lecturas.')
                return 1
            image = (args.activity_image if args.activity_image else
                     COMPETITION_BITSTREAM if args.program_reset63 else
                     PROJECT / 'evidence/selftest/trading_reset63/trading_reset63.bin' if args.trading_reset63 else
                     PROJECT / 'evidence/selftest/trading_reset/trading_reset.bin' if args.trading_reset else
                     PROJECT / 'evidence/selftest/uart_paso/uart_paso.bin' if args.uart_paso else
                     PROJECT / 'evidence/selftest/uart_conteo/uart_conteo.bin' if args.uart_conteo else
                     PROJECT / 'evidence/selftest/uart_inicio/uart_inicio.bin' if args.uart_inicio else
                     PROJECT / 'evidence/selftest/uart_lento/uart_lento.bin' if args.uart_lento else
                     PROJECT / 'evidence/selftest/uart_progreso/uart_progreso.bin' if args.uart_progreso else
                     PROJECT / 'evidence/selftest/uart_compra/uart_compra.bin' if args.uart_compra else
                     PROJECT / 'evidence/selftest/uart9600/uart9600.bin' if args.uart_estado else
                     PROJECT / 'evidence/selftest/uart_cal/uart_cal.bin' if args.uart_calibracion else
                     PROJECT / 'evidence/selftest/uart/uart.bin' if args.uart else
                     PROJECT / 'evidence/selftest/bus/bus.bin' if args.bus else
                     PROJECT / 'evidence/selftest/arranque/arranque.bin' if args.arranque else
                     PROJECT / 'evidence/selftest/trafico/trafico.bin' if args.trafico else
                     PROJECT / 'evidence/selftest/observador/avance.bin' if args.avance else
                     PROJECT / 'evidence/selftest/observador/spy.bin' if args.observador else
                     PROJECT / 'evidence/selftest/respuesta_compra.bin' if args.respuesta_compra else
                     PROJECT / 'evidence/selftest/trading_diag.bin' if args.diagnostic_trading else
                     PROJECT / 'evidence/selftest/compra_venta.bin' if args.selftest_trading else
                     PROJECT / 'evidence/selftest/diagnostic.bin' if args.diagnostic else
                     PROJECT / 'evidence/selftest/selftest.bin' if args.selftest else BITSTREAM)
            result = program_flash(programmers[0], directory, first, image, args.selftest,
                                   args.diagnostic, args.selftest_trading, args.diagnostic_trading,
                                   args.respuesta_compra, args.observador, args.avance, args.trafico, args.arranque, args.bus, args.uart, args.uart_calibracion, args.uart_estado, args.uart_compra, args.uart_progreso, args.uart_lento, args.uart_inicio, args.uart_conteo, args.uart_paso, trading_reset=args.trading_reset, trading_reset63=args.trading_reset63)
            if result:
                return result
            if args.uart or args.uart_calibracion or args.uart_estado or args.uart_compra or args.uart_progreso or args.uart_lento or args.uart_inicio or args.uart_conteo or args.uart_paso:
                return read_uart(directory, calibration=args.uart_calibracion, slow_status=args.uart_estado)
            return result
        return 0
    print('Diagnóstico: lectura repetible, pero sin cabecera de configuración reconocida.')
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f'ERROR: {error}')
