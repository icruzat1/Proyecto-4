"""Selección cronológica en D; las huellas fijan la política para los sorteos N y O."""
import argparse
import csv
import hashlib
import json
from itertools import product
from pathlib import Path
import numpy as np
from funciones import (ROOT,OUT,HIST,ESCALAS,MERCADOS,ventanas,compras_por_nivel,
                       cartera_fraccionaria,bot_revisor,cuenta,estado,FRIO,escribir_csv,
                       indice_ternas,estadisticas,validar_cuenta)
from micro import PLAZOS, FILTROS, patrones, operar, estimacion, muestras_etiquetadas

HERE = Path(__file__).resolve().parent
REGLAS = ("SW1","Claude_repite","una_por_nivel","presupuesto_tercios","mitad","carteras","micro","micro_con_ancla")
PROTO = "protocolo.md"

def hashfile(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def fuentes():
    return {s:hashfile(HERE/s) for s in (PROTO,"funciones.py","micro.py","evaluar.py")}

def leer_json(nombre):
    return json.loads((OUT/nombre).read_text())

def escribir_json(nombre,obj):
    (OUT/nombre).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n")

def preparar(panel):
    rows=[]
    for m,p in ventanas(panel):
        _,saldo,base,pos=estado(p,FRIO)
        rows.append((m,p,patrones(p),base,pos,saldo))
    return rows

def puntuar(rows,valores):
    partes=[]
    for es in ESCALAS:
        for fuera in ("",*MERCADOS):
            idx=[i for i,(m,*_) in enumerate(rows) if m["escala"]==es and m["mercado"]!=fuera]
            ds=np.array([valores[i]-rows[i][-1] for i in idx])
            I=indice_ternas([rows[i][0]["mercado"] for i in idx])
            delta=ds[I].sum(axis=1)
            # Limitamos el peso de los saltos gigantes de desarrollo. La evaluación publica saldos completos.
            partes.append(.65*np.median(delta)+.35*np.percentile(delta,25))
    return float(.5*np.mean(partes)+.5*np.percentile(partes,20))

def desarrollo():
    rows=preparar("D")
    notas=[]; arts={}
    for plazo in PLAZOS:
        por_emp={}
        for empresa in MERCADOS:
            pares=[muestras_etiquetadas(p,pat,plazo) for m,p,pat,*_ in rows if m['mercado']==empresa]
            por_emp[empresa]=np.sum([v[0] for v in pares],axis=0),np.sum([v[1] for v in pares],axis=0)
        oof={e:estimacion([v for k,v in por_emp.items() if k!=e]) for e in MERCADOS}
        arts[plazo]=estimacion(list(por_emp.values())).tolist()
        for filtro,complemento in product(FILTROS,(False,True)):
            valores=[]
            for m,p,pat,base,pos,_ in rows:
                cinta=operar(p,pat,oof[m['mercado']],plazo,filtro,complemento,base,pos)
                valores.append(int(cuenta(p,cinta)[0]))
            notas.append(dict(plazo=plazo,filtro=filtro,complemento=complemento,nota=puntuar(rows,valores)))
    opciones={}
    for familia,complemento in (("micro",False),("micro_con_ancla",True)):
        mejor=max((n for n in notas if n['complemento']==complemento),key=lambda n:n['nota'])
        opciones[familia]=dict(**mejor,tabla=arts[mejor['plazo']])
    escribir_csv(OUT/'desarrollo.csv',notas)
    escribir_json('congelacion.json',dict(fuentes=fuentes(),desarrollo=hashfile(HIST/'D/sorteo25.csv'),
                       primaria='una_por_nivel',micro=opciones))
    print([(k,v['plazo'],v['filtro'],round(v['nota'],1)) for k,v in opciones.items()],flush=True)

def ordenes(nombre,row,modelos):
    _,p,pat,base,pos,_=row
    if nombre=="SW1":return base
    if nombre=="Claude_repite":return bot_revisor(p,1)
    if nombre in ("una_por_nivel","presupuesto_tercios"):
        return compras_por_nivel(p,nombre=="presupuesto_tercios")
    if nombre in ("mitad","carteras"):
        return cartera_fraccionaria(p,nombre=="carteras")
    a=modelos[nombre]
    return operar(p,pat,np.array(a['tabla'],np.int32),a['plazo'],a['filtro'],a['complemento'],base,pos)

def tabular(panel,reg):
    resumen=[];por_emp=[]
    for es,n in product(ESCALAS,REGLAS):
        a=[r for r in reg if r['escala']==es and r['regla']==n]
        b=[r for r in reg if r['escala']==es and r['regla']=='SW1']
        assert len(a)==25 and [r['clave'] for r in a]==[r['clave'] for r in b]
        w=np.array([r['patrimonio'] for r in a]);base=np.array([r['patrimonio'] for r in b])
        for em in (*MERCADOS,'TODOS'):
            j=np.array([i for i,r in enumerate(a) if r['mercado']==em or em=='TODOS'])
            por_emp.append(dict(tanda=panel,escala=es,regla=n,mercado=em,ventanas=len(j),
                         media=round(w[j].mean(),2),mediana=float(np.median(w[j])),bajo10000=int(sum(w[j]<10000)),
                         sobre15610=int(sum(w[j]>=15610)),sobre23000=int(sum(w[j]>=23000)),
                         comision_media=round(np.mean([a[i]['comisiones'] for i in j]),2)))
        todo=np.arange(len(w));sin_piso=np.flatnonzero([not r['toca_uno'] for r in a])
        for filtro,j in (("todas",todo),("sin_mejor",np.delete(todo,(w-base).argmax())),("sin_piso",sin_piso),("tres_empresas",todo)):
            I=indice_ternas([a[i]['mercado'] for i in j],distintas=filtro=='tres_empresas')
            nuevo=estadisticas(w[j],base[j],I); original=estadisticas(base[j],base[j],I)
            resumen.append(dict(tanda=panel,escala=es,regla=n,filtro=filtro,ventanas=len(j),**nuevo,
                   gana_pct=round(100*nuevo['victorias']/len(I),2),dif_q25=nuevo['q25']-original['q25']))
    escribir_csv(OUT/(panel+'_empresas.csv'),por_emp);escribir_csv(OUT/(panel+'_ternas.csv'),resumen)

def evaluar(panel):
    frozen=leer_json('congelacion.json')
    assert frozen['fuentes']==fuentes() and frozen['desarrollo']==hashfile(HIST/'D/sorteo25.csv')
    regs=[];checks=0
    for row in preparar(panel):
        m,p,*_=row
        benchmark=9995+(9995//int(p[0]))*(int(p[-1])-int(p[0]))
        for n in REGLAS:
            orden=ordenes(n,row,frozen['micro'])
            w,op,fee,dd,exp,vol,low=cuenta(p,orden)
            regs.append(dict(tanda=panel,mercado=m['mercado'],clave=m['clave'],inicio=m['inicio'],
                        fin=m['fin'],escala=m['escala'],regla=n,patrimonio=int(w),operaciones=int(op),
                        comisiones=int(fee),caida_pct=round(dd,3),exposicion_pct=round(exp,2),
                        acciones_negociadas=int(vol),min_cartera=int(low),mantener=benchmark,toca_uno=int(np.min(p)==1)))
            if n=='SW1':assert w==row[-1]
            # Un caso de cada empresa en la escala primaria con todos los modelos y libros por separado.
            if m['escala']=='banda25' and m['clave'] in primeras:
                checks+=validar_cuenta(p,orden)
                for fin in (151,9137):
                    pref=p[:fin];_,saldo,b0,pos=estado(pref,FRIO)
                    mini=(m,pref,patrones(pref),b0,pos,saldo)
                    assert np.array_equal(orden[:fin],ordenes(n,mini,frozen['micro']))
    escribir_csv(OUT/(panel+'_rondas.csv'),regs)
    tabular(panel,regs)
    return checks

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('etapa',choices=('desarrollo','N','O'))
    etapa=parser.parse_args().etapa
    if etapa=='desarrollo':
        desarrollo()
    else:
        primeras=set()
        v=ventanas(etapa)
        for emp in MERCADOS:primeras.add(next(m['clave'] for m,p in v if m['mercado']==emp))
        checks=evaluar(etapa)
        print(etapa,checks,"pasos cotejados con cuenta independiente",flush=True)
