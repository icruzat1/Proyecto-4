"""Reproduce rondas y controles desde el NPZ incluido, con un segundo libro de órdenes."""
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import partial
from hashlib import sha256
import json
from statistics import median
import sys

import numpy as np
from candidato import AnclaCierre, ROOT
sys.path.insert(0,str(ROOT/'experiments/senales'))
from evaluar import BASE, contabilizar
from preparar import ESCALAS, OUT, guardar, MERCADOS

CONF='Ancla confirmada'
SIMPLE='Ancla primer cierre'
VERSIONES={**BASE, SIMPLE:partial(AnclaCierre,confirmado=False), CONF:AnclaCierre,
           'Ancla reserva':partial(AnclaCierre,emergencia='reserva'),
           'Ancla escalonada':partial(AnclaCierre,emergencia='escalonada')}


def entradas():
    with (OUT/'fechas.csv').open(newline='') as f, np.load(OUT/'precios.npz',allow_pickle=False) as z:
        manifest=list(csv.DictReader(f))
        assert set(z.files)=={r['clave'] for r in manifest}
        for r in manifest:
            for i,esc in enumerate(ESCALAS):
                raw=z[r['clave']][i].tobytes()
                assert len(raw)==20000 and sha256(raw).hexdigest()==r['sha_'+esc]
                yield r['clave'],r['mercado'],r['grupo'],esc,raw
    for serie,col in [(ROOT/'tb/practica.csv','price'),(ROOT/'tb/practica_meta.csv','price'),
                      (OUT.parent/'amd_2022_enero/precios_AMD_3ene2022_20000_ticks.csv','inicio128_banda25')]:
        with serie.open(newline='') as f:
            rows=list(csv.DictReader(f))
        assert [int(r['tick']) for r in rows]==list(range(20000))
        yield serie.stem,serie.stem,'control',col,bytes(int(r[col]) for r in rows)


def ejecutar(job):
    clave,m,grupo,esc,p=job
    meta=dict(clave=clave,mercado=m,grupo=grupo,escala=esc,extremos=p.count(1)+p.count(255))
    def fila(n,c,q,ord,dd,intentos=0,fallidos=0,liquido=False,tape=b''):
        return dict(**meta,estrategia=n,patrimonio=c+q*p[-1],caja=c,acciones=q,ordenes=ord,
                    comisiones=ord*5,caida_pct=dd,intentos=intentos,fallidos=fallidos,
                    meta_en_caja=int(liquido),sha_ordenes=sha256(tape).hexdigest() if tape else '')
    rows=[fila('No operar',10000,0,0,0)]
    q=9995//p[0]
    c=9995-q*p[0]
    saldo=c+q*np.frombuffer(p,np.uint8).astype(int)
    pico=np.maximum.accumulate(np.r_[10000,saldo])[1:]
    rows.append(fila('Banco',c,q,1,round(float(np.max((pico-saldo)/pico))*100,4)))
    for n,cls in VERSIONES.items():
        trader=cls()
        t=bytes(trader.receive(x) for x in p)
        c,q,ord,dd=contabilizar(p,t)
        assert (c,q,ord)==(trader.account.cash,trader.account.shares,trader.account.orders)
        rows.append(fila(n,c,q,ord,dd,getattr(trader,'intentos',0),getattr(trader,'fallidos',0),
                         c>=23000 and q==0,t))
    lookup={r['estrategia']:r for r in rows}
    assert lookup[SIMPLE]['patrimonio']<23000 or lookup[CONF]['patrimonio']>=23000
    return rows


def resumir(rows):
    resumen,pares=[],[]
    for esc in ESCALAS:
        rs=[r for r in rows if r['escala']==esc]
        for etiqueta in ('todas','2022-23','posterior','reserva','max5pct'):
            sub=[r for r in rs if etiqueta=='todas' or r['grupo']==etiqueta or
                 (etiqueta=='max5pct' and r['extremos']<=1000)]
            for mercado in ('TOTAL',*MERCADOS):
                temp=[r for r in sub if mercado=='TOTAL' or r['mercado']==mercado]
                if not temp:
                    continue
                table={}
                for r in temp:
                    table.setdefault(r['estrategia'],{})[r['clave']]=r
                for n,values in table.items():
                    v=list(values.values())
                    a=[r['patrimonio'] for r in v]
                    base=dict(escala=esc,grupo=etiqueta,mercado=mercado,estrategia=n,rondas=len(v))
                    resumen.append(dict(**base,meta=sum(x>=23000 for x in a),perdidas=sum(x<10000 for x in a),
                        mediana=median(a),minimo=min(a),caida_med=round(median(r['caida_pct'] for r in v),3),
                        caida_max=max(r['caida_pct'] for r in v),ordenes_med=median(r['ordenes'] for r in v),
                        comisiones_med=median(r['comisiones'] for r in v),
                        gana_banco=sum(x['patrimonio']>table['Banco'][x['clave']]['patrimonio'] for x in v)))
                for rival in ('Ancla',SIMPLE,'Swing v3','Ancla reserva','Ancla escalonada'):
                    diffs=[]
                    ganado=perdido=mala=salvada=igual=0
                    for clave,r in table[CONF].items():
                        x=r['patrimonio']; y=table[rival][clave]['patrimonio']
                        diffs.append(x-y)
                        ganado+=int(x>=23000>y);perdido+=int(y>=23000>x)
                        mala+=int(x<10000<=y);salvada+=int(y<10000<=x)
                        igual+=int(x==y)
                    pares.append(dict(escala=esc,grupo=etiqueta,mercado=mercado,rival=rival,rondas=len(diffs),
                        gana=sum(d>0 for d in diffs),empata=igual,pierde=sum(d<0 for d in diffs),
                        mejora_mediana_pareada=median(diffs),nuevos_aciertos=ganado,aciertos_perdidos=perdido,
                        nuevas_perdidas=mala,perdidas_evitadas=salvada))
    guardar('resumen.csv',resumen)
    guardar('pares.csv',pares)
    return resumen


def main():
    with ProcessPoolExecutor(max_workers=4) as ex:
        rows=[r for grupo in ex.map(ejecutar,entradas(),chunksize=2) for r in grupo]
    resumen=resumir(rows)
    controls=[r for r in rows if r['grupo']=='control']
    orig={r['estrategia']:r['patrimonio'] for r in controls if r['clave']=='practica'}
    assert [orig[n] for n in ('Ancla','Swing v2','Swing v2.1','Swing v3','Swing v3.1',CONF)]==[11917,33794,34690,36339,37899,11917]
    guardar('rondas.csv',rows)
    guardar('controles.csv',controls)
    print(json.dumps([r for r in resumen if r['mercado']=='TOTAL' and r['escala']=='banda25'
                      and r['grupo'] in ('todas','reserva') and r['estrategia'] in ('Ancla',CONF,SIMPLE)],indent=2))


if __name__=='__main__':
    main()
