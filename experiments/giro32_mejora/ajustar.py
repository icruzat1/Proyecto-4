"""Solo Giro32; no se ejecuta ni puntúa a sus competidores."""
import itertools,hashlib
from motor import *
from observador import Observador,Giro32
from statistics import median
def run():
    # Estas tres condiciones son lo único que puede ver el selector.
    ss=[r for r in series() if r[0] in ('azar_A_movil','historicos_60','practica')]
    pp,ff=matrices(ss)
    combos=list(itertools.product((8,12,16),(2,3,5),(12,16,24,32),(-255,8,16),(0,8,16),(0,12)))
    configs=np.array(combos,dtype=int)
    out=panel(pp,ff,configs); orig=out[combos.index(ORIG)]
    # Independently verify the baseline's full response tape and closing account.
    for i,r in enumerate(ss):
        t=Giro32();o=Observador();data=r[-1];wanted=bytes(t.decidir(x,o.recibir(x)) for x in data)
        tape=np.empty(len(data),np.uint8);eq,dd,n,cash,q=corrida(pp[i],ff[i],configs[combos.index(ORIG)],tape)
        assert tape.tobytes()==wanted and (cash,q,n)==(t.account.cash,t.account.shares,t.account.orders)
    idx=lambda grupo:np.array([i for i,r in enumerate(ss) if r[0]==grupo])
    pract=idx('practica')[0];a,h=idx('azar_A_movil'),idx('historicos_60')
    rows=[];opt=[]
    for j,c in enumerate(combos):
        x=out[j]; ok=x[pract,0]>=orig[pract,0];med=[]
        row=dict(zip(NAMES,c)); row['curso']=int(x[pract,0])
        for ids,key in ((a,'A'),(h,'H')):
            e=x[ids];old=orig[ids];d=e[:,0]-old[:,0];g=float(np.median(d));diffdd=float(np.median(e[:,1])-np.median(old[:,1]));dl=np.mean(e[:,0]<10000)-np.mean(old[:,0]<10000)
            ok=ok and g>=0 and diffdd<=3 and dl<=1/12+1e-9;med.append(g)
            row.update({key+'_delta_med':g,key+'_ganadas':int((d>0).sum()),key+'_perdidas':int((d<0).sum()),key+'_delta_caida_pp':round(diffdd,3),key+'_delta_cierres_bajo_10k_pp':round(100*dl,3),key+'_mediana':float(np.median(e[:,0]))})
        score=min(med)+max(med)/4
        row.update(elegible=int(ok),puntuacion=score,cambios=sum(a!=b for a,b in zip(c,ORIG)));rows.append(row)
        if ok:opt.append((-score,row['cambios'],c,row))
    opt.sort();win=opt[0][2];wrow=opt[0][3]
    guardar('ajuste_648.csv',rows)
    lock=dict(parametros=dict(zip(NAMES,win)),original=dict(zip(NAMES,ORIG)),variantes=len(rows),elegibles=len(opt),desarrollo=wrow,
        protocolo_sha256=hashlib.sha256(Path(__file__).with_name('protocolo.md').read_bytes()).hexdigest(),
        grilla_sha256=hashlib.sha256((OUT/'ajuste_648.csv').read_bytes()).hexdigest(),
        muestras={k:len(idx(k)) for k in ('practica','azar_A_movil','historicos_60')})
    (OUT/'seleccion.json').write_text(json.dumps(lock,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(lock,ensure_ascii=False))
if __name__=='__main__':run()
