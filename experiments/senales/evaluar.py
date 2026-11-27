"""Estudio pareado P32. Desde la raíz: python experiments/senales/evaluar.py."""
import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from observador import ROOT, BAJA, REBOTE, Filtro, Giro32, Brujula, Observador
sys.path.insert(0, str(ROOT / 'tools'))
from comparar_practicas import leer_practica
from ancla import AnclaTrader
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader
from reference import INITIAL_CASH, COMMISSION

OUT = ROOT / 'evidence/competition/senales_paralelas'
DATA = OUT.parent
BASE = {'Ancla': AnclaTrader, 'Swing v2': Swing30V2Trader, 'Swing v2.1': Swing30V21Trader,
        'Swing v3': Swing30V3Trader, 'Swing v3.1': Swing30V31Trader}
ALIAS = {'Ancla': 'ancla', 'Swing v2': 'swing30_v2', 'Swing v3': 'swing30_v3',
         'No operar': 'no_operar', 'Banco': 'comprar_mantener_banco'}


def leer(f):
    with f.open(encoding='utf-8-sig', newline='') as s:
        return list(csv.DictReader(s))


def guardar(f, filas):
    with (OUT / f).open('w', encoding='utf-8', newline='') as s:
        w = csv.DictWriter(s, list(filas[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(filas)


def series():
    p = bytes(leer_practica())
    yield ('practica', 'practica', 'curso', '', '', p)
    yield ('reinicio', 'segunda_mitad', 'curso', '', '', p[10000:])
    fechas = defaultdict(list)
    for nombre, folder, mapa, npz, hash_col, esperado in (
        ('historicos_60', 'feedback_23k', 'bloques_nuevos.csv', 'insumos_nuevos.npz', 'raw_sha256', 60),
        ('reserva_26', 'contraste_maestra23', 'reserva_fechas.csv', 'reserva_precios.npz', 'sha256', 26)):
        manifiesto = leer(DATA / folder / mapa)
        with np.load(DATA / folder / npz, allow_pickle=False) as insumos:
            assert set(insumos.files) == {r['clave'] for r in manifiesto} and len(manifiesto) == esperado
            for r in manifiesto:
                mercado, inicio, fin = (r[k] for k in ('mercado', 'inicio', 'fin'))
                assert all(fin < a or inicio > b for a, b in fechas[mercado]), (mercado, inicio, fin)
                fechas[mercado].append((inicio, fin))
                bruto = insumos[r['clave']]
                assert bruto.shape == (20000,) and sha256(bruto.astype('<f8').tobytes()).hexdigest() == r[hash_col]
                precios = np.clip(np.rint(128 + 508 * (bruto / bruto[0] - 1)), 1, 255).astype('uint8')
                yield (nombre, r['clave'], mercado, inicio, fin, precios.tobytes())
    manifiesto = leer(OUT/'sorteo_52.csv')
    with np.load(OUT/'sorteo_52.npz',allow_pickle=False) as ar:
        assert {r['clave'] for r in manifiesto} == set(ar.files)
        for r in manifiesto:
            for j,esc in enumerate(('movil','centrada')):
                p = ar[r['clave']][j].tobytes()
                assert len(p)==20000 and int(r['sesiones'])==52 and sha256(p).hexdigest() == r['sha_'+esc]
                yield ('azar_'+r['etapa']+'_'+esc,r['clave'],r['mercado'],r['inicio'],r['fin'],p)


def contabilizar(p, tape):
    """Segundo libro, reconstruido solamente con bytes diferidos, sin el objeto de estrategia."""
    caja, acciones, n, pico, dd = INITIAL_CASH, 0, 0, INITIAL_CASH, 0.
    for x, d in zip(p, b'\0' + tape):
        q = d & 63
        if d >> 6 == 1:
            q = min(q, max(0, caja - COMMISSION) // x)
            if q:
                caja -= q * x + COMMISSION
                acciones += q
                n += 1
        elif d >> 6 == 2:
            q = min(q, acciones)
            if q and caja + q * x >= COMMISSION:
                caja += q * x - COMMISSION
                acciones -= q
                n += 1
        patrimonio = caja + acciones * x
        pico = max(pico, patrimonio)
        dd = max(dd, (pico - patrimonio) / pico)
    return caja, acciones, n, round(100 * dd, 4)


def probar_serie(job):
    grupo, clave, mercado, inicio, fin, p = job
    obs = Observador()
    flags = bytes(obs.recibir(x) for x in p)
    base_info = dict(grupo=grupo, clave=clave, mercado=mercado, inicio=inicio, fin=fin,
                     ticks=len(p), sha_precios=sha256(p).hexdigest())
    res = []

    def fila(nombre, caja, q, ordenes, dd, tape=None, vetos=0, primero=-1):
        res.append(dict(**base_info, estrategia=nombre, cierre=caja+q*p[-1], ordenes=ordenes,
                        comisiones=COMMISSION*ordenes, caida_pct=dd, caja=caja, acciones=q,
                        vetos=vetos, primer_veto=primero,
                        sha_ordenes='' if tape is None else sha256(tape).hexdigest()))

    fila('No operar', INITIAL_CASH, 0, 0, 0)
    n = (INITIAL_CASH - COMMISSION) // p[0]
    resto = INITIAL_CASH - COMMISSION - n * p[0]
    pico, dd = INITIAL_CASH, 0.
    for x in p:
        eq = resto + n * x
        pico = max(pico, eq)
        dd = max(dd, (pico - eq) / pico)
    fila('Banco', resto, n, 1, round(100*dd, 4))

    def evaluar(nombre, t, con_flags):
        if con_flags:
            tape = bytes(t.decidir(x, f) for x, f in zip(p, flags))
        else:
            tape = bytes(t.receive(x) for x in p)
        caja, q, n, dd = contabilizar(p, tape)
        assert (caja, q, n) == (t.account.cash, t.account.shares, t.account.orders)
        fila(nombre, caja, q, n, dd, tape, getattr(t, 'intentos_vetados', 0), getattr(t, 'primer_veto', -1))
    for nombre, cls in BASE.items():
        evaluar(nombre, cls(), False)
        evaluar(nombre + ' + filtro', Filtro(cls()), True)
    evaluar('Giro32', Giro32(), True)
    evaluar('Brújula', Brujula(), True)
    # Horizonte estrictamente ex post. Un único punto fijo por bloque y tramos futuros no solapados.
    conteos = Counter()
    for i in range(32 + 16, len(p) - 32, 32):
        dx = p[i+32] - p[i]
        sentido = 'sube' if dx > 0 else 'baja' if dx < 0 else 'igual'
        clase = ('baja_con_rebote' if flags[i] & REBOTE else 'baja_sin_rebote') if flags[i] & BAJA else 'resto'
        conteos[clase, sentido] += 1
    diag = [dict(**base_info, condicion=c, sube=conteos[c,'sube'], igual=conteos[c,'igual'], baja=conteos[c,'baja'])
            for c in ('baja_con_rebote','baja_sin_rebote','resto')]
    return res, diag


def resumir(filas):
    resumen, pares = [], []
    for g in dict.fromkeys(r['grupo'] for r in filas):
        conjunto = [r for r in filas if r['grupo'] == g]
        for m in ['TOTAL'] + sorted({r['mercado'] for r in conjunto}):
            panel = [r for r in conjunto if m == 'TOTAL' or r['mercado'] == m]
            mapas = {n:{r['clave']:r for r in panel if r['estrategia'] == n} for n in dict.fromkeys(r['estrategia'] for r in panel)}
            for n, d in mapas.items():
                cierres = [r['cierre'] for r in d.values()]
                assert d.keys() == mapas['Banco'].keys()
                resumen.append(dict(grupo=g, mercado=m, estrategia=n, rondas=len(d), mediana=median(cierres),
                        pierde=sum(x < INITIAL_CASH for x in cierres), meta23=sum(x >= 23000 for x in cierres),
                        supera_banco=sum(r['cierre'] > mapas['Banco'][k]['cierre'] for k,r in d.items()),
                        peor_cierre=min(cierres), mediana_caida=median(r['caida_pct'] for r in d.values()),
                        peor_caida=max(r['caida_pct'] for r in d.values()), mediana_ordenes=median(r['ordenes'] for r in d.values()),
                        mediana_comisiones=median(r['comisiones'] for r in d.values())))
            for n in BASE:
                for comparada in (n+' + filtro', 'Giro32', 'Brújula'):
                    a, b = mapas[n], mapas[comparada]
                    diff = [b[k]['cierre']-a[k]['cierre'] for k in a]
                    ddr = [b[k]['caida_pct']-a[k]['caida_pct'] for k in a]
                    pares.append(dict(grupo=g, mercado=m, base=n, comparada=comparada, rondas=len(a),
                        gana=sum(x>0 for x in diff), empata=diff.count(0), pierde=sum(x<0 for x in diff),
                        delta_pareada=median(diff), delta_peor=min(diff), delta_mejor=max(diff),
                        delta_caida_pareada=round(median(ddr),4), menor_caida=sum(x<0 for x in ddr)))
    return resumen, pares


def cotejar(filas):
    huellas = {(r['grupo'], r['clave'], r['estrategia']):r for r in leer(DATA/'ancla_vs_swing/rondas.csv')}
    cinco = {(r['estrategia'],r['prueba']):r for r in leer(DATA/'mejoras_cinco/comparacion_cinco.csv')}
    checks = Counter()
    for r in filas:
        nombre, grupo = r['estrategia'], r['grupo']
        if nombre in ALIAS and grupo in ('historicos_60','reserva_26','practica'):
            a = huellas[grupo, r['clave'], ALIAS[nombre]]
            assert (r['cierre'], r['ordenes'], r['caida_pct'], r['sha_precios'], r['sha_ordenes']) == (
                int(a['cierre']),int(a['ordenes']),float(a['caida_max_pct']),a['sha256_precios'],a['sha256_ordenes_calculadas'])
            checks['contra_huellas_y_metricas_archivadas'] += 1
        if nombre in BASE and grupo in ('practica','reinicio'):
            a = cinco[nombre,'completa_continua' if grupo=='practica' else 'segunda_mitad_reinicio']
            assert (r['cierre'],r['ordenes'],r['caida_pct']) == (int(a['patrimonio']),int(a['ordenes']),float(a['caida_max_pct']))
            checks['contra_reporte_cinco'] += 1
    return checks


def main(jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    trabajos = list(series())
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        resultados = list(ex.map(probar_serie, trabajos, chunksize=2))
    filas = [r for f,_ in resultados for r in f]
    diagnosticos = [r for _,d in resultados for r in d]
    checks = cotejar(filas)
    resumen, pares = resumir(filas)
    for nombre, r in [('rondas.csv',filas),('resumen.csv',resumen),('pareadas.csv',pares),('direccion_32.csv',diagnosticos)]:
        guardar(nombre,r)
    print(dict(checks), len(trabajos), 'series', len(filas), 'resultados')
    print('Práctica: ', [(r['estrategia'],r['cierre']) for r in filas if r['grupo']=='practica'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jobs',type=int,default=3)
    main(ap.parse_args().jobs)
