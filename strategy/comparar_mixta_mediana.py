"""Reproduce the previous trained hybrid on the same reserved intervals."""
import numpy as np
from threadpoolctl import threadpool_limits
from diagnostico_20000 import measures
from ensayo_literatura import windows,quotes
from piso_18k import train,score_rule,execute
from sesgo_mediana import rounds,save
from validate_swing import load_practices


def main():
    dev,_=windows()
    models=train([quotes(raw,k) for m,a,b,raw in dev if m in ('AMZN','GOOGL','NVDA','TSLA','MSFT') for k in (15,25,50)])
    def evaluate(g,m,a,b,p,k):
        sig=score_rule(p,models,('mixta',256,1.0),{})
        equity,orders,tape=execute(p,sig,.25,.25,35,4,18400,True)
        s=measures(p,tape)
        assert equity==s['final'] and orders==s['compras']+s['ventas']
        return dict(grupo=g,mercado=m,inicio=a,fin=b,banda=k,**s)
    rows=[evaluate(g,m,a,b,quotes(raw,k),k) for g,m,a,b,o,raw in rounds() if g=='reserva' for k in (15,25,50)]
    rows.extend(evaluate('practica',m,'','',np.array(p),0) for m,p in load_practices().items())
    save('mixta_anterior.csv',rows)

if __name__=='__main__':
    with threadpool_limits(limits=1):
        main()
