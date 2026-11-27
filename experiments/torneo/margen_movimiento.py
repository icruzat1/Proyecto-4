"""Cuánta amplitud queda al renunciar a los extremos del mejor tramo; diagnóstico, no estrategia."""
from statistics import median
from muestras import OUT,series,leer,escribir_csv

def correr():
    tabla=[];detalle=[]
    for e in ('G','H'):
        arr={m['clave']:p for m,p in series(e) if m['escala']=='banda25'}
        rs=[r for r in leer(OUT/f'oportunidades_{e}.csv') if r['escala']=='banda25']
        for r in rs:
            i=int(r['tick_compra']);j=int(r['tick_venta']);p=arr[r['clave']]
            for d in (0,64,390,780):
                if i+d>=j-d:w=10000
                else:
                    a=int(p[i+d]);b=int(p[j-d]);q=min(63,9995//a)
                    # La trayectoria ya se eligió con futuro conocido. Para esos dos precios
                    # fijos no se descarta retrospectivamente una operación que arroje pérdida.
                    w=10000+q*(b-a)-10
                if d==0: assert w==int(r['uno'])
                detalle.append(dict(tanda=e,mercado=r['mercado'],clave=r['clave'],retrasar_entrada_y_anticipar_salida=d,capital=w))
        for d in (0,64,390,780):
            sub=[r['capital'] for r in detalle if r['tanda']==e and r['retrasar_entrada_y_anticipar_salida']==d]
            tabla.append(dict(tanda=e,apartado_de_cada_extremo=d,n=len(sub),mediana=median(sub),media=sum(sub)/len(sub),alcanza_15610=sum(w>=15610 for w in sub)))
    escribir_csv(OUT/'amplitud_sin_extremos_rondas.csv',detalle);escribir_csv(OUT/'amplitud_sin_extremos.csv',tabla);print(tabla)
if __name__=='__main__':correr()
