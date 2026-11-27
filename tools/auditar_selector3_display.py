"""Audita la imagen de tres estrategias con los displays A/S2/S3."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / 'evidence/synthesis/selector3_display/candidata'
PREVIOUS = ROOT / 'evidence/synthesis/selector3/candidata'
EVIDENCE = ROOT / 'evidence/competition/selector3_display'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sources_current(manifest):
    for name, expected in manifest.items():
        require(sha(ROOT / name) == expected, f'Fuente distinta: {name}')


def main():
    resources = read_json(IMAGE / 'resources.json')
    require(resources['variant'] == 'selector3_display' and
            sha(IMAGE / 'trade.bin') == resources['bitstream_sha256'], 'Imagen o manifiesto inválidos')
    require(resources['clock_target_mhz'] == 25 and resources['fmax_mhz'] > 25 and
            resources['logic_cells'] <= 1280 and resources['bram'] <= 16,
            'La imagen no cumple los recursos o la frecuencia')
    sources_current(resources['sha256'])
    firmware_sha = sha(IMAGE / 'trade.hex')
    require(firmware_sha == sha(PREVIOUS / 'trade.hex'), 'El firmware cambió con el display')
    practice_sha = sha(ROOT / 'tb/practica.csv')
    records = []
    for switch, label, strategy, display, equity in [(1, 'sw1', 'ancla', 'A', 11917),
                                                      (2, 'sw2', 'swing30_v2', 'S2', 33794),
                                                      (4, 'sw3', 'swing30_v3', 'S3', 36339)]:
        current = ROOT / 'evidence/rtl/selector3_display' / f'{label}_practica'
        previous = ROOT / 'evidence/rtl/selector3' / f'{label}_practica'
        summary = read_json(current / 'summary.json')
        require(summary['ticks'] == 20000 and summary['period_ns'] == 100000 and
                summary['clock_hz'] == 25000000 and summary['financial']['equity'] == equity and
                summary['selector']['switches_iniciales'] == switch and
                summary['selector']['estrategia'] == strategy, f'Corrida incorrecta: {label}')
        require(summary['sha256']['tb/practica.csv'] == practice_sha, f'Serie distinta: {label}')
        sources_current(summary['sha256'])
        require('Testbenchs aprobados: 5/5' in (current / 'simulation.log').read_text(),
                f'Controles del banco incompletos: {label}')
        require(sha(current / 'decisiones.csv') == sha(previous / 'decisiones.csv') and
                sha(current / 'computed.csv') == sha(previous / 'computed.csv'),
                f'Las decisiones cambiaron: {label}')
        require(sha(ROOT / 'build/selector3_display' / f'{label}_practica/trade.hex') == firmware_sha,
                f'La simulación usó otro firmware: {label}')
        latency = summary['timing']['latency_cycles']['maximum']
        require(latency < 2262, f'Tiempo excedido: {label}')
        records.append(dict(boton=label, estrategia=strategy, pantalla=display,
                            patrimonio=equity, ordenes=summary['financial']['orders'],
                            comisiones=summary['financial']['commissions'], latencia_max=latency))
    pins = read_json(EVIDENCE / 'pines.json')
    require({(p['inicial'], p['pantalla']) for p in pins} == {(1, 'A'), (2, 'S2'), (4, 'S3')},
            'Faltan displays en la prueba de pines')
    vectors = {}
    for pin in pins:
        csv_path = EVIDENCE / (pin['prueba'] + '.csv')
        log = (EVIDENCE / (pin['prueba'] + '.log')).read_text()
        require(pin['ticks'] == 400 and pin['primer_tick_archivo'] == 9056 and
                pin['cambio_en_tick'] == 100 and sha(csv_path) == pin['sha256_vector'] and
                'PASS 400/400 respuestas, LEDs, displays y selección fija' in log,
                f'Prueba de pines incompleta: {pin["prueba"]}')
        with csv_path.open(newline='', encoding='ascii') as stream:
            vectors[pin['inicial']] = list(csv.DictReader(stream))
    require(all(len(rows) == 400 for rows in vectors.values()), 'Vector incompleto')
    computed_diff = [i for i, (a, b) in enumerate(zip(vectors[2], vectors[4]))
                     if a['next_decision'] != b['next_decision']]
    spi_diff = [i for i, (a, b) in enumerate(zip(vectors[2], vectors[4]))
                if a['decision'] != b['decision']]
    require(computed_diff and spi_diff and spi_diff[0] == computed_diff[0] + 1,
            'El caso de pines no diferencia v2 y v3 en SPI')
    physical_path = EVIDENCE / 'carga_fisica.json'
    physical = read_json(physical_path) if physical_path.is_file() else None
    if physical is not None:
        require(physical['imagen_sha256'] == resources['bitstream_sha256'] and
                physical['dos_lecturas_previas_identicas'] and physical['grabacion_verify_ok'] and
                physical['flash_final_igual_a_la_imagen'] and physical['cdone_alto'],
                'El registro físico no confirma la imagen sintetizada')
        require(physical['pantallas_confirmadas_por_usuario'] == {'SW1': 'A', 'SW2': 'S2', 'SW3': 'S3'},
                'Falta la confirmación visual de los displays')
        require('VERIFY OK' in (EVIDENCE / 'carga_fisica_program.log').read_text().upper() and
                'cdone: high' in (EVIDENCE / 'carga_fisica_verificacion_final.log').read_text().lower(),
                'Los registros físicos no confirman grabación y CDONE')
    audit = dict(practica_sha256=practice_sha, firmware_sha256=firmware_sha,
                 bitstream_sha256=resources['bitstream_sha256'], pruebas=records, pines=pins,
                 logicas=resources['logic_cells'], bram=resources['bram'],
                 fmax_mhz=resources['fmax_mhz'], validacion_fisica=physical)
    (EVIDENCE / 'auditoria.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n')
    with (EVIDENCE / 'resumen.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    print('PASS: firmware, 20.000 precios por opción, A/S2/S3 y respuestas SPI.')


if __name__ == '__main__':
    main()
