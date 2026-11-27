"""Repetición de la reconstrucción de Apple, fuente real y controles técnicos de práctica."""
import argparse
import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from funciones import (OUT,HIST,ROOT,FRIO,estado,cuenta,compras_por_nivel,
                       cartera_fraccionaria,bot_revisor,escribir_csv,validar_cuenta)
from asignacion import cinta_regla
from datos_reserva import FUENTES,huella_archivo,sessions
sys.path.insert(0,str(ROOT/'tools'))
from assemble import assemble
from emulate import Machine

def leer(p):
    with p.open() as f:
        return list(csv.DictReader(f))

def ensayos(p):
    _,_,base,_=estado(p,FRIO)
    modelo=json.loads((OUT/'asignacion_congelada.json').read_text())['modelo']
    return {'SW1':base,'Claude':bot_revisor(p,1),'Gemini':bot_revisor(p,3),'Grok':bot_revisor(p,6),
            'una_por_nivel':compras_por_nivel(p,False),'presupuesto_tercios':compras_por_nivel(p,True),
            'mitad_previa':cartera_fraccionaria(p,False),
            **{n:cinta_regla(n,p,base,modelo) for n in ('mitad_directa','seguir','contraria','eleccion_temprana')}}

def tramos_ancla(precios, reloj, corte, caso):
    _, final, _, cartera = estado(precios, FRIO)
    precios = precios.astype(np.int64)
    caja, acciones = cartera.T
    valor = caja + precios * acciones
    ganancia_por_precio = acciones[:-1] * np.diff(precios)
    comisiones = 5 * (np.diff(acciones) != 0)
    assert np.array_equal(np.diff(valor), ganancia_por_precio - comisiones)
    pico = int(np.argmax(precios[:corte + 1]))
    limites = (0, pico, corte, len(precios) - 1)
    nombres = ('inicio_a_primer_maximo', 'maximo_a_foto_dia_50', 'foto_a_cierre')
    filas = []
    for etiqueta, a, b in zip(nombres, limites, limites[1:]):
        assert a < b
        filas.append(dict(caso=caso, tramo=etiqueta, inicio=reloj[a].isoformat(), fin=reloj[b].isoformat(),
                          precio_inicial=int(precios[a]), precio_final=int(precios[b]), pasos=b-a,
                          acciones_inicio=int(acciones[a]), acciones_final=int(acciones[b]),
                          pct_pasos_sin_acciones=round(100 * np.mean(acciones[a:b] == 0), 2),
                          pct_patrimonio_medio_invertido=round(100 * np.mean(precios[a:b]*acciones[a:b]/valor[a:b]), 2),
                          bruto_por_precios=int(ganancia_por_precio[a:b].sum()), comisiones=int(comisiones[a:b].sum()),
                          resultado_neto=int(valor[b] - valor[a]), patrimonio_final=int(valor[b])))
    assert sum(r['resultado_neto'] for r in filas) == final - 10000
    return filas


def apple(path):
    assert huella_archivo(path)==FUENTES['AAPL'][1]
    tabla=pq.read_table(path,columns=['timestamp','symbol','close','volume'],filters=[('symbol','=','AAPL')],
                        arrow_extensions_enabled=False,page_checksum_verification=True).to_pandas()
    reloj=pd.DatetimeIndex(pd.to_datetime(tabla.timestamp,utc=True)).tz_convert('America/New_York')
    cal=sessions(date(2022,7,1),date(2022,10,10));mins=reloj.hour*60+reloj.minute
    x=tabla.close.to_numpy(float)
    ok=(mins>=570)&(mins<pd.Series(reloj.date).map(cal).fillna(0).to_numpy())&(x>0)&np.isfinite(x)&(tabla.volume.to_numpy()>0)
    reloj=reloj[ok];x=x[ok]
    antes=OUT.parent/'torneo'
    cali=json.loads((antes/'calibracion_apple.json').read_text())
    compatibles=[r for r in leer(antes/'calibracion_apple_candidatos.csv') if int(r['desvio_corte'])==cali['min_abs_error_parcial']]
    assert len(compatibles)==6
    res=[]
    exposicion=[]
    for j,r in enumerate(compatibles):
        s=reloj.searchsorted(pd.Timestamp(r['inicio']));datos=x[s:s+20000]
        assert len(datos)==20000 and len(set(reloj[s:s+20000].date))==52
        p=np.clip(np.rint(112+float(r['ganancia'])*(datos/datos[0]-1)+float(r['residuo'])),1,255).astype(np.uint8)
        corte=int(r['tick_corte'])
        exposicion.extend(tramos_ancla(p,reloj[s:s+20000],corte,j+1))
        for n,o in ensayos(p).items():
            w,nops,fee,dd,*_=cuenta(p,o);parcial=cuenta(p[:corte+1],o[:corte+1])[0]
            if n=='SW1':assert w==int(r['final_sim']) and parcial==int(r['parcial'])
            res.append(dict(caso=j+1,seleccion_previa=int(j==0),inicio=r['inicio'],pendiente=r['ganancia'],tick_corte=corte,regla=n,
                            parcial=int(parcial),final=int(w),comisiones=int(fee),caida_pct=round(dd,2)))
    escribir_csv(OUT/'apple_reconstruida.csv',res)
    escribir_csv(OUT/'apple_tramos_ancla.csv',exposicion)
    print('Apple principal',[(r['regla'],r['parcial'],r['final']) for r in res if r['seleccion_previa']],flush=True)

