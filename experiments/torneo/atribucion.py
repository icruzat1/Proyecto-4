"""Cuánto de una ventaja potencial ya existía en la cartera de Ancla antes del cierre."""
import numpy as np
from muestras import OUT, series, escribir_csv
from seguro import sombra

def main():
    rs=[]; resumen=[]
    for e in ('G','H'):
        for m,p in series(e):
            if m['escala']!='banda25':continue
            qs,w,od=sombra(p)
            ip=int(np.argmax(w)); precio=p.astype(np.int64); d=np.diff(precio)
            pos=int(np.argmax(d)); neg=int(np.argmin(d)); libre=w[pos]-qs[pos]*precio[pos]
            # Si en t-1 supiéramos del salto al tick t, la cartera ya debería poseer esas acciones.
            rs.append(dict(tanda=e,mercado=m['mercado'],clave=m['clave'],cierre=int(w[-1]),pico=int(w[ip]),tick_pico=ip,
             devuelto=int(w[ip]-w[-1]),subida_un_tick=int(d[pos]),tick_subida=pos+1,q_antes_subida=int(qs[pos]),
             aporte_subida=int(d[pos]*qs[pos]),saldo_antes=int(libre),baja_un_tick=int(d[neg]),q_antes_baja=int(qs[neg]),
             aporte_baja=int(d[neg]*qs[neg])))
        ss=[v for v in rs if v['tanda']==e]
        resumen.append(dict(tanda=e,n=len(ss),pico_mediano=float(np.median([s['pico'] for s in ss])),
             retroceso_al_cierre_mediano=float(np.median([s['devuelto'] for s in ss])),
             toco15610=sum(s['pico']>=15610 for s in ss),cerro15610=sum(s['cierre']>=15610 for s in ss),
             toco23000=sum(s['pico']>=23000 for s in ss),cerro23000=sum(s['cierre']>=23000 for s in ss),
             sin_acciones_mayor_salto=sum(s['q_antes_subida']==0 for s in ss),
             con_acciones_peor_salto=sum(s['q_antes_baja']>0 for s in ss),
             subida_mediana=float(np.median([s['subida_un_tick'] for s in ss]))))
    escribir_csv(OUT/'atribucion_por_ronda.csv',rs);escribir_csv(OUT/'atribucion_resumen.csv',resumen);print(resumen)
if __name__=='__main__':main()
