"""Abre las reservas tras verificar el archivo de elección y enfrenta las estrategias sin reajustar."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from statistics import median
from motor import *
from giro32r import Giro32R
from observador import Giro32,Observador
from evaluar import BASE,leer
from control_exposicion import UnLote
NOMS=['Giro32-R','Giro32',*BASE,'Banco','No operar']
def casos():
    for g,k,m,a,b,p in series():
        if g in ('practica','azar_B_movil','azar_B_centrada','reserva_26'):
            yield g,k,m,a,b,p
    with np.load(OUT/'reserva_nueva.npz',allow_pickle=False) as ins:
        for r in leer(OUT/'reserva_fechas.csv'):
            for i,s in enumerate(('movil','centrada')):
                p=ins[r['clave']][i].tobytes()
                assert len(p)==20000 and sha256(p).hexdigest()==r['sha_'+s] and int(r['sesiones'])==52
                yield 'nueva_'+s,r['clave'],r['mercado'],r['inicio'],r['fin'],p
def calcular(z):
    g,k,m,a,b,p=z;price=np.frombuffer(p,np.uint8);ff=features(price);fs=Observador();flags=bytes(fs.recibir(x) for x in p)
    spots=dict(grupo=g,clave=k,mercado=m,inicio=a,fin=b,ticks=len(p),primer_byte=p[0],ticks_borde=p.count(1)+p.count(255),sha_precios=sha256(p).hexdigest())
    def record(n,c,q,num,dd,sha=''):
        return dict(**spots,estrategia=n,cierre=c+q*p[-1],caja=c,acciones=q,ordenes=num,comisiones=num*5,caida_pct=dd,sha_ordenes=sha)
    nr=record('No operar',10000,0,0,0);q=9995//p[0];cash=9995-q*p[0];eq=cash+q*price.astype(int);peaks=np.maximum.accumulate(np.r_[10000,eq])[1:]
    bk=record('Banco',cash,q,1,round(float(np.max((peaks-eq)/peaks))*100,4));rows=[nr,bk]
    for n in NOMS[:-2]+([s+' tope 63' for s in BASE] if g=='nueva_movil' else []):
        obj=Giro32R() if n=='Giro32-R' else Giro32() if n=='Giro32' else UnLote(BASE[n.removesuffix(' tope 63')]()) if n.endswith(' tope 63') else BASE[n]()
        if n.startswith('Giro') or n.endswith(' tope 63'):t=bytes(obj.decidir(x,f) for x,f in zip(p,flags))
        else:t=bytes(obj.receive(x) for x in p)
        c,q,num,dd=contabilizar(p,t);assert (c,q,num)==(obj.account.cash,obj.account.shares,obj.account.orders)
        if n.startswith('Giro'):
            co=ORIG if n=='Giro32' else (8,3,12,16,0,12);tt=np.empty(len(p),np.uint8)
            e,d2,nord,ca,sh=corrida(price,ff,np.array(co,dtype=int),tt)
            assert tt.tobytes()==t and (e,nord,ca,sh,round(d2,4))==(c+q*p[-1],num,c,q,dd)
        rows.append(record(n,c,q,num,dd,sha256(t).hexdigest()))
    return rows
def resumen(rows):
    g=defaultdict(lambda:defaultdict(dict))
    for r in rows:
        key=(r['grupo'],'TOTAL');sym=(r['grupo'],r['mercado'])
        keys=[key,sym]
        if r['grupo']=='nueva_movil' and 100*r['ticks_borde']<=5*r['ticks']:keys.append(('nueva_movil_borde_max_5pct','TOTAL'))
        for k in keys:g[k][r['clave']][r['estrategia']]=r
    su=[];pares=[]
    for (gr,m),cases in g.items():
        for n in next(iter(cases.values())):
            rr=[d[n] for d in cases.values()];e=np.array([r['cierre'] for r in rr]);bn=np.array([d['Banco']['cierre'] for d in cases.values()]);go=np.array([d['Giro32-R']['cierre'] for d in cases.values()])
            base=dict(grupo=gr,mercado=m,estrategia=n,n=len(rr));dif=go-e
            su.append(dict(**base,mediana=median(e.tolist()),p25=round(float(np.percentile(e,25)),2),minimo=int(e.min()),bajo_10000=int((e<10000).sum()),sobre_15000=int((e>=15000).sum()),sobre_23000=int((e>=23000).sum()),sobre_30000=int((e>=30000).sum()),supera_banco=int((e>bn).sum()),ordenes_med=median([r['ordenes'] for r in rr]),caida_med_pct=median([r['caida_pct'] for r in rr]),peor_caida_pct=max(r['caida_pct'] for r in rr)))
            pares.append(dict(**base,R_gana=int((dif>0).sum()),empata=int((dif==0).sum()),R_pierde=int((dif<0).sum()),delta_med_pareada=median(dif.tolist())))
    guardar('resumen.csv',su);guardar('pareadas.csv',pares)
def main():
    sel=json.loads((OUT/'seleccion.json').read_text())
    assert tuple(sel['parametros'][k] for k in NAMES)==(8,3,12,16,0,12)
    assert sel['grilla_sha256']==sha256((OUT/'ajuste_648.csv').read_bytes()).hexdigest()
    assert sel['protocolo_sha256']==sha256(Path(__file__).with_name('protocolo.md').read_bytes()).hexdigest()
    with ProcessPoolExecutor(max_workers=4) as ex:rows=[r for group in ex.map(calcular,casos(),chunksize=3) for r in group]
    # Confrontar las respuestas de las estrategias viejas contra sus huellas publicadas (sin alimentar el ajuste).
    olds={(r['grupo'],r['clave'],r['estrategia']):r for r in leer(OUT.parent/'senales_paralelas/rondas.csv')};nc=0
    for r in rows:
        a=olds.get((r['grupo'],r['clave'],r['estrategia']))
        if a is not None:
            assert int(a['cierre'])==r['cierre'] and int(a['ordenes'])==r['ordenes'] and float(a['caida_pct'])==r['caida_pct'] and a['sha_ordenes']==r['sha_ordenes'];nc+=1
    guardar('rondas.csv',rows);resumen(rows)
    print('Filas',len(rows),'controles cotejados',nc)
if __name__=='__main__':main()
