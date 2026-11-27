import sys,csv,itertools,statistics,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'strategy')
from fit_ancla import features,screen
from validate_swing import load_practices
from validate_swing30_protected import resample_blocks
from validate_swing30_media import resample_at_same_price
from reference import simulate_trader
from ancla import AnclaTrader
from swing30 import Swing30Trader
from compare import course_benchmark
from ancla_inicial import AnclaInicial
from swing30_reserva import Swing30Banda
P=load_practices()
configs=np.array(list(itertools.product((128,512),(0,4,5),(2,6),(8,16),(0,), (1000,3000,5000),(0,))),dtype=np.int64)

def series(seed,i):
 f=('meta','anterior')[i%2]; block=(64,128,256,512)[(i//2)%4]; group=(i//8)%2
 fun=(resample_blocks,resample_at_same_price)[group]
 return group,f,block,fun(P[f],seed,block)

def run(seed0):
 out=[]
 for i in range(60):
  g,f,b,prices=series(seed0+i,i); a=np.asarray(prices,dtype=np.int64); ends=np.empty(len(configs),dtype=np.int64)
  for period in (128,512):
   ix=configs[:,0]==period;ends[ix]=screen(a,features(a,period),configs[ix])
  out.append((g,f,b,prices,ends))
 return out

dev=run(8300000)
x=np.array([r[4] for r in dev]);med=np.median(x,axis=0);q=np.quantile(x,.2,axis=0);up=np.mean(x>=25000,axis=0);loss=np.mean(x<10000,axis=0)
# Favor median, upper chances and lower losses while limiting effect of very high outcomes.
score=np.mean(np.minimum(x,30000),axis=0)-5000*loss+3000*up
public=[]
for prices in P.values():
 a=np.asarray(prices,dtype=np.int64); result=np.empty(len(configs),dtype=np.int64)
 for period in (128,512):
  ix=configs[:,0]==period;result[ix]=screen(a,features(a,period),configs[ix])
 public.append(result)
eligible=np.min(public,axis=0)>=10000
print('configuraciones que conservan capital en ambas prácticas',int(eligible.sum()),flush=True)
if not eligible.any(): raise SystemExit('Ninguna configuración cumplió')
score[~eligible]=-1e30
idx=int(np.argmax(score));print('selected',configs[idx].tolist(), 'dev',round(float(med[idx])),round(float(q[idx])),round(float(loss[idx]),3),round(float(up[idx]),3),flush=True)
val=run(8400000); rows=[]
for i,(g,f,b,prices,ends) in enumerate(val):
 d={'i':i+1,'semilla':8400000+i,'grupo':('bloques','rango')[g],'practica':f,'bloque':b,'sha256':hashlib.sha256(bytes(prices)).hexdigest(),'candidata':int(ends[idx])}
 for n,obj in [('ancla',AnclaTrader()),('swing30',Swing30Trader()),('banda',Swing30Banda(1000,9,4,2))]:d[n]=simulate_trader(prices,obj)[0]['equity']
 d['mantener']=course_benchmark(prices)[0];rows.append(d)
out=Path('evidence/competition/ancla_solida/reserva.csv')
out.parent.mkdir(parents=True, exist_ok=True)
with out.open('w',newline='') as h:
 w=csv.DictWriter(h,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for n in ('candidata','ancla','swing30','banda','mantener'):
 vals=[r[n] for r in rows];print(n,'media',round(statistics.mean(vals)), 'mediana',round(statistics.median(vals)), 'bajo10000',sum(v<10000 for v in vals),'sobre25000',sum(v>=25000 for v in vals),'min',min(vals),'max',max(vals),'bateBH',sum(v>r['mantener'] for v,r in zip(vals,rows)),flush=True)
print('practicas')
for name,prices in P.items():
 a=np.asarray(prices,dtype=np.int64); conf=configs[idx:idx+1]; candidate=int(screen(a,features(a,int(conf[0,0])),conf)[0]);print(name,candidate,simulate_trader(prices,AnclaTrader())[0]['equity'],simulate_trader(prices,Swing30Trader())[0]['equity'])
print(out)
