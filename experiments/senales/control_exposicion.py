"""Control posterior descriptivo: mismo máximo de una posición de 63 acciones.
No modifica las estrategias del sorteo ni elige parámetros."""
from statistics import median
from evaluar import (OUT, BASE, ROOT, Filtro, Giro32, Brujula, Observador, guardar,
                     leer, series, contabilizar)
from reference import Account


class UnLote:
    def __init__(self, base):
        self.base=base;self.account=base.account
    def decidir(self,p,_):
        d=self.base.receive(p)
        if d>>6==1:
            q=min(d & 63,63-self.account.shares)
            self.base.pending=64+q if q else 0
        return self.base.pending


class Mantener:
    def __init__(self):
        self.account=Account();self.pending=0;self.primero=True
    def decidir(self,p,_):
        self.account.execute(self.pending,p)
        self.pending=127 if self.primero else 0
        self.primero=False
        return self.pending


def main():
    official={(r['clave'],r['estrategia']):r for r in leer(OUT/'rondas.csv') if r['grupo'].endswith('_movil')}
    rows=[]
    for g,k,m,_,_,p in series():
        if not g.endswith('_movil'):continue
        obs=Observador();f=bytes(obs.recibir(x) for x in p)
        for name,tr in ([(n+' tope 63',UnLote(cls())) for n,cls in BASE.items()]
                         + [('Mantener un lote',Mantener()),('Giro32',Giro32()),('Brújula',Brujula())]):
            tape=bytearray();expuesto=0
            for x,fl in zip(p,f):
                tape.append(tr.decidir(x,fl))
                assert 0<=tr.account.shares<=63
                expuesto+=bool(tr.account.shares)
            c,q,n,dd=contabilizar(p,bytes(tape))
            assert (c,q,n)==(tr.account.cash,tr.account.shares,tr.account.orders)
            final=c+q*p[-1]
            if (k,name) in official:
                r=official[k,name]; assert (int(r['cierre']),float(r['caida_pct']))==(final,dd)
            rows.append(dict(grupo=g,clave=k,mercado=m,estrategia=name,cierre=final,caida_pct=dd,
                       ordenes=n,comisiones=5*n,tiempo_con_acciones_pct=100*expuesto/len(p)))
    guardar('exposicion_rondas.csv',rows)
    summary=[]
    for grupo in ('TOTAL','azar_A_movil','azar_B_movil'):
        sub=[r for r in rows if grupo=='TOTAL' or r['grupo']==grupo]
        giro={r['clave']:r for r in sub if r['estrategia']=='Giro32'}
        for n in dict.fromkeys(r['estrategia'] for r in sub):
            s=[r for r in sub if r['estrategia']==n]
            d=[giro[r['clave']]['cierre']-r['cierre'] for r in s]
            summary.append(dict(grupo=grupo,estrategia=n,rondas=len(s),mediana=median(r['cierre'] for r in s),
                mediana_caida=round(median(r['caida_pct'] for r in s),4),pierde=sum(r['cierre']<10000 for r in s),
                mediana_tiempo_invertido=round(median(r['tiempo_con_acciones_pct'] for r in s),3),
                mediana_comisiones=median(r['comisiones'] for r in s),
                gana_giro=sum(x>0 for x in d),empata_giro=d.count(0),pierde_giro=sum(x<0 for x in d),
                delta_giro_mediana=median(d)))
    guardar('exposicion_resumen.csv',summary)
    for r in summary:
        if r['grupo']=='TOTAL':print(r)


if __name__=='__main__':main()
