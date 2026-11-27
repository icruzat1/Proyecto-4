"""Test a continuation entry needing only two reference bytes and a tick counter."""
import numpy as np
from statistics import median
from itertools import product
from swing_continuidad import BASE,simulate,audits,rounds,quotes,write,measures,sample_windows


def main():
    known,public=audits()
    train=[r for r in known if r[0]=='ajuste']
    best=None
    rows=[]
    for look,rise in product((128,256,512,1024,2048,4096),(2,4,8,16)):
        cfg=look,rise,*BASE[2:]
        practices=[simulate(r[-1],*cfg,False,0,True)[0] for r in public]
        if min(practices)<18000:
            continue
        market={}
        for _,m,a,b,o,p in train:
            market.setdefault(m,[]).append(simulate(p,*cfg,False,0,True)[0])
        scores=[median(vals) for vals in market.values()]
        key=sum(v>=18000 for v in scores),min(scores),median(scores)
        if best is None or key>best[0]:
            best=key,cfg
        rows.append(dict(look=look,rise=rise,criterio=key))
    key,cfg=best
    write('config_dos_referencias.csv',[dict(config=cfg,criterio=key)])
    def evaluate(g,m,a,b,o,p,k):
        val,tape=simulate(p,*cfg,True,0,True)
        mid=len(p)//2
        assert np.array_equal(tape[:mid],simulate(p[:mid],*cfg,True,0,True)[1])
        s=measures(p,tape)
        assert val==s['final'] and len(p)==20000
        return dict(grupo=g,mercado=m,inicio=a,fin=b,offset=o,banda=k,**s)
    out=[evaluate(g,m,a,b,o,quotes(raw,k),k) for g,m,a,b,o,raw in rounds()
         for k in ((15,25,50) if g=='reserva' else (25,))]
    out.extend(evaluate(g,m,a,b,o,p,0) for g,m,a,b,o,p in public)
    out.extend(evaluate('graficos',m,a,b,o,quotes(raw,25),25) for m,a,b,o,n,raw in sample_windows())
    write('dos_referencias.csv',out)
if __name__=='__main__':
    main()
