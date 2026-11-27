"""Identifica y reconstruye las prácticas con ajuste temporalmente separado."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from evaluar_feedback23 import quote
from identificar_practica_meta import (OUT, EVIDENCE, WINDOW, best_window, check_prediction,
    regression, series_by_session, source_data, write_csv)
from mercados_contraste23 import raw_markets
from swing_continuidad import BASE, simulate
from validate_swing import load_practices


def range_quotes(x, lo, hi):
    if x.max() == x.min():
        return np.full(len(x), (lo+hi)//2, dtype=np.int64)
    return np.clip(np.rint(lo+(hi-lo)*(x-x.min())/(x.max()-x.min())), 1, 255).astype(np.int64)


def minimax(x, y):
    # Fit the midpoint of the narrowest band containing the bins; at clipping
    # endpoints the real-valued price has only one bound. Centered x is numerically stable.
    u = x-x[0]
    upper = y < 255
    lower = y > 1
    au = np.column_stack((u[upper], np.ones(sum(upper)), -np.ones(sum(upper))))
    al = np.column_stack((-u[lower], -np.ones(sum(lower)), -np.ones(sum(lower))))
    opt = linprog([0., 0., 1.], A_ub=np.vstack((au, al)), b_ub=np.r_[y[upper], -y[lower]],
                  bounds=[(0, None), (None, None), (0, None)], method='highs')
    if not opt.success:
        raise ValueError(opt.message)
    slope, center, _ = opt.x
    return slope, center - slope*x[0]


def more_markets():
    hist = EVIDENCE/'mediana25_historica'
    for m in ('AAPL', 'AMD', 'NFLX'):
        if m != 'NFLX':
            paths = [hist/f'feb_{m.lower()}.csv.gz', EVIDENCE/f'ventanas_52/{m.lower()}.csv.gz']
            d = pd.concat([pd.read_csv(f) for f in paths])
            yield m, 'GetData', pd.Series(d.close.to_numpy(), index=pd.to_datetime(d.utc, utc=True))
        if m != 'AMD':
            d = pd.read_csv(hist/f'ucsd_{m}.csv.gz')
            t = pd.to_datetime(d.date) + pd.to_timedelta(569+d.minute, unit='min')
            yield m, 'UCSD', pd.Series(d.close.to_numpy(), index=t.dt.tz_localize('America/New_York'))


def calibrate(label, m, source, series, start, y, rows, scoring, raw_kept):
    raw = series.iloc[start:start+len(y)]
    if len(raw) < len(y):
        return
    x = raw.to_numpy(dtype=float)
    raw_kept[label+'_'+source] = x
    lo, hi = int(min(y)), int(max(y))
    for method, fit in (('MCO', regression), ('minimax', minimax)):
        slope, const = fit(x[:WINDOW], y[:WINDOW])
        exact, near, mae = check_prediction(x[WINDOW:], y[WINDOW:], slope, const)
        pred = np.clip(np.rint(slope*x+const), 1, 255).astype(np.int64)
        rows.append(dict(practica=label, mercado=m, fuente=source, metodo=method, desde=str(raw.index[0]),
                         hasta=str(raw.index[-1]), pendiente=slope, constante=const, cierre_inicial=x[0],
                         ancla_continua=slope*x[0]+const, escala_relativa=slope*x[0],
                         ajuste_exactos=int(sum(pred[:WINDOW]==y[:WINDOW])), validacion_n=len(y)-WINDOW,
                         validacion_exactos=exact, validacion_hasta1=near, mae=mae))
        scoring.append(score(label, source, method, pred, y))
    for name, p in [('curso', y), ('central_128_508', quote(x)), ('solo_apertura', quote(x, int(y[0]), 508)),
                    ('solo_pendiente', quote(x, 128, slope*x[0])), ('extremos_del_tramo', range_quotes(x,lo,hi))]:
        scoring.append(score(label, source, name, p, y))


def score(label, source, method, p, official):
    saldo, orders = simulate(p, *BASE, True)
    return dict(practica=label, fuente=source, metodo=method, ticks=len(p), exactos=int(sum(p==official)),
                error_hasta1=int(sum(abs(p-official)<=1)), error_max=int(max(abs(p-official))),
                minimo=int(min(p)), maximo=int(max(p)), abre=int(p[0]), swing30=int(saldo))


def run(folder):
    pub = {k:np.asarray(v, dtype=np.int64) for k,v in load_practices().items()}
    rows, reconstruction, extra, raw_kept = [], [], [], {}
    # Independent start search for the first practice; only touch validation after start is fixed.
    import itertools
    for m, name, source in itertools.chain(raw_markets(folder), more_markets()):
        _, s, _ = next(series_by_session(name, source, False))
        x = s.to_numpy(dtype=float)
        dates = s.index.to_numpy(dtype='datetime64[m]')
        gaps = np.flatnonzero(np.diff(dates) > np.timedelta64(7, 'D')) + 1
        bounds = np.r_[0, gaps, len(x)]
        candidates = []
        for a,b in zip(bounds[:-1], bounds[1:]):
            match = best_window(x[a:b], pub['anterior'][:WINDOW])
            if match:
                r, i, _ = match
                candidates.append((r, a+i, b))
        if not candidates:
            continue
        r, i, end = max(candidates)
        y = pub['anterior']
        slope, bias = regression(x[i:i+WINDOW], y[:WINDOW])
        v = check_prediction(x[i+WINDOW:i+2*WINDOW], y[WINDOW:2*WINDOW], slope, bias)
        passed = r > .99 and v[1] >= .95*WINDOW
        extra.append(dict(mercado=m, fuente=name, fecha=str(s.index[i]), correlacion=r, val_exacto=v[0], val_hasta1=v[1], pasa=int(passed)))
        if passed and i+len(y) <= end:
            calibrate('anterior', m, name, s, i, y, rows, reconstruction, raw_kept)

    starts = pd.read_csv(OUT/'identificacion_meta.csv')
    for source, series, _ in source_data(folder):
        v = starts.loc[(starts.fuente==source) & (starts.sesion=='regular') & (starts.paso==1)
                       & (starts.tick==0) & (starts.pasa==1)]
        if len(v) == 0:
            continue
        _, s, _ = next(series_by_session(source, series, False))
        pos = s.index.get_loc(pd.Timestamp(v.iloc[0].inicio_ajuste))
        for a in starts.loc[(starts.fuente==source) & (starts.sesion=='regular') & (starts.paso==1) & (starts.pasa==1)].itertuples():
            assert s.index[pos+a.tick] == pd.Timestamp(a.inicio_ajuste)
        calibrate('meta', 'META', source, s, pos, pub['meta'], rows, reconstruction, raw_kept)
    write_csv(OUT/'busqueda_primera.csv', extra)
    write_csv(OUT/'calibracion_practicas.csv', rows)
    write_csv(OUT/'reconstruccion_swing.csv', reconstruction)
    np.savez_compressed(OUT/'practicas_identificadas.npz', **raw_kept)
    print(pd.DataFrame(rows)[['practica','mercado','fuente','metodo','desde','hasta','validacion_exactos']].to_string(index=False))
    print(pd.DataFrame(reconstruction)[['practica','fuente','metodo','exactos','swing30']].to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parquets', type=Path)
    run(parser.parse_args().parquets)
