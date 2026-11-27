"""Audita controles, coincidencias de calendario y margen de una compra durante la espera."""
import argparse
import json
from datetime import date
from itertools import product
from pathlib import Path

import numpy as np
from numba import njit

from capital import cargar_capital, config, operar
from evaluacion_caja import (
    ANTERIOR, MERCADOS, SALIDA, cargar, cuenta, detalle, escribir_csv, estadisticas,
    estrategias, indice_ternas, leer, preparar, reserva, validar_cuenta,
)
from cartera_ociosa import RAIZ
from datos_reserva import sessions
from escalas import crudas


def todas(d, fijo, capital):
    yield from estrategias(d, fijo)
    for nombre, regla in capital['politicas'].items():
        yield nombre, operar(d['p'], *config(regla))


@njit(cache=True)
def oportunidad(precios, acciones, proyectadas, caja, presupuesto):
    """Un par de órdenes en el mismo tramo plano. Sus fechas se eligen con retrospectiva."""
    mejor = 0
    compra = venta = lote = -1
    pico = -1
    tick_pico = -1
    for decision in range(len(precios) - 2, -1, -1):
        if acciones[decision] or proyectadas[decision]:
            pico = -1
            continue
        ejecucion = decision + 1
        precio = np.int64(precios[ejecucion])
        if pico >= 0:
            cantidad = min(63, (min(presupuesto, caja[decision]) - 5) // precio)
            neto = cantidad * (pico - precio) - 10
            if cantidad > 0 and neto > mejor:
                mejor, compra, venta, lote = neto, ejecucion, tick_pico, cantidad
        if precio >= pico:
            pico, tick_pico = precio, ejecucion
    return mejor, compra, venta, lote


def controles(fijo, capital):
    rtl = RAIZ / 'evidence/rtl/selector4_display'
    filas = []
    pruebas = {}
    for nombre, carpeta, origen in [
        ('practica', 'sw1_practica', RAIZ / 'tb/practica.csv'),
        ('apple', 'apple_reconstruida_100us', rtl / 'apple_reconstruida_100us/precios.csv'),
    ]:
        valores = leer(origen)
        assert [int(x['tick']) for x in valores] == list(range(20000))
        px = np.array([int(x['price']) for x in valores], dtype=np.uint8)
        m = dict(mercado=nombre, escala='control', clave=nombre, inicio='', fin='')
        d = preparar(m, px)
        rx = leer(rtl / carpeta / 'decisiones.csv')
        tx = leer(rtl / carpeta / 'computed.csv')
        assert len(rx) == len(tx) == len(px)
        for i, (a, b) in enumerate(zip(rx, tx)):
            c, q = d['cartera'][i]
            assert int(a['tick']) == int(b['tick']) == i
            assert int(a['precio']) == int(px[i]) and int(b['next_decision'], 16) == d['cinta'][i]
            assert int(a['decision'], 16) == (int(d['cinta'][i-1]) if i else 0)
            assert (c, q, c + int(px[i]) * q) == tuple(int(a[k]) for k in ('caja','acciones','patrimonio'))
        pasos = 0
        for n, t in todas(d, fijo, capital):
            pasos += validar_cuenta(px, t)
            if nombre == 'apple':
                f = detalle(d, n, t)
                for label, stop in [('pico', int(np.argmax(px))), ('foto', 19109)]:
                    f['patrimonio_' + label] = int(cuenta(px[:stop+1],t[:stop+1])[0])
                filas.append(f)
        pruebas[nombre] = dict(ticks=len(px), ordenes_software_rtl=len(px), cuentas_software_rtl=len(px),
                                pasos_contabilidad=pasos, reglas=pasos//len(px))
    sw = next(r for r in filas if r['regla']=='SW1')
    assert (sw['patrimonio'], sw['operaciones'], sw['comisiones'], sw['patrimonio_foto']) == (11529,18,90,10034)
    escribir_csv(SALIDA/'apple_candidatas.csv',filas)
    (SALIDA/'control_practica_apple.json').write_text(json.dumps(pruebas, indent=2)+'\n')


def auditar_oportunidades():
    # Comparación del algoritmo lineal con enumeración de todos los pares en series cortas.
    rng = np.random.default_rng(73)
    for _ in range(100):
        p = rng.integers(1, 256, 28, dtype=np.uint8)
        q = rng.integers(0, 3, len(p)) == 0
        pr = rng.integers(0, 4, len(p)) == 0
        cash = rng.integers(0, 20001, len(p))
        for budget in (2500,5000):
            v = 0
            for a in range(len(p)-2):
                for b in range(a+1,len(p)-1):
                    if q[a:b+1].any() or pr[a:b+1].any():
                        break
                    k = min(63,(min(budget,int(cash[a]))-5)//int(p[a+1]))
                    if k > 0:
                        v = max(v, k*(int(p[b+1])-int(p[a+1]))-10)
            assert oportunidad(p,q,pr,cash,budget)[0] == v
    filas = []
    for panel in ('R','S'):
        for m, raw in reserva(SALIDA/panel):
            if m['escala'] not in ('banda25','banda50'):
                continue
            p = np.frombuffer(raw, np.uint8)
            d = preparar(m,p)
            q = d['cartera'][:,1]
            for budget in (2500,5000):
                neto, a, b, k = oportunidad(p,q,d['acciones'],d['cartera'][:,0],budget)
                if neto:
                    assert 0 < a < b < len(p) and np.all(q[a-1:b]==0) and np.all(d['acciones'][a-1:b]==0)
                    assert k*(int(p[b])-int(p[a]))-10 == neto
                filas.append(dict(tanda=panel, mercado=m['mercado'], clave=m['clave'], escala=m['escala'],
                                  presupuesto=budget, ganancia_maxima=neto, tick_compra=a, tick_venta=b, acciones=k,
                                  ticks_disponibles=int(np.count_nonzero((q==0)&(d['acciones']==0)))))
    escribir_csv(SALIDA/'oportunidad_retrospectiva.csv', filas)


def calendario():
    calendario = list(sessions(date(2022,1,1),date(2026,11,25)))
    def por_mercado(ruta):
        conjunto = {m:set() for m in MERCADOS}
        for r in leer(ruta):
            ini, fin = (date.fromisoformat(r[x][:10]) for x in ('inicio','fin'))
            dias = {s for s in calendario if ini<=s<=fin}
            assert len(dias)==52
            conjunto[r['mercado']].update(dias)
        return conjunto
    sets = {z:por_mercado((SALIDA if z in ('R','S') else ANTERIOR)/z/'sorteo25.csv') for z in 'NOPQRS'}
    sets['desarrollo'] = por_mercado(ANTERIOR/'desarrollo_movil.csv')
    filas=[]
    for z, e, m in product('RS', ('desarrollo','N','O','P','Q','R','S','N/O/P/Q'), MERCADOS):
        a=sets[z][m]
        b=set().union(*(sets[v][m] for v in 'NOPQ')) if e=='N/O/P/Q' else sets[e][m]
        assert len(a)==260
        count=len(a&b)
        if e=='desarrollo' or (e in ('R','S') and e!=z):
            assert count==0
        filas.append(dict(tanda=z, comparacion=e, mercado=m, sesiones=len(a), comunes=count,
                          porcentaje=round(100*count/len(a),2)))
    escribir_csv(SALIDA/'calendario.csv',filas)


def sensibilidad(rutas, fijo, capital):
    base = {}
    for z in 'RS':
        for pref in ('','capital_'):
            for r in leer(SALIDA/(pref+z+'_rondas.csv')):
                kk = z,r['clave'],r['regla'],r['escala']
                assert kk not in base or base[kk]==int(r['patrimonio'])
                base[kk]=int(r['patrimonio'])
    filas = []
    for z,m,usd,ref,tiempo in crudas(rutas,True,paneles={z:SALIDA/z for z in 'RS'}):
        assert len(tiempo)==20000 and len(set(tiempo.date))==52
        for ancla, pendiente in product(('previo128','112','165','212'), (254,508)):
            # Para el punto oficial, reproducir exactamente la aritmética de la fuente original.
            continuo = 128 + pendiente*(usd/ref-1) if ancla=='previo128' else int(ancla)+(pendiente/ref)*(usd-usd[0])
            p = np.clip(np.rint(continuo),1,255).astype(np.uint8)
            d = preparar(m,p)
            for n,t in todas(d,fijo,capital):
                w = int(cuenta(p,t)[0])
                if ancla=='previo128':
                    assert w==base[z,m['clave'],n,'banda25' if pendiente==508 else 'banda50']
                filas.append(dict(tanda=z,clave=m['clave'],mercado=m['mercado'],ancla=ancla,pendiente=pendiente,
                                  regla=n,patrimonio=w,toca_uno=int(p.min()==1)))
    resumen = []
    for z,a,g in product('RS', ('previo128','112','165','212'), (254,508)):
        subset = [r for r in filas if (r['tanda'],r['ancla'],r['pendiente'])==(z,a,g)]
        b = [r for r in subset if r['regla']=='SW1']
        ind = indice_ternas([r['mercado'] for r in b])
        for n in dict.fromkeys(r['regla'] for r in subset):
            rs = [r for r in subset if r['regla']==n]
            assert len(rs)==25 and [r['clave'] for r in rs]==[r['clave'] for r in b]
            w = [r['patrimonio'] for r in rs]
            st = estadisticas(w,[r['patrimonio'] for r in b],ind)
            resumen.append(dict(tanda=z,ancla=a,pendiente=g,regla=n,media_ronda=round(float(np.mean(w)),2),
                                rondas_con_uno=sum(r['toca_uno'] for r in rs),**st))
    escribir_csv(SALIDA/'sensibilidad.csv', resumen)


if __name__ == '__main__':
    par = argparse.ArgumentParser(description=__doc__)
    par.add_argument('paso', choices=('controles','conversiones'))
    for k in ('panel','amd','meta','tesla'):
        par.add_argument('--'+k,type=Path)
    args = par.parse_args()
    fijo, capital = cargar(), cargar_capital()
    if args.paso=='controles':
        controles(fijo, capital)
        auditar_oportunidades()
        calendario()
    else:
        rutas = {k:getattr(args,k) for k in ('panel','amd','meta','tesla')}
        if not all(rutas.values()):
            par.error('Se requieren las cuatro fuentes originales')
        sensibilidad(rutas,fijo,capital)

