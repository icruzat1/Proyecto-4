import itertools,sys,statistics,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'strategy')
from validate_swing import load_practices
from validate_recovery import MARKETS, prices_for
from validate_scaled import resample
root=Path('build/swing30_risk')
series=root/'series'
series.mkdir(exist_ok=True, parents=True)
binary=root/('screen.exe' if sys.platform == 'win32' else 'screen')
subprocess.run(['c++','-std=c++17','-O3','strategy/screen_swing30_protected.cpp','-o',str(binary)],check=True)
practices=load_practices()
tasks=[('public_'+n,p) for n,p in practices.items()]
for i,(name,p) in enumerate(practices.items()):
 for j in range(30):
  tasks.append((f'block_{name}_{j}',resample(p, 3910000+i*100+j)))
for i,family in enumerate(MARKETS):
 for j in range(10): tasks.append((f'syn_{family}_{j}',prices_for(family,3900000+i*100+j,20000)))
for name,p in tasks:(series/(name+'.prices')).write_text(' '.join(map(str,p)))
base=(5,3,8,12,20,16,252,0,256,128,76,64)
guards=[(0,0,256,0,0)]
guards.extend((threshold,initial,pricing,lock,0) for threshold,initial,pricing,lock in itertools.product((128,512,1024,2048),(0,2000,4000),(8,256),(9000,10032)))
guards.extend((0,initial,pricing,0,0) for initial,pricing in itertools.product((2000,4000,6000,8000),(8,256)))
guards=list(dict.fromkeys(guards))
config=root/'configs'
config.write_text(''.join(' '.join(map(str,base+g))+'\n' for g in guards))
def run(f):
 result=subprocess.check_output([str(binary),str(f),str(config)],text=True)
 return f.stem,[tuple(map(int,row.split())) for row in result.splitlines()]
with ThreadPoolExecutor(4) as pool: allrows=dict(pool.map(run,sorted(series.glob('*.prices'))))
def summary(prefix,i):
 r=[v[i] for k,v in allrows.items() if k.startswith(prefix)]
 eq=[v[0] for v in r]
 return (sum(x<10000 for x in eq),statistics.median(eq),sum(x>=20000 for x in eq),statistics.mean(max(0,10000-x) for x in eq))
out=[]
for i,g in enumerate(guards):
 meta=allrows['public_meta'][i];old=allrows['public_anterior'][i]
 b=summary('block_',i);s=summary('syn_',i)
 if min(meta[0],old[0])>=12000 and b[2]>=1 and s[2]>=10:
  out.append((b[0]+s[0],b[0],s[0],-b[2]-s[2],-min(meta[0],old[0]),i,g,meta,old,b,s))
out.sort()
(root/'rank.txt').write_text('\n'.join(map(repr,out))+'\n')
(root/'chosen.txt').write_text(repr(out[0])+'\n')
print('configurations',len(guards),'development',len(tasks)-2,'winner',out[0],flush=True)
