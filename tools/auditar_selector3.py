"""Contrasta la imagen del selector3 con las trazas RTL y el emulador."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence/competition/selector3'
IMAGE = ROOT / 'evidence/synthesis/selector3/candidata'
SERIE = ROOT / 'tb/practica.csv'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def json_read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def check_sources(manifest):
    for name, expected in manifest.items():
        require(sha(ROOT / name) == expected, f'Fuente modificada: {name}')


def main():
    resources = json_read(IMAGE / 'resources.json')
    require(resources['variant'] == 'selector3', 'Imagen incorrecta')
    require(sha(IMAGE / 'trade.bin') == resources['bitstream_sha256'], 'Imagen alterada')
    require(resources['clock_target_mhz'] == 25 and resources['fmax_mhz'] > 25,
            'La síntesis no cumple el reloj de 25 MHz')
    require(resources['logic_cells'] <= 1280 and resources['bram'] <= 16, 'No cabe en la FPGA')
    check_sources(resources['sha256'])
    source_sha = sha(IMAGE / 'trade_selector3.s')
    hex_sha = sha(IMAGE / 'trade.hex')
    series_sha = sha(SERIE)
    expected = [(1, 'sw1', 'ancla', 11917, 25, 125),
                (2, 'sw2', 'swing30_v2', 33794, 104, 520),
                (4, 'sw3', 'swing30_v3', 36339, 112, 560)]
    audits, result_rows = [], []
    for switches, name, strategy, equity, orders, commissions in expected:
        archive = ROOT / 'evidence/rtl/selector3' / f'{name}_practica'
        summary = json_read(archive / 'summary.json')
        emu = json_read(EVIDENCE / f'emulador_{name}.json')
        require(summary['selector']['switches_iniciales'] == switches and
                summary['selector']['estrategia'] == strategy, f'Elección incorrecta: {name}')
        require(summary['ticks'] == 20000 and summary['period_ns'] == 100000 and
                summary['clock_hz'] == 25000000, f'Condiciones incorrectas: {name}')
        require(summary['sha256']['tb/practica.csv'] == series_sha, f'Serie distinta: {name}')
        check_sources(summary['sha256'])
        require('Testbenchs aprobados: 5/5' in (archive / 'simulation.log').read_text(),
                f'Controles RTL incompletos: {name}')
        financial = summary['financial']
        require((financial['equity'], financial['orders'], financial['commissions']) ==
                (equity, orders, commissions), f'Resultado inesperado: {name}')
        latency = summary['timing']['latency_cycles']['maximum']
        require(latency < 2262, f'No cumple plazo: {name}')
        require(sha(ROOT / 'build/selector3' / f'{name}_practica/trade.hex') == hex_sha,
                f'El RTL usó un firmware diferente: {name}')
        with (archive / 'decisiones.csv').open(newline='') as file:
            decisions = list(csv.DictReader(file))
        with (archive / 'computed.csv').open(newline='') as file:
            computed = list(csv.DictReader(file))
        require(len(decisions) == len(computed) == 20000, f'Traza incompleta: {name}')
        digest = hashlib.sha256()
        for tick, (actual, following) in enumerate(zip(decisions, computed)):
            require(int(actual['tick']) == tick and int(following['tick']) == tick,
                    f'Tick desordenado: {name} {tick}')
            require(int(actual['patrimonio']) == int(actual['caja']) +
                    int(actual['acciones']) * int(actual['precio']), f'Cartera inválida: {name} {tick}')
            digest.update(bytes((int(actual['decision'], 16), int(following['next_decision'], 16))))
        require(emu['ticks'] == 20000 and emu['series_sha256'] == series_sha and
                emu['source_sha256'] == source_sha and emu['equity'] == equity and
                emu['orders'] == orders and emu['decision_bytes_sha256'] == digest.hexdigest(),
                f'Emulador y RTL no coinciden: {name}')
        result_rows.append(dict(boton=name, estrategia=strategy, patrimonio=equity,
                                ordenes=orders, comisiones=commissions,
                                caida_max_unidades=financial['max_drawdown'],
                                latencia_max_ciclos=latency))
        audits.append(dict(boton=name, modo=switches, estrategia=strategy,
                           decisiones_sha256=digest.hexdigest(), latencia_max_ciclos=latency))
    for switches, _, _, _, _, _ in expected:
        for period in (1000000, 10000000):
            archive = ROOT / 'evidence/rtl/selector3' / f'sw{switches}_p{period}'
            summary = json_read(archive / 'summary.json')
            require(summary['ticks'] == 288 and summary['period_ns'] == period and
                    summary['selector']['switches_iniciales'] == switches,
                    f'Condiciones temporales distintas: {switches} {period}')
            require('Testbenchs aprobados: 5/5' in (archive / 'simulation.log').read_text(),
                    f'Controles temporales incompletos: {switches} {period}')
            check_sources(summary['sha256'])
    pins = json_read(EVIDENCE / 'pines.json')
    require({p['inicial'] for p in pins} == {1, 2, 4}, 'Faltan pruebas de pines')
    for pin in pins:
        require(pin['ticks'] == 288 and pin['cambio_en_tick'] == 100 and
                pin['sha256_vector'] == sha(EVIDENCE / (pin['prueba'] + '.csv')),
                f'Vector de pines distinto: {pin["prueba"]}')
        require('PASS 288/288 respuestas' in (EVIDENCE / (pin['prueba'] + '.log')).read_text(),
                f'Falló la prueba de pines: {pin["prueba"]}')
    difference_pins = json_read(EVIDENCE / 'pines_diferencias.json')
    require({p['inicial'] for p in difference_pins} == {2, 4}, 'Falta la prueba que distingue v2 y v3')
    vectors = {}
    for pin in difference_pins:
        require(pin['ticks'] == 400 and pin['primer_tick_archivo'] == 9056 and
                pin['primer_tick_decision_distinta'] < 399 and pin['cantidad_decisiones_distintas'] > 0 and
                pin['sha256_vector'] == sha(EVIDENCE / (pin['prueba'] + '.csv')),
                f'Vector de diferencias inválido: {pin["prueba"]}')
        require('PASS 400/400 respuestas' in (EVIDENCE / (pin['prueba'] + '.log')).read_text(),
                f'Falló la prueba que distingue v2 y v3: {pin["prueba"]}')
        with (EVIDENCE / (pin['prueba'] + '.csv')).open(newline='') as stream:
            vectors[pin['inicial']] = list(csv.DictReader(stream))
    require(all(len(v) == 400 for v in vectors.values()), 'Vector de diferencias incompleto')
    computed_diffs = [i for i, (a, b) in enumerate(zip(vectors[2], vectors[4]))
                      if a['next_decision'] != b['next_decision']]
    spi_diffs = [i for i, (a, b) in enumerate(zip(vectors[2], vectors[4]))
                 if a['decision'] != b['decision']]
    require(computed_diffs and spi_diffs and spi_diffs[0] == computed_diffs[0] + 1,
            'La diferencia de versión no llegó a la respuesta SPI siguiente')
    require(all(pin['primer_tick_decision_distinta'] == computed_diffs[0] and
                pin['cantidad_decisiones_distintas'] == len(computed_diffs) for pin in difference_pins),
            'Las diferencias no coinciden con los vectores')
    with (EVIDENCE / 'resumen.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result_rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result_rows)
    audit = dict(practica_sha256=series_sha, firmware_sha256=hex_sha,
                 bitstream_sha256=resources['bitstream_sha256'],
                 logicas=resources['logic_cells'], bram=resources['bram'],
                 fmax_mhz=resources['fmax_mhz'], pruebas=audits, pines=pins,
                 pines_diferencias=difference_pins,
                 validacion_fisica=False)
    (EVIDENCE / 'auditoria.json').write_text(json.dumps(audit, indent=2, ensure_ascii=False) + '\n')
    print('PASS: tres opciones, 20.000 ticks, emulador, tres períodos e imagen de pines; v2 y v3 diferenciados.')


if __name__ == '__main__':
    main()