def practica():
    p=np.array([int(r['price']) for r in leer(ROOT/'tb/practica.csv')],np.uint8)
    assert len(p)==20000 and hashlib.sha256(p.tobytes()).hexdigest()=='1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113'
    _,_,base,car=estado(p,FRIO)
    cpu=Machine(assemble((ROOT/'sw/trade_ancla.s').read_text()),'baseline')
    for i,v in enumerate(p):
        out,_=cpu.receive(int(v));assert (out,cpu.reg[2],cpu.reg[3])==(int(base[i]),int(car[i,0]),int(car[i,1]))
    fis=ensayos(p);checks=sum(validar_cuenta(p,o) for o in fis.values())
    return dict(ticks_referencia_RV32E=len(base),practica_sha256=hashlib.sha256(p.tobytes()).hexdigest(),
                reglas_cuenta_independiente=len(fis),pasos_practica=checks,practica_solo_funcional=True)

def calendario():
    cal=sessions(date(2022,1,1),date(2026,11,25))
    def cobertura(folder):
        out={};rows=leer(folder/'sorteo25.csv')
        for em in set(x['mercado'] for x in rows):
            sec=set()
            for x in [r for r in rows if r['mercado']==em]:
                a,b=date.fromisoformat(x['inicio'][:10]),date.fromisoformat(x['fin'][:10])
                d={k for k in cal if a<=k<=b}
                assert len(d)==52 and not sec.intersection(d) and int(x['ticks'])==20000
                sec.update(d)
            assert len(sec)==260
            out[em]=sec
        return out
    prev={e:cobertura(OUT.parent/'torneo'/e) for e in ('G','H')}
    prev.update({e:cobertura(HIST/e) for e in ('D','J','K','L','M')})
    nuevo={e:cobertura(OUT/e) for e in ('N','O','P','Q')}
    det=[]
    for nombre,g in nuevo.items():
        for em,d in g.items():
            assert not d.intersection(prev['D'][em])
            pareja={'N':'O','O':'N','P':'Q','Q':'P'}[nombre]
            assert not d.intersection(nuevo[pareja][em])
            anteriores=set.union(*(dd[em] for dd in prev.values()))
            otro={'N':'P','P':'N','O':'Q','Q':'O'}[nombre]
            det.append(dict(tanda=nombre,mercado=em,sesiones=len(d),comunes_otra_semilla=len(d&nuevo[otro][em]),
                            comunes_estudios_anteriores=len(d&anteriores)))
    escribir_csv(OUT/'solapamiento_sesiones.csv',det)
    return {z:dict(sesiones=1300,comunes_con_otra_semilla=sum(x['comunes_otra_semilla'] for x in det if x['tanda']==z),
                comunes_con_anteriores=sum(x['comunes_estudios_anteriores'] for x in det if x['tanda']==z)) for z in nuevo}

if __name__=='__main__':
    par=argparse.ArgumentParser();par.add_argument('--panel',required=True,type=Path);args=par.parse_args()
    apple(args.panel);p=practica();c=calendario()
    audit=dict(practica=p,calendario=c,cotejos_historicos_episodios=1600000,cotejos_historicos_asignacion=1400000,
               sistema='macOS',FPGA_fisica=False)
    (OUT/'verificacion.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
    print(audit)
