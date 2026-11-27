"""Compara cinco estrategias en AMD con inicios de enero de 2022.

Fuente: Parquet AMD de Syncster fijado por SHA-256 en el repositorio. El
primer minuto de cada sesión es 09:30 Nueva York. Cada tick es el cierre de
una barra de un minuto de la sesión regular, no una transacción individual.
La transformación exacta de la maestra es desconocida. Se presentan tres
transformaciones separadas y seleccionadas antes de ejecutar las estrategias.
"""
import argparse
import csv
import gzip
import hashlib
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from evaluar_ventanas_20000 import LARGO, MODELOS, medir
from resumir_cinco_practica import baseline

SHA = '3b0ffd18282dc4d6b69ff4f0195408d008ea89753570a7c8987a00dc310ebc60'
SHA_SUBCONJUNTO = 'dab762d10995bec665d8449bd523b26d17322b85792b7621b65a380d9788d1b2'
SEED = 20261124
NOMINAL = 'dolar_redondeado'
SCALES = (NOMINAL, 'inicio128_banda25', 'inicio128_banda50')


def convertir(raw, scale):
    if scale == NOMINAL:
        unbounded = np.rint(raw)
    elif scale == 'inicio128_banda25':
        unbounded = np.rint(128 + 508 * (raw / raw[0] - 1))
    elif scale == 'inicio128_banda50':
        unbounded = np.rint(128 + 254 * (raw / raw[0] - 1))
    else:
        raise ValueError(scale)
    clipped = int(np.count_nonzero((unbounded < 1) | (unbounded > 255)))
    return np.clip(unbounded, 1, 255).astype(np.int64).tolist(), clipped


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read_source(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if path.name.endswith('.csv.gz'):
        if digest != SHA_SUBCONJUNTO:
            raise ValueError(f'El SHA-256 del subconjunto AMD no coincide: {digest}')
        data = pd.read_csv(path, compression='gzip', parse_dates=['timestamp_utc'])
        data = data.rename(columns={'timestamp_utc': 'ts', 'close_usd': 'close'})
        data['symbol'] = 'AMD'
    else:
        if digest != SHA:
            raise ValueError(f'El SHA-256 del insumo AMD no coincide: {digest}')
        data = pq.read_table(path, columns=['ts', 'symbol', 'close', 'volume']).to_pandas()
    assert set(data.symbol.unique()) == {'AMD'}
    data = data[(data.ts >= '2022-01-01T00:00:00Z') &
                (data.ts < '2022-05-01T00:00:00Z') &
                np.isfinite(data.close) & (data.close > 0) & (data.volume > 0)].copy()
    data['new_york'] = data.ts.dt.tz_convert('America/New_York')
    minute = data.new_york.dt.hour * 60 + data.new_york.dt.minute
    data = data[(minute >= 570) & (minute < 960)].sort_values('ts').reset_index(drop=True)
    assert not data.ts.duplicated().any()
    data['fecha'] = data.new_york.dt.strftime('%Y-%m-%d')
    daily = data.groupby('fecha').size()
    holidays = {'2022-01-17', '2022-02-21', '2022-04-15'}
    expected = [d.strftime('%Y-%m-%d') for d in pd.bdate_range('2022-01-03', '2022-04-29')
                if d.strftime('%Y-%m-%d') not in holidays]
    assert list(daily.index) == expected, 'Sesiones faltantes o inesperadas.'
    assert (daily == 390).all(), 'Minutos faltantes; no se rellenan.'
    return data, digest


def write_prices(path, data):
    # Subconjunto íntegro de la fuente: sin normalizar, sin interpolar ni rellenar.
    with path.open('wb') as raw_file:
        with gzip.GzipFile(filename='', fileobj=raw_file, mode='wb', mtime=0) as gz:
            gz.write(b'timestamp_utc,close_usd,volume\n')
            for row in data.itertuples():
                gz.write(f'{row.ts.isoformat()},{row.close:.6f},{row.volume:.0f}\n'.encode())


def summarize(rows):
    result = []
    for scale in SCALES:
        group = [r for r in rows if r['tipo'] == 'sorteada' and r['escala'] == scale]
        for name, _ in MODELOS:
            chosen = [r for r in group if r['estrategia'] == name]
            wealth = [r['patrimonio'] for r in chosen]
            result.append(dict(escala=scale, estrategia=name, rondas=len(chosen),
                mediana=statistics.median(wealth), peor=min(wealth), mejor=max(wealth),
                bajo_10000=sum(x < 10000 for x in wealth),
                meta_15000=sum(x >= 15000 for x in wealth),
                meta_23000=sum(x >= 23000 for x in wealth),
                meta_30000=sum(x >= 30000 for x in wealth),
                supera_banco=sum(r['patrimonio'] > r['banco'] for r in chosen),
                mediana_caida=round(statistics.median(r['caida_pct'] for r in chosen), 4),
                mediana_ordenes=statistics.median(r['ordenes'] for r in chosen)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fuente', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    data, digest = read_source(args.fuente)
    write_prices(args.salida/'amd_2022_enero_abril.csv.gz', data)
    jan_dates = sorted(d for d in data.fecha.unique() if d.startswith('2022-01-'))
    assert len(jan_dates) == 20
    first_indexes = {date: int(data.index[data.fecha == date][0]) for date in jan_dates}
    rng = random.Random(SEED)
    intervals = [('referencia_3_enero_apertura', '2022-01-03', 0)]
    for day in jan_dates:
        for offset in sorted(rng.sample(range(0, 281), 2)):
            intervals.append(('sorteada', day, offset))

    records = []
    for number, (kind, date, offset) in enumerate(intervals):
        start = first_indexes[date] + offset
        frame = data.iloc[start:start+LARGO]
        assert len(frame) == LARGO and frame.fecha.nunique() == 52, (date, offset)
        raw = frame.close.to_numpy(dtype=float)
        converted = {scale: convertir(raw, scale) for scale in SCALES}
        if kind == 'referencia_3_enero_apertura':
            base_prices = converted[NOMINAL][0]
            write_csv(args.salida/'referencia_3_enero_ticks.csv', [
                dict(tick=i, price=p) for i, p in enumerate(base_prices)])
            write_csv(args.salida/'precios_AMD_3ene2022_20000_ticks.csv', [
                dict(tick=i, fecha_hora_ny=frame.new_york.iloc[i].isoformat(),
                     precio_usd=round(float(raw[i]), 4), dolar_redondeado=base_prices[i],
                     inicio128_banda25=converted['inicio128_banda25'][0][i],
                     inicio128_banda50=converted['inicio128_banda50'][0][i])
                for i in range(LARGO)])
        for scale in SCALES:
            prices, clipped = converted[scale]
            comparator = baseline(prices, True)['patrimonio']
            for name, cls in MODELOS:
                info = medir(prices, cls)
                records.append(dict(id=number, tipo=kind, fecha=date, minuto_inicio=offset,
                    inicio_ny=frame.new_york.iloc[0].isoformat(),
                    fin_ny=frame.new_york.iloc[-1].isoformat(), sesiones=52, ticks=LARGO,
                    escala=scale, estrategia=name, precio_inicial_usd=round(float(raw[0]), 4),
                    precio_final_usd=round(float(raw[-1]), 4), precio_inicial_byte=prices[0],
                    precio_final_byte=prices[-1], limite_bytes=clipped,
                    **info, no_operar=10000, banco=comparator))
        if number % 10 == 0:
            print(f'Procesados {number + 1}/{len(intervals)} inicios', flush=True)

    write_csv(args.salida/'rondas.csv', records)
    summary = summarize(records)
    write_csv(args.salida/'resumen.csv', summary)
    january4 = data[data.fecha == '2022-01-04']
    january3 = data[data.fecha == '2022-01-03']
    assert round(float(january4.close.iloc[-1]), 2) == 144.42
    manifest = dict(mercado='AMD', fuente='Syncster Historical Market Data',
        revision='eff0dac55d843b3b83caec819efa213021a3e3e5', sha256_origen=SHA,
        sha256_entrada=digest, sha256_subconjunto=SHA_SUBCONJUNTO,
        seed=SEED, sesiones_enero=jan_dates, inicios_sorteados=40,
        control='2022-01-03 09:30 America/New_York', sesiones_por_ronda=52,
        ticks_por_ronda=LARGO, fuentes_respaldo='1 minuto, cierre de barra, horario regular NY',
        cierre_fuente_2022_01_03=float(january3.close.iloc[-1]), cierre_sec_2022_01_03=150.24,
        cierre_fuente_2022_01_04=float(january4.close.iloc[-1]), cierre_sec_2022_01_04=144.42,
        referencia_usuario_ancla=10017, condicion_referencia='Comunicación del usuario; inicio y normalización de la maestra desconocidos.',
        aviso='Las ventanas se solapan, las escalas son hipótesis y no se puede identificar la ronda de la maestra por el saldo.')
    (args.salida/'metadatos.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+'\n')
    print('EJEMPLO DE 3 ENERO, APERTURA:')
    for row in records:
        if row['tipo'] == 'referencia_3_enero_apertura':
            print(row['escala'], row['estrategia'], row['patrimonio'],
                  'dd',row['caida_pct'],'tope',row['limite_bytes'])
    print('RESUMEN DE INICIOS SORTEADOS:')
    for row in summary:
        print(row['escala'],row['estrategia'],'mediana',row['mediana'],
              'peor',row['peor'],'bajo 10000',row['bajo_10000'],
              'meta 23000',row['meta_23000'])
    print('FIN',len(records),'registros de estrategias')


if __name__ == '__main__':
    main()
