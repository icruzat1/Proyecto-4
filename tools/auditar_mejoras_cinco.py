"""Corrobora métricas, fuentes, RTL y pines de la comparación de cinco."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/competition/mejoras_cinco'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def main():
    with (OUT/'comparacion_cinco.csv').open(newline='', encoding='utf-8') as stream:
        rows=list(csv.DictReader(stream))
    lookup={(r['estrategia'],r['prueba']):r for r in rows}
    series_sha=sha(ROOT/'tb/practica.csv')
    full=[('Ancla','selector3_display/sw1_practica',11917),
          ('Swing v2','selector3_display/sw2_practica',33794),
          ('Swing v2.1','swing30_v2_1/practica_completa',34690),
          ('Swing v3','selector3_display/sw3_practica',36339),
          ('Swing v3.1','swing30_v3_1/practica_completa',37899),
          ('Ancla reserva 2000','ancla_r2000_exp/practica_completa',12113),
          ('Ancla periodo 160','ancla_p160/practica_completa',12654),
          ('Swing v2.1 espera 384','swing30_v2_1_t384/practica_completa',39497),
          ('Swing v3.1 espera 384','swing30_v3_1_t384/practica_completa',43743)]
    verified=[]
    for name,relative,equity in full:
        archive=ROOT/'evidence/rtl'/relative
        report=load(archive/'summary.json')
        table=lookup[(name,'completa_continua')]
        require(report['ticks']==20000 and report['period_ns']==100000 and
                report['sha256']['tb/practica.csv']==series_sha and
                report['financial']['equity']==equity==int(table['patrimonio']) and
                report['financial']['orders']==int(table['ordenes']) and
                report['financial']['commissions']==int(table['comisiones']) and
                report['financial']['max_drawdown']==int(table['caida_max_unidades']),
                f'Resultado distinto en {name}')
        require(report['timing']['latency_cycles']['maximum']<2262 and
                'Testbenchs aprobados: 5/5' in (archive/'simulation.log').read_text(),
                f'RTL incompleto en {name}')
        for source, digest in report['sha256'].items():
            require(sha(ROOT/source)==digest, f'Fuente distinta en {name}: {source}')
        verified.append(dict(estrategia=name,rtl=relative,patrimonio=equity,
                             latencia_max=report['timing']['latency_cycles']['maximum']))
    halves=[('Ancla','ancla/mitad_final_exploratoria',8101),
            ('Swing v2','swing30_v2/mitad_final_exploratoria',11863),
            ('Swing v2.1','swing30_v2_1/mitad_final_exploratoria',11476),
            ('Swing v3','swing30_v3/mitad_final_exploratoria',11863),
            ('Swing v3.1','swing30_v3_1/mitad_final_exploratoria',11476),
            ('Ancla periodo 160','ancla_p160/mitad_final_exploratoria',8101),
            ('Swing v2.1 espera 384','swing30_v2_1_t384/mitad_final_exploratoria',11968),
            ('Swing v3.1 espera 384','swing30_v3_1_t384/mitad_final_exploratoria',11968)]
    for name,relative,equity in halves:
        archive=ROOT/'evidence/rtl'/relative
        report=load(archive/'summary.json')
        require(report['ticks']==10000 and report['financial']['equity']==equity==
                int(lookup[(name,'segunda_mitad_reinicio')]['patrimonio']) and
                report['sha256']['build/mejoras_tres/mitad_final.csv']==
                sha(ROOT/'build/mejoras_tres/mitad_final.csv') and
                'Testbenchs aprobados: 5/5' in (archive/'simulation.log').read_text(),
                f'Segunda mitad distinta en {name}')
    images=load(OUT/'pines/resumen.json')
    require(len(images)==4, 'Faltan pruebas de pines')
    for item in images:
        name=item['version'];image=ROOT/'evidence/synthesis'/name/'experimental'
        require(item['ticks']==400 and item['primer_tick_decision_distinta']<399 and
                sha(image/'trade.bin')==item['bitstream_sha256'] and
                sha(OUT/'pines'/f'{name}.csv')==item['vector_sha256'] and
                'PASS 400/400 respuestas SPI' in (OUT/'pines'/f'{name}.log').read_text(),
                f'Prueba de pines inválida: {name}')
    protocol=(ROOT/'evidence/competition/mejoras_tres_practica/protocolo_spi.log').read_text()
    require('118 valores distintos de la práctica' in protocol and 'PASS protocolo: 486 tramas completas' in protocol,
            'Falta la prueba de protocolo SPI')
    physical=load(ROOT/'evidence/competition/selector3_display/carga_fisica.json')
    require(physical['imagen_sha256']==sha(ROOT/'evidence/synthesis/selector3_display/candidata/trade.bin') and
            physical['flash_final_igual_a_la_imagen'] and physical['cdone_alto'],
            'La imagen de la placa no coincide con el registro de carga')
    result=dict(practica_sha256=series_sha,simulaciones_completas=verified,
                mitades_reiniciadas=len(halves),pines_experimentales=images,
                protocolo='118 precios de practica.csv; 486 tramas',
                imagen_fisica_sha256=physical['imagen_sha256'],
                comunicacion_maestra_fisica=False)
    (OUT/'auditoria.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print('PASS: nueve rondas, ocho mitades, cuatro bitstreams por SPI y protocolo; placa anterior preservada.')


if __name__ == '__main__':
    main()
