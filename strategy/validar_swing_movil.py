"""Evaluate previously fixed finalists for every eligible 52-session start."""
import ast
import csv
import numpy as np
from swing_continuidad import DATA,OUT,BASE,simulate,write,read_days,quotes
from swing_espera import run,shadow


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def main():
    change={r['modelo']:ast.literal_eval(r['parametros']) for r in read('configuraciones.csv')}
    ac=read('config_actividad.csv')[0]
    activity=ast.literal_eval(ac['config'])
    threshold=int(ac['umbral'])
    sleeve=ast.literal_eval(read('config_espera.csv')[0]['config'])
    simple=ast.literal_eval(read("config_dos_referencias.csv")[0]["config"])
    rows=[]
    for m,old in [('AAPL','AAPL'),('AMD',None),('META','FB'),('NFLX','NFLX')]:
        sources=[[DATA/f'ucsd_{old}.csv.gz']] if old else []
        if m!='NFLX':
            sources.append([DATA/f'feb_{m.lower()}.csv.gz',DATA.parent/f'ventanas_52/{m.lower()}.csv.gz'])
        for src in sources:
            d=read_days(*src)
            days=sorted(d)
            ix=np.cumsum([0]+[len(d[day]) for day in days])
            flat=np.array([p for day in days for p in d[day]])
            for i in range(len(days)-51):
                offset=(ix[i+52]-ix[i]-20000)//2
                s=ix[i]+offset
                assert ix[i]<=s<ix[i+1] and ix[i+51]<s+20000<=ix[i+52]
                p=quotes(flat[s:s+20000],25)
                baseline,tape=simulate(p,*BASE,True)
                target,active=shadow(p,tape)
                rows.append(dict(mercado=m,inicio=days[i],fin=days[i+51],offset=offset,Swing30=baseline,
                    DosReferencias=simulate(p,*simple,False,0,True)[0],Continuidad=simulate(p,*change['Continuidad'])[0],Combinada=simulate(p,*change['Combinada'])[0],
                    Actividad=simulate(p,*activity,False,threshold)[0],Espera=run(p,target,active,*sleeve)[0]))
    write('moviles.csv',rows)

if __name__=='__main__':
    main()
