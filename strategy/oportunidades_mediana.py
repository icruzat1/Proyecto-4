"""Upper bound by number of trades, and direction of all rolling historical windows."""
import numpy as np
from numba import njit
from sesgo_mediana import rounds,save,N,DATA,read_days,quotes


@njit
def hindsight(p):
    cash=np.full(17,10000.0)
    shares=np.zeros(17)
    for price in p:
        for k in range(1,len(cash)):
            shares[k]=max(shares[k],cash[k-1]/price)
            cash[k]=max(cash[k],shares[k]*price)
    return cash


def main():
    rows=[]
    for g,m,a,b,o,raw in rounds():
        bound=hindsight(quotes(raw,25))
        k=next((k for k,x in enumerate(bound) if x>=18000),None)
        rows.append(dict(grupo=g,mercado=m,inicio=a,fin=b,minimo_operaciones_completas=k,techo_una=round(bound[1])))
    save('oportunidades.csv',rows)
    rows=[]
    for m,old in [('AAPL','AAPL'),('AMD',None),('META','FB'),('NFLX','NFLX')]:
        sources=[[DATA/f'ucsd_{old}.csv.gz']] if old else []
        if m!='NFLX':
            sources.append([DATA/f'feb_{m.lower()}.csv.gz',DATA.parent/f'ventanas_52/{m.lower()}.csv.gz'])
        for src in sources:
            data=read_days(*src)
            days=sorted(data)
            prices=np.array([v for d in days for v in data[d]])
            ix=np.cumsum([0]+[len(data[d]) for d in days])
            for i in range(len(days)-51):
                offset=(ix[i+52]-ix[i]-N)//2
                s=ix[i]+offset
                assert ix[i]<=s<ix[i+1] and ix[i+51]<s+N<=ix[i+52]
                rows.append(dict(mercado=m,inicio=days[i],fin=days[i+51],offset=offset,
                                 retorno=prices[s+N-1]/prices[s]-1))
    save('ventanas_moviles.csv',rows)

if __name__=='__main__':
    main()
