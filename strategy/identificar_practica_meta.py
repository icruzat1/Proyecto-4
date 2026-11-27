"""Busca si una serie del curso es una transformación afín de cierres observados."""
import argparse
import csv
import gzip
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import oaconvolve

from fuentes_feedback23 import sessions
from validate_swing import load_practices

EVIDENCE = Path(__file__).resolve().parents[1] / 'evidence' / 'competition'
OUT = EVIDENCE / 'contraste_maestra23'
WINDOW = 2000
OFFSETS = (0, 6000, 12000, 16000)


def write_csv(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def source_data(folder):
    import json
    from datetime import timedelta
    previous = EVIDENCE / 'feedback_23k'
    pinned = json.loads((previous / 'fuentes_suplemento.json').read_text())
    meta = next(row for row in pinned if row['mercado'] == 'META')
    path = folder / 'hf_META.parquet'
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta['sha256']:
        raise ValueError('El archivo de META no coincide con la revisión fijada')
    df = pd.read_parquet(path, columns=['ts', 'close', 'volume'])
    df = df.loc[df.volume > 0].set_index('ts')
    yield 'Syncster', df.close, True

    path = folder / 'FB.parquet'
    if path.exists():
        raw = path.read_bytes()
        expected = next(x[4] for x in json.loads((previous / 'fuentes.json').read_text()) if x[5] == path.name)
        if hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != expected:
            raise ValueError('El archivo de FB no coincide con la revisión fijada')
        df = pd.read_parquet(path, columns=['BarDateTime', 'LastTradePrice', 'TotalTrades'])
        yield 'AlgoSeek', df.loc[df.TotalTrades > 0].set_index('BarDateTime').LastTradePrice, True

    old = EVIDENCE / 'mediana25_historica'
    parts = [pd.read_csv(f) for f in (old / 'feb_meta.csv.gz', EVIDENCE / 'ventanas_52/meta.csv.gz')]
    df = pd.concat(parts, ignore_index=True)
    yield 'GetData', pd.Series(df.close.to_numpy(), index=pd.to_datetime(df.utc, utc=True)), False
    with gzip.open(old / 'ucsd_FB.csv.gz', 'rt') as stream:
        df = pd.read_csv(stream)
    stamp = pd.to_datetime(df.date) + timedelta(hours=9, minutes=30) + pd.to_timedelta(df.minute - 1, unit='min')
    yield 'UCSD-FB', pd.Series(df.close.to_numpy(), index=stamp.dt.tz_localize('America/New_York')), False


def series_by_session(name, series, extended):
    s = series.astype('float64').sort_index()
    s = s.loc[np.isfinite(s) & (s > 0)]
    if s.index.has_duplicates:
        raise ValueError(f'Fechas duplicadas en {name}')
    local = s.index.tz_convert('America/New_York')
    clock = np.asarray(local.hour * 60 + local.minute)
    if extended:
        mask = (clock >= 240) & (clock < 1200)
        yield 'extendida', s.loc[mask], clock[mask]
    day_id = local.tz_localize(None).to_numpy(dtype='datetime64[D]')
    dates, back = np.unique(day_id, return_inverse=True)
    cal = sessions(dates[0].item(), dates[-1].item())
    close = np.array([cal.get(d.item(), 0) for d in dates])
    mask = (clock >= 570) & (clock < close[back])
    yield 'regular', s.loc[mask], clock[mask]


def best_window(x, needle):
    """All training starts that also have a complete, untouched next window."""
    n = len(needle)
    count = len(x) - 2 * n + 1
    if count <= 0:
        return None
    # Center the price base before squaring to reduce cancellation in flat windows.
    x = np.asarray(x[:count+n-1], dtype=np.float64)
    x = x - x.mean()
    y = needle - np.mean(needle)
    sums = np.empty(len(x) + 1)
    sums[0] = 0
    np.cumsum(x, out=sums[1:])
    sq = np.empty_like(sums)
    sq[0] = 0
    np.cumsum(x*x, out=sq[1:])
    ss = sq[n:] - sq[:-n] - (sums[n:] - sums[:-n])**2 / n
    den = np.sqrt(np.maximum(ss, 0) * (y @ y))
    cov = oaconvolve(x, y[::-1], mode='valid')
    corr = np.divide(cov, den, out=np.full(count, -np.inf), where=den > 1.e-7)
    i = int(np.argmax(corr))
    if not np.isfinite(corr[i]):
        return None
    return float(np.clip(corr[i], -1, 1)), i, count


def sampled_indices(clock, step, mode):
    for phase in range(step):
        if mode == 'observaciones':
            yield np.arange(phase, len(clock), step, dtype=np.int64)
        else:
            yield np.flatnonzero(clock % step == phase)


def regression(x, y):
    dx = x - x.mean()
    slope = (dx @ (y - y.mean())) / (dx @ dx)
    return float(slope), float(y.mean() - slope*x.mean())


def check_prediction(x, y, slope, intercept):
    pred = np.clip(np.rint(slope*x + intercept), 1, 255)
    err = np.abs(pred - y)
    return (int(np.count_nonzero(err == 0)), int(np.count_nonzero(err <= 1)), float(np.mean(err)))


def scan(name, kind, prices, clock, official, offsets=OFFSETS):
    raw = prices.to_numpy(dtype=float)
    timestamps = prices.index.tz_convert('UTC')
    # Avoid joining separate calendar segments across large holes in a source.
    gaps = np.flatnonzero(np.diff(timestamps.to_numpy(dtype='datetime64[m]')) > np.timedelta64(7, 'D')) + 1
    bounds = np.r_[0, gaps, len(raw)]
    rows = []
    for step in (1, 2, 5):
        for mode in (('observaciones',) if step == 1 else ('observaciones', 'reloj')):
            best = {}
            counts = {off: 0 for off in offsets}
            for lo, hi in zip(bounds[:-1], bounds[1:]):
                for ids in sampled_indices(clock[lo:hi], step, mode):
                    ids += lo
                    if len(ids) < 2*WINDOW:
                        continue
                    x = raw[ids]
                    for off in offsets:
                        y = official[off:off+WINDOW]
                        got = best_window(x, y)
                        if got is None:
                            continue
                        r, i, count = got
                        counts[off] += count
                        if off in best and r <= best[off][0]:
                            continue
                        end = min(len(ids), i + len(official) - off)
                        best[off] = (r, ids[i:end].copy())
            for off, (r, ids) in sorted(best.items()):
                y = official[off:off+WINDOW]
                x = raw[ids]
                slope, intercept = regression(x[:WINDOW], y)
                val = check_prediction(x[WINDOW:2*WINDOW], official[off+WINDOW:off+2*WINDOW], slope, intercept)
                rest = check_prediction(x[WINDOW:], official[off+WINDOW:off+len(x)], slope, intercept)
                rows.append(dict(fuente=name, sesion=kind, paso=step, muestreo=mode, tick=off,
                                 inicios=counts[off], desde_fuente=str(timestamps[0]), hasta_fuente=str(timestamps[-1]),
                                 inicio_ajuste=str(timestamps[ids[0]]), inicio_validacion=str(timestamps[ids[WINDOW]]),
                                 correlacion=round(r, 8), pendiente=round(slope, 9), constante=round(intercept, 6),
                                 val_exacto=val[0], val_error_hasta1=val[1], val_n=WINDOW, val_mae=round(val[2], 5),
                                 resto_n=len(x)-WINDOW, resto_exacto=rest[0], resto_error_hasta1=rest[1],
                                 pasa=int(r > .99 and val[1] >= .95*WINDOW)))
    return rows


def positive_control():
    rng = np.random.default_rng(2303)
    raw = 100 + np.cumsum(rng.normal(0, .17, 55000))
    stamps = pd.date_range('2020-01-02', periods=len(raw), freq='min', tz='UTC')
    idx = 1017 + 2*np.arange(20000)
    public = np.clip(np.rint(150 + 2*(raw[idx] - raw[idx[0]])), 1, 255)
    clock = np.arange(len(raw))
    rows = scan('control_inyectado', 'sintetica', pd.Series(raw, index=stamps), clock, public, (0,))
    winner = max(rows, key=lambda row: row['correlacion'])
    if winner['paso'] != 2 or pd.Timestamp(winner['inicio_ajuste']) != stamps[idx[0]] or not winner['pasa']:
        raise AssertionError(winner)
    return winner


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('parquets', type=Path)
    args = ap.parse_args()
    ctl = positive_control()
    write_csv(OUT/'control_identificacion.csv', [ctl])
    official = np.asarray(load_practices()['meta'], dtype=float)
    rows = []
    for name, data, ext in source_data(args.parquets):
        for kind, series, clock in series_by_session(name, data, ext):
            part = scan(name, kind, series, clock, official)
            rows.extend(part)
            top = max(part, key=lambda x:x['correlacion'])
            print(name, kind, len(series), top['tick'], top['correlacion'], top['val_exacto'], top['val_error_hasta1'], flush=True)
    write_csv(OUT/'identificacion_meta.csv', rows)


if __name__ == '__main__':
    main()
