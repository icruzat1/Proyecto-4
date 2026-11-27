"""Evalúa giros y cierre por objetivo en muestras emparejadas de 20.000 ticks."""
import argparse
import csv
import gzip
import hashlib
import json

import numpy as np
import pandas as pd

from calibrar_practicas23 import range_quotes
from evaluar_feedback23 import quote, replay
from giros_meta23 import LOCK, TARGET, MULTIPLIERS, account_path, directions
from identificar_practica_meta import OUT, write_csv
from mercados_contraste23 import PRIOR
from medir_meta23 import rolling
from swing_continuidad import BASE, simulate
from validate_swing import load_practices


def chart_file(folder, manifest, price_file, checksum_name):
    with (folder/manifest).open() as stream, np.load(folder/price_file, allow_pickle=False) as values:
        for row in csv.DictReader(stream):
            v = values[row['clave']]
            if len(v) != 20000 or hashlib.sha256(v.astype('<f8').tobytes()).hexdigest() != row[checksum_name]:
                raise ValueError(row['clave'])
            yield row['mercado'], row['inicio'], row['fin'], v


def scenarios(x):
    yield 'central', quote(x)
    yield 'rango_META', range_quotes(x, 100, 255)
    yield 'rango_primera', range_quotes(x, 72, 190)


def configuration():
    return [(f'{name}_Y{y}', side, y) for name, side in [('seguir', 1), ('revertir', -1)] for y in MULTIPLIERS]


def run_chart(group, market, start, end, scale, prices, chosen=None, check=False):
    assert len(prices) == 20000 and np.all((prices >= 1) & (prices <= 255))
    baseline, base_tape = simulate(prices, *BASE, True)
    models = [('Swing30', 0, 0, base_tape), ('Swing30_cierre', 0, LOCK, base_tape)]
    mult = {}
    for name, side, y in configuration():
        if chosen is not None and name != chosen:
            continue
        if y not in mult:
            mult[y] = directions(prices, y)
        models.append((name, side, LOCK, mult[y]))
    base_out = []
    for model, side, lock, sig in models:
        wealth, dd, fees, trigger, cash, shares, tape = account_path(prices, sig, side, lock, True)
        re = replay(prices, tape)
        assert (wealth, dd, fees) == re, (market, model, re, wealth, dd, fees)
        if side == 0 and not lock:
            assert baseline == wealth and np.array_equal(tape, base_tape)
        if check:
            for j in (89, 1248, 12511):
                if side:
                    y = int(model.split('_Y')[1])
                    sub_sig = directions(prices[:j], y)
                else:
                    sub_sig = simulate(prices[:j], *BASE, True)[1]
                assert np.array_equal(tape[:j], account_path(prices[:j], sub_sig, side, lock, True)[-1])
        base_out.append(dict(grupo=group, mercado=market, inicio=start, fin=end, escala=scale, modelo=model,
                             saldo=wealth, caida_pct=round(100*dd, 5), comisiones=fees, tick_cierre=trigger,
                             caja=cash, acciones=shares))
    return base_out


def describe(frame):
    z = frame.saldo
    return dict(n=len(z), aciertos=int(sum(z>=TARGET)), bajo10000=int(sum(z<10000)), sobre15000=int(sum(z>=15000)),
                mediana=float(z.median()), p90=float(z.quantile(.90)), caida_max_pct=float(frame.caida_pct.max()),
                comision_mediana=float(frame.comisiones.median()), cierres_activados=int(sum(frame.tick_cierre>=0)),
                activados_bajo_meta=int(sum((frame.tick_cierre>=0) & (z<TARGET))))


def summarize(results):
    df = pd.DataFrame(results)
    rows = []
    for (g, sc, mod), group in df.groupby(['grupo','escala','modelo'],sort=False):
        for market, sub in [('TOTAL',group), *group.groupby('mercado')]:
            rows.append(dict(grupo=g, escala=sc, modelo=mod, mercado=market, **describe(sub)))
    return rows


def choose(summary):
    rows = {r['modelo']:r for r in summary if r['grupo']=='conocidas60' and r['escala']=='central' and r['mercado']=='TOTAL'}
    return max([name for name, _, _ in configuration()],
               key=lambda name: (rows[name]['aciertos'], -rows[name]['bajo10000'], rows[name]['p90']))


def check_previous(results):
    df = pd.DataFrame(results).query("modelo=='Swing30'")
    sources = [('conocidas60', 'evaluacion_nueva.csv'), ('moviles', 'moviles.csv'), ('practicas','rondas.csv')]
    for group, file in sources:
        new = df.loc[(df.grupo==group) & df.escala.isin(['central', 'curso'])]
        old = pd.read_csv(PRIOR/file,keep_default_na=False)
        old = old.loc[(old.modelo=='Swing30') & (old.grupo=='oficial' if group=='practicas' else (old.ancla==128)&(old.escala==508))]
        checked = new.merge(old,on=['mercado','inicio'],validate='one_to_one')
        assert len(checked)==len(new)==len(old) and np.array_equal(checked.saldo,checked.final)


def save_detail(name, results):
    with gzip.open(OUT/name, 'wt',newline='',encoding='utf-8') as stream:
        w = csv.DictWriter(stream, fieldnames=list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)


def development():
    results = []
    for m, raw in load_practices().items():
        results.extend(run_chart('practicas',m,'','','curso',np.asarray(raw),check=True))
    for m,a,b,x in chart_file(PRIOR,'bloques_nuevos.csv','insumos_nuevos.npz','raw_sha256'):
        for scale,p in scenarios(x):
            results.extend(run_chart('conocidas60',m,a,b,scale,p))
    # The same 756 windows and quote definition as in the previous report.
    for m,a,b,_,p in rolling():
        results.extend(run_chart('moviles',m,a,b,'central',p))
    check_previous(results)
    summary = summarize(results)
    chosen = choose(summary)
    meta = dict(modelo=chosen, objetivo=TARGET, cierre=LOCK, protocolo_sha256=hashlib.sha256((OUT/'protocolo.md').read_bytes()).hexdigest())
    (OUT/'seleccion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    write_csv(OUT/'desarrollo_resumen.csv',summary)
    save_detail('desarrollo_rondas.csv.gz',results)
    print('Candidata congelada:',chosen)


def validation():
    config = json.loads((OUT/'seleccion.json').read_text())
    assert hashlib.sha256((OUT/'protocolo.md').read_bytes()).hexdigest() == config['protocolo_sha256']
    chosen = config['modelo']
    rows = []
    for m,a,b,x in chart_file(OUT,'reserva_fechas.csv','reserva_precios.npz','sha256'):
        for scale,p in scenarios(x):
            rows.extend(run_chart('reserva',m,a,b,scale,p,chosen,check=True))
    write_csv(OUT/'reserva_rondas.csv',rows)
    summary = summarize(rows)
    write_csv(OUT/'reserva_resumen.csv',summary)
    print(pd.DataFrame(summary).query("mercado=='TOTAL'")[['escala','modelo','n','aciertos','bajo10000','mediana','p90','caida_max_pct']].to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fase',choices=['desarrollo','reserva'])
    args = parser.parse_args()
    development() if args.fase=='desarrollo' else validation()
