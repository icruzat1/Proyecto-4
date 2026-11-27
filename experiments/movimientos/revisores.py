"""Reproducción de las propuestas fechadas de las tres revisiones, sin búsqueda de parámetros."""
from estudio import (OUT,ROOT,MER,ESC,lector,guardar,leer_reserva,escribir_csv,
                     cuenta,ref,indice_ternas,estadisticas,funcion,bloques,ancla)
from motor import llena
from numba import njit
import numpy as np,csv,json,hashlib,sys
from itertools import product
from pathlib import Path
sys.path.insert(0,str(ROOT/'strategy'))
from reference import Account
CLAVES={'SW1':0,'Claude':1,'Claude_colchon':2,'Gemini':3,'Gemini_solo_lote':4,'Gemini_pseudocodigo':5,'Grok':6,'Grok_sin_venta_parcial':7}
DOCS={'Gemini':'50e103141caa003f896e361abfddf7998b1bfef1ab23dfc8aa226e6f8734686d','Claude':'1341b4649943d6b797e331bced8462f043b8e2b69e27989e9ed4effff7195f7e','Grok':'128df75642400eb52af989a894b7f7d0af80092136691de2718002703e33defe'}
@njit(cache=True)
def bot(px,id):
    n=len(px);tape=np.zeros(n,np.uint8);c=10000;q=ord=res=modo=consec=0;ap=em=np.int64(px[0])
    for i in range(n):
        p=np.int64(px[i]);c,q=llena(c,q,ord,p);ord=0
        d=2*(p-em)+max(-2 if id==5 else -24,min(24,em-ap))
        if id==5:
            if i:
                if p<=8:
                    k=min(63,max(0,c-5)//p)
                    if k:ord=64+k
                elif p>=24 and q and d>=32 and c>=5:ord=128+min(63,q)
                elif p<=254 and d<=-4:
                    k=min(21 if d>-16 else 42,max(0,c-3005)//p)
                    if k:ord=64+k
        elif p<=8:
            modo=1;consec=0
            if c>=p+5 and (id!=3 or p!=1):ord=127
        else:
            if modo==1 and p>=24:modo=2
            if modo==2 and not q:modo=0
            if modo==2:ord=128+min(63,q);consec=0
            elif modo==0:
                if d<=-4:
                    consec=min(2,consec+1);pres=3000;tope=63
                    if id==1 or id==2:tope=21*min(3,1+((-d-4)//16))
                    elif id==3 or id==4:tope=21 if d>-16 else 42
                    elif id>=6:
                        fuerza=min(4,(-d)//8)
                        pres=max(700,2800-fuerza*450) if consec>=2 or fuerza>=3 else 2800
                    if id==2:k=min(tope,max(0,c-pres)//min(255,p+p//4+4))
                    else:k=min(tope,max(0,c-pres-5)//p)
                    if k and (id!=3 or p!=255):ord=64+k
                else:
                    consec=0
                    if d>=32 and q:ord=128+min(63,q)
                    elif d<32 and id==6 and q>=16 and p>=em+4:ord=128+min(32,q//2)
        res+=p-em
        if res>=128:em+=1;res-=128
        elif res<=-128:em-=1;res+=128
        tape[i]=ord
    return tape

def validar_cuenta(p,t):
    a=Account();ant=0;prev=initial=10000;qh=0;pp=int(p[0]);peak=10000;dd=0.
    for i in range(len(p)):
        pr=int(p[i]);ord0=int(t[i]);assert (ord0>>6) in (0,1,2)
        n=a.orders;a.execute(ant,pr);v=a.cash+pr*a.shares
        assert v==prev+qh*(pr-pp)-5*(a.orders-n) and a.cash>=0 and a.shares>=0
        prev=v;qh=a.shares;pp=pr;ant=ord0;peak=max(peak,v);dd=max(dd,(peak-v)/peak)
    w,no,fee,d,*_=cuenta(p,t);assert (w,no,fee)==(v,a.orders,a.orders*5) and abs(d-dd*100)<1e-7
    return len(t)
def muestras(z):
    dr=ROOT/'evidence/competition/torneo'/z if z in ('G','H') else OUT/z
    return [(m,np.frombuffer(p,dtype='u1')) for m,p in leer_reserva(dr) if m['escala'] in ESC]
def controles():
    p=np.genfromtxt(ROOT/'tb/practica.csv',delimiter=',',names=True,dtype=int)['price'].astype(np.uint8)
    assert len(p)==20000 and hashlib.sha256(p.tobytes()).hexdigest()=='1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113'
    # Síntesis precisa del ejemplo de 40 precios dados por Grok; no se usa para selección.
    grok=np.r_[120,np.rint(np.linspace(120,95,13))[1:],np.rint(np.linspace(95,145,19))[1:],np.repeat(145,9)].astype('u1');assert len(grok)==40
    muestras0={'plana_110':np.full(200,110,dtype='u1'),'grok_40':grok,'claude_V_con_ejecucion':np.array([100,98,98,116,116,116],dtype='u1'),
              'lateral':np.random.default_rng(2026112656).integers(106,115,size=200,dtype='u1')}
    q=[];v=0
    for nom,id in CLAVES.items():
        t=bot(p,id);v+=validar_cuenta(p,t)
        if id==0:assert np.array_equal(t,ref(p)[1])
        for k,pp in muestras0.items():
            t=bot(pp,id);v+=validar_cuenta(pp,t);w,n,fee,*_=cuenta(pp,t);a=Account();oo=0;shares=0
            for pr,o in zip(pp,t):a.execute(oo,int(pr));shares=max(shares,a.shares);oo=int(o)
            q.append(dict(control=k,estrategia=nom,patrimonio=int(w),ordenes=int(n),comision=int(fee),pico_acciones=int(shares)))
            if k=='plana_110':assert w==10000 and n==0
    escribir_csv(OUT/'ia_controles.csv',q)
    return v
def resumen(z):
    casos=muestras(z);reg=[];aud=0
    for j,(m,p) in enumerate(casos):
        w0,or0=ref(p);mh=9995+(9995//int(p[0]))*(int(p[-1])-int(p[0]))
        for n,id in CLAVES.items():
            tape=bot(p,id)
            if id==0:assert np.array_equal(tape,or0)
            w,no,com,dd,expo,vol,low=cuenta(p,tape)
            # Un ejemplo por firma y escala se coteja tick a tick contra el intérprete original del banco.
            if j%10 in (0,1):
                aud+=validar_cuenta(p,tape)
                for mid in (39,2731,10469):assert np.array_equal(tape[:mid],bot(p[:mid],id))
            reg.append(dict(tanda=z,clave=m['clave'],mercado=m['mercado'],inicio=m['inicio'],fin=m['fin'],escala=m['escala'],estrategia=n,patrimonio=int(w),
                            operaciones=int(no),comisiones=int(com),caida_pct=round(dd,3),exposicion_pct=round(expo,3),acciones_negociadas=int(vol),
                            comprar_y_mantener=int(mh),toca_uno=int(p.min()==1),ticks_extremos=int(np.count_nonzero((p==1)|(p==255)))))
    escribir_csv(OUT/('ia_'+z+'_rondas.csv'),reg);sums=[];emp=[]
    for e,n in product(ESC,CLAVES):
        a=[r for r in reg if r['escala']==e and r['estrategia']==n];b=[r for r in reg if r['escala']==e and r['estrategia']=='SW1'];assert [r['clave'] for r in a]==[r['clave'] for r in b]
        w=np.array([r['patrimonio'] for r in a]);ws=np.array([r['patrimonio'] for r in b]);dif=w-ws
        for mk in (*MER,'TODOS'):
            ii=[i for i,r in enumerate(a) if mk=='TODOS' or r['mercado']==mk];af=np.array([a[i]['comisiones'] for i in ii]);bf=np.array([b[i]['comisiones'] for i in ii])
            emp.append(dict(tanda=z,mercado=mk,escala=e,estrategia=n,ventanas=len(ii),media=round(w[ii].mean(),2),mediana=float(np.median(w[ii])),dif_media=round(dif[ii].mean(),2),
                            bajo10000=int(sum(w[ii]<10000)),media_comisiones=round(af.mean(),2),mediana_delta_comision=float(np.median(af-bf)),sobre15610=int(sum(w[ii]>=15610))))
        for nom,ii in [('todas',np.arange(25)),('sin_mejor_delta',np.delete(np.arange(25),int(np.argmax(dif)))),('sin_piso_uno',np.array([i for i,r in enumerate(a) if not r['toca_uno']]))]:
            I=indice_ternas([a[i]['mercado'] for i in ii]);st=estadisticas(w[ii],ws[ii],I);bs=estadisticas(ws[ii],ws[ii],I)
            sums.append(dict(tanda=z,escala=e,estrategia=n,grupo=nom,ventanas=len(ii),**st,gana_pct=round(100*st['victorias']/len(I),2),dif_q25=float(st['q25']-bs['q25'])))
    escribir_csv(OUT/('ia_'+z+'_ternas.csv'),sums);escribir_csv(OUT/('ia_'+z+'_empresas.csv'),emp)
    print(z,[(v['estrategia'],v['mediana_pareada'],v['gana_pct'],v['dif_q25']) for v in sums if v['escala']=='banda25' and v['grupo']=='todas'],flush=True)
    return aud
if __name__=='__main__':
    a=controles();b=sum(resumen(z) for z in ('G','H','L','M'));guardar('ia_auditoria.json',dict(sha_documentos=DOCS,huella_reglas=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         huella_protocolo=hashlib.sha256(Path(__file__).with_name('protocolo_ia.md').read_bytes()).hexdigest(),controles_practica_y_sinteticos=a,ticks_historicos_cuenta_independiente=b,
         prefijos=[39,2731,10469],ordenes_SW1_contrastadas=4*50*20000,validacion_fisica=False))
