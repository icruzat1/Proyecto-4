"""Pronostica separadamente la dirección de las ventanas de salto anticipadas con precios SPI."""
import json
import numpy as np
from numba import njit
from sklearn.tree import DecisionTreeRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from seleccion import preparar,bases,prepararpuntos,puntuar
from muestras import OUT,MERCADOS,escribir_csv,indice_ternas,estadisticas
from saltos import anticipar
from seguro import sombra
from continuidad import llena

def fichas(p,x):
    mask=anticipar(p)[0]; changes=np.diff(np.r_[False,mask,False].astype(int))
    ini=np.flatnonzero(changes==1);fin=np.flatnonzero(changes==-1)
    p=p.astype(float); xx=[]; yy=[]; ii=[]; ff=[]; memoria=[]
    for s,e in zip(ini,fin):
        if s+1>=len(p):continue
        pasado=np.array(memoria[-5:] or [0.]); hoy=p[s]
        # Todos los cierres requeridos ya están en el flujo cuando se anuncia la ventana.
        xx.append([min(255,hoy),100*(hoy/p[0]-1),*(100*(hoy/p[max(0,s-k)]-1) for k in (8,64,256,390,780,1950)),
                   *(int(x[s,k])/max(16,hoy) for k in (11,12,13,14,17,19,20,21)),
                   float(pasado[-1]),float(np.mean(pasado)),float(np.mean(np.abs(pasado)))])
        # Salir con la primera orden posterior al último tick de la ventana.
        r=10000*(p[e+1]-p[s+1])/max(16,p[s+1]) if e+1<len(p) else np.nan
        yy.append(np.clip(r,-1000,1000));ii.append(s);ff.append(e)
        if np.isfinite(r): memoria.append(np.clip(r/100,-10,10))
    return np.array(xx).reshape(-1,19),np.array(yy),np.array(ii,dtype=int),np.array(ff,dtype=int)

@njit(cache=True)
def superponer(px,qs,ws,od,ini,fin,pred,margen,intensidad):
    c=10000;q=orden=oper=0;indice=0;sobre=0;objetivo=0; pico=10000;dd=0.
    for t in range(len(px)):
        p=np.int64(px[t]);q0=q;c,q=llena(c,q,orden,p);oper+=q0!=q
        w=c+p*q;pico=max(pico,w);dd=max(dd,(pico-w)/pico)
        if indice<len(ini) and t==ini[indice]:
            d=pred[indice];sobre=1 if d>=margen else -1 if d<=-margen else 0
            base=qs[t];limite=min(504,q+c//p)
            objetivo=(base+(limite-base)*intensidad//2 if sobre>0 else base*(2-intensidad)//2)
        if indice<len(fin) and t==fin[indice]: indice+=1;sobre=0
        if sobre==0:
            if q==qs[t] and w==ws[t]: orden=od[t];continue
            o=od[t];objetivo=max(0,qs[t]+((o&63) if o>>6==1 else -(o&63) if o>>6==2 else 0))
        d=objetivo-q;orden=0
        if d>0:
            k=min(63,d,max(0,c-5)//p)
            if k:orden=64+k
        elif d<0: orden=128+min(63,-d)
    return w,oper,dd

def dataset(e):
    m,p,x=preparar(e); return m,p,[fichas(z,xx) for z,xx in zip(p,x)],[sombra(z) for z in p]

def modeli(tipo,X,Y):
    if tipo=='lineal': a=make_pipeline(StandardScaler(),Ridge(alpha=100.))
    else: a=DecisionTreeRegressor(max_depth=int(tipo),min_samples_leaf=max(50,len(Y)//12),random_state=611)
    return a.fit(X,Y)

def vals(p,z,sd,pp,u,i):
    return [superponer(px,*sh,v[2],v[3],pr,u,i) for px,v,sh,pr in zip(p,z,sd,pp)]

def main():
    m,p,z,sd=dataset('desarrollo');info=prepararpuntos(m,bases(m,p)); tipos=('lineal','1','2','3')
    allx=np.concatenate([v[0] for v in z]);ally=np.concatenate([v[1] for v in z])
    emp=np.concatenate([np.full(len(v[0]),a['mercado']) for a,v in zip(m,z)])
    ok=np.isfinite(ally);allx,ally,emp=allx[ok],ally[ok],emp[ok]
    tabla=[]
    for tipo in tipos:
        pr=[None]*len(z)
        for fuera in MERCADOS:
            ar=modeli(tipo,allx[emp!=fuera],ally[emp!=fuera]); 
            for k,(a,v) in enumerate(zip(m,z)):
                if a['mercado']==fuera:pr[k]=ar.predict(v[0]) if len(v[0]) else np.zeros(0)
        for u in (25,75,150):
            for i in (1,2):
                w=np.array([a[0] for a in vals(p,z,sd,pr,u,i)])
                nota,d,q,win,d50,q50,win50=puntuar(w,info)
                tabla.append(dict(tipo=tipo,margen=u,intensidad=i,nota=round(nota,3),delta25=d,delta50=d50))
    tabla.sort(key=lambda r:-r['nota']);escribir_csv(OUT/'puente_desarrollo.csv',tabla);sel=tabla[0];ar=modeli(sel['tipo'],allx,ally)
    (OUT/'puente_seleccion.json').write_text(json.dumps(sel,indent=2)+'\n')
    detalle=[];res=[]
    for e in ('G','H'):
        m,p,z,sd=dataset(e)
        pp=[ar.predict(v[0]) if len(v[0]) else np.zeros(0) for v in z]
        v=vals(p,z,sd,pp,sel['margen'],sel['intensidad'])
        for j,(a,stat) in enumerate(zip(m,v)):
            real=z[j][1]; pred=pp[j];act=(abs(pred)>=sel['margen'])&np.isfinite(real)
            detalle.append(dict(tanda=e,escala=a['escala'],mercado=a['mercado'],clave=a['clave'],
                      riqueza=stat[0],sw1=sd[j][1][-1],ordenes=stat[1],max_dd=round(100*stat[2],2),
                      senales=int(sum(act)),aciertos=int(sum((pred[act]*real[act])>0)),planas=int(sum(real[act]==0))))
        for esc in ('banda25','banda50'):
            rs=[r for r in detalle if r['tanda']==e and r['escala']==esc];idx=indice_ternas([r['mercado'] for r in rs])
            s=estadisticas([r['riqueza'] for r in rs],[r['sw1'] for r in rs],idx)
            res.append(dict(tanda=e,escala=esc,**s,gana_pct=round(100*s['victorias']/len(idx),2),senales=sum(r['senales'] for r in rs),
                       aciertos=sum(r['aciertos'] for r in rs),planas=sum(r['planas'] for r in rs)))
    escribir_csv(OUT/'puente_rondas.csv',detalle);escribir_csv(OUT/'puente_resumen.csv',res); print(sel,res)
if __name__=='__main__':main()
