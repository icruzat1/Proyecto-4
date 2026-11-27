"""Use different Swing30 thresholds only when price changes are infrequent."""
import random
from statistics import median
import numpy as np
from swing_continuidad import BASE,audits,rounds,simulate,write,quotes,measures,sample_windows


def main():
    known,official=audits()
    train=[r for r in known if r[0]=='ajuste']
    rng=random.Random(51831)
    choices=((0,128,512,2048),(2,4,8,16),(1,2,3,5),(1,2,3),(2,4,8,16),(4,8,16,32),
             (64,256,1024,4096),(0,32,128),(8,20,40),(40,76,100),(16,32,64))
    best=None
    tested=0
    qualified=0
    settings=[(BASE,0)]
    settings.extend((tuple(rng.choice(opts) for opts in choices),rng.choice((64,96,128,160,192))) for _ in range(5000))
    for cfg,threshold in settings:
        tested+=1
        public=[simulate(r[-1],*cfg,False,threshold)[0] for r in official]
        if min(public)<18000:
            continue
        qualified+=1
        groups={}
        for _,m,a,b,o,p in train:
            groups.setdefault(m,[]).append(simulate(p,*cfg,False,threshold)[0])
        med=[median(x) for x in groups.values()]
        key=sum(v>=18000 for v in med),min(med),median(med),min(public)
        if best is None or key>best[0]:
            best=key,cfg,threshold
    key,cfg,threshold=best
    print('actividad',tested,qualified,best,flush=True)
    write('config_actividad.csv',[dict(config=cfg,umbral=threshold,criterio=key,probadas=tested,admisibles=qualified)])
    out=[]
    def evaluate(g,m,a,b,o,p,k):
        val,tape=simulate(p,*cfg,True,threshold)
        assert np.array_equal(tape[:3500],simulate(p[:3500],*cfg,True,threshold)[1])
        s=measures(p,tape)
        assert val==s['final'] and len(p)==20000
        out.append(dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=k,**s))
    for g,m,a,b,o,raw in rounds():
        for k in ((15,25,50) if g=='reserva' else (25,)):
            evaluate(g,m,a,b,o,quotes(raw,k),k)
    for m,a,b,o,n,raw in sample_windows():
        evaluate('graficos',m,a,b,o,quotes(raw,25),25)
    for g,m,a,b,o,p in official:
        evaluate(g,m,a,b,o,p,0)
    write('actividad.csv',out)


if __name__=='__main__':
    main()
