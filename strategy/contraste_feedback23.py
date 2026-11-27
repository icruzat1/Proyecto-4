"""Score frozen original and repaired H1 on the paired out-of-period panel."""
import csv, hashlib, math
from collections import Counter
from statistics import median
import numpy as np
from evaluar_feedback23 import OUT,quote,candidates,save,metrics,load_practices,rolling,replay,measures,ceilings
from reentrada_feedback23 import run as variant
from sesgo_mediana import rounds

def wilson(k,n):
    z=1.959963984540054;p=k/n;den=1+z*z/n;c=(p+z*z/(2*n))/den
    r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return 100*max(0,c-r),100*min(1,c+r)

def frozen():
    for k in ('h1','reentrada'):
        sha,path=(OUT/f'{k}.sha256').read_text().split()
        fp=OUT.parents[2]/path
        assert hashlib.sha256(fp.read_bytes()).hexdigest()==sha

def eval_chart(grp,m,a,b,o,anc,sc,p,full=True,check=False):
    common=dict(grupo=grp,mercado=m,inicio=a,fin=b,offset=o,ancla=anc,escala=sc)
    rr=[];diag=[]
    literal=None
    for n,z,t in candidates(p,('Swing30','H1','Mantener','SinApertura76','SinSalida76','SinAmbas76') if full else ('Swing30','H1','Mantener')):
        if n=='H1':literal=t
        if check:
            human=measures(p,t);assert human['final']==z['final'] and abs(human['caida_max_pct']-z['caida_pct'])<.00006
        rr.append(dict(**common,modelo=n,**z))
    for mode,n in enumerate(('H1','R1','R2')):
        v=variant(p,mode,True);end,dd,fees,fills,tape,fs,stops,post,occupied,exposure,buys=v
        assert replay(p,tape)==(end,dd,fees),n
        if not mode:assert np.array_equal(tape,literal) and post==0
        elif check:
            for k in (391,2289,11021):
                assert np.array_equal(variant(p[:k],mode,True)[4],tape[:k])
            simple=measures(p,tape);assert simple['final']==end and abs(simple['caida_max_pct']-dd*100)<.0001
        if mode:rr.append(dict(**common,modelo=n,final=int(end),caida_pct=round(dd*100,4),comisiones=int(fees)))
        diag.append(dict(**common,modelo=n,primer_stop=fs,stops=stops,entradas_despues_primer_stop=post,
            compras=buys,ordenes=fills,expuesto_pct=round(100*exposure/(len(p)-1),4),tiempo_con_acciones_pct=round(100*occupied/(len(p)-1),4)))
    return rr,diag

def summarized(rows,name):
    ans=[];paired=[]
    keys=sorted(set((r['grupo'],r['ancla'],r['escala']) for r in rows))
    for g,an,sc in keys:
        br=[r for r in rows if (r['grupo'],r['ancla'],r['escala'])==(g,an,sc)]
        basemap={(r['mercado'],r['inicio']):r for r in br if r['modelo']=='Swing30'}
        for m in list(sorted(set(r['mercado'] for r in br)))+['TOTAL']:
            for n in dict.fromkeys(r['modelo'] for r in br):
                bl=[r for r in br if r['modelo']==n and (m=='TOTAL' or r['mercado']==m)]
                if not bl:continue
                z=[r['final'] for r in bl];tot=len(z);hits=sum(x>=23000 for x in z);wi=wilson(hits,tot)
                fields=dict(grupo=g,ancla=an,escala=sc,mercado=m,modelo=n)
                ans.append(dict(**fields,n=tot,aciertos=hits,wilson_inf=round(wi[0],2) if g=='nuevos' else '',wilson_sup=round(wi[1],2) if g=='nuevos' else '',
                    mediana=median(z),bajo10000=sum(i<10000 for i in z),peor=min(z),dd_med=median(y['caida_pct'] for y in bl),dd_max=max(y['caida_pct'] for y in bl),comision_med=median(y['comisiones'] for y in bl)))
                if n!='Swing30':
                    base=[basemap[r['mercado'],r['inicio']] for r in bl]
                    diff=[r['final']-s['final'] for r,s in zip(bl,base)]
                    paired.append(dict(**fields,n=tot,gana=sum(x>0 for x in diff),empata=sum(x==0 for x in diff),pierde=sum(x<0 for x in diff),delta_med=median(diff),
                      gana_umbral=sum(r['final']>=23000>s['final'] for r,s in zip(bl,base)),
                      pierde_umbral=sum(s['final']>=23000>r['final'] for r,s in zip(bl,base))))
    save('resumen_'+name+'.csv',ans);save('pareos_'+name+'.csv',paired)
    return ans

def main():
    frozen();new=[];diag=[];hindsight=[];profiles=[]
    with np.load(OUT/'insumos_nuevos.npz',allow_pickle=False) as npz:
        for info in csv.DictReader((OUT/'bloques_nuevos.csv').open()):
            raw=npz[info['clave']];m=info['mercado'];a=info['inicio'];b=info['fin'];o=int(info['offset'])
            assert hashlib.sha256(raw.astype('<f8').tobytes()).hexdigest()==info['raw_sha256']
            for anc in (100,128,160):
                for sc in (380,508,635):
                    p=quote(raw,anc,sc);central=(anc,sc)==(128,508)
                    r,d=eval_chart('nuevos',m,a,b,o,anc,sc,p,central,central)
                    new+=r;diag+=d
                    if central:
                        bounds=ceilings(p)
                        hindsight.append(dict(mercado=m,inicio=a,fin=b,**{f'cota_{i}':round(v,2) for i,v in enumerate(bounds,1)}))
                        profiles.append(dict(grupo='nuevos',mercado=m,inicio=a,**metrics(p)))
    save('evaluacion_nueva.csv',new);save('cotas_nuevas.csv',hindsight);save('perfiles_nuevos.csv',profiles)
    ss=summarized(new,'nuevo')
    for v in ss:
        if v['ancla']==128 and v['escala']==508 and (v['mercado']=='TOTAL' or v['modelo'] in ('Swing30','H1','R1','R2')):
            print(*(v[k] for k in ('mercado','modelo','n','aciertos','mediana','bajo10000','dd_max')),flush=True)
    known=[]
    for m,pr in load_practices().items():
        r,d=eval_chart('oficial',m,'','',0,0,0,np.array(pr),True,True);known+=r;diag+=d
    for g,m,a,b,o,raw in rounds():
        if g!='reserva':continue
        r,d=eval_chart(g,m,a,b,o,128,508,quote(raw),True,True);known+=r;diag+=d
    for m,a,b,o,p in rolling():
        r,d=eval_chart('moviles',m,a,b,o,128,508,p,False);known+=r;diag+=d
    save('comparacion_conocida.csv',known);save('actividad_h1.csv',diag);summarized(known,'conocido')
if __name__=='__main__':main()
