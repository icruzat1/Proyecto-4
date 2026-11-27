"""Estimate intraday returns from completed blocks, and check simple time-of-day trades."""
from itertools import product
from statistics import median

import numpy as np
from numba import njit

from ensayo_literatura import windows,quotes
from piso_18k import OUT,SPANS,execute,held_out,save
from piso_18k_adaptativo import check
from validate_swing import load_practices


@njit
def season(p, session, block, decay, momentum):
    buckets=(session+block-1)//block
    sums=np.zeros(buckets)
    weight=np.zeros(buckets)
    result=np.zeros(len(p),np.float32)
    last=0
    for t in range(len(p)):
        phase=t%session
        index=phase//block
        if t and (phase==0 or phase%block==0):
            last=t
        # Settle a forecast for the block ending on the previous decision.
        # Both the hypothetical entry and exit are filled one tick after the signal.
        if last>0 and t==last+1:
            oldphase=(last-1)%session
            oldblock=oldphase//block
            length=oldphase%block+1
            change=p[t]-p[last-length+1]
            sums[oldblock]=decay*sums[oldblock]+change
            weight[oldblock]=decay*weight[oldblock]+1
        forecast=sums[index]/(weight[index]+3.)
        move=p[t]-p[max(0,t-block)]
        result[t]=forecast+momentum*move
    return result


def main():
    _,known=windows()
    tune=[(m,a,b,25,quotes(raw,25)) for m,a,b,raw in known]
    tune.extend((m,'oficial','',0,np.asarray(p,dtype=np.int64)) for m,p in load_practices().items())
    grid=[]
    best=None
    for signal_cfg in product((385,390),(15,65,130),(.65,.92,1.),(-.25,0,.25)):
        forecasts=[season(p,*signal_cfg) for *_,p in tune]
        for band,base,secure in product((.2,.7,1.7),(0,35,70),(0,18400)):
            cfg=(band,band,base,8,secure)
            vals=[execute(p,s,*cfg,False)[0] for (*_,p),s in zip(tune,forecasts)]
            key=(min(vals),sum(v>=18000 for v in vals),median(vals))
            if best is None or key>best[0]:
                best=(key,signal_cfg,cfg)
            grid.append(dict(senal=repr(signal_cfg),ejecucion=repr(cfg),minimo=key[0],
                             cumplen=key[1],mediana=key[2]))
    save('busqueda_franjas.csv',grid)
    _,signal_cfg,cfg=best
    print(best,flush=True)
    checks=[('ajuste',*r) for r in tune]
    checks.extend(('confirmacion',m,a,b,span,quotes(raw,span)) for m,a,b,raw in held_out() for span in SPANS)
    rows=[]
    for group,m,a,b,span,p in checks:
        s=season(p,*signal_cfg)
        assert np.array_equal(s[:len(p)//2],season(p[:len(p)//2],*signal_cfg))
        rows.append(dict(conjunto=group,mercado=m,inicio=a,fin=b,banda=span,patrimonio=check(p,s,cfg),
                         pct_cambios=round(100*np.mean(np.diff(p)!=0),2)))
    save('franjas.csv',rows)
    print([(r['mercado'],r['patrimonio']) for r in rows if r['banda']==25 and r['conjunto']=='confirmacion'])


if __name__=='__main__':
    main()
