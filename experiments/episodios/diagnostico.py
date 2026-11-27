"""Cuánto capital separa dos tamaños de orden durante una misma señal de compra."""
import csv, json
from funciones import *


def medir_secuencias():
    muestras = []
    for panel in ("L", "M"):
        for m, precios in ventanas(panel):
            if m["escala"] != "banda25":
                continue
            d = senal_ancla(precios)
            _, _, cinta, port = estado(precios, FRIO)
            for t in range(len(precios) - 9):
                if port[t, 1] or cinta[t] >> 6 != 1 or precios[t] <= 8:
                    continue
                if t and d[t-1] <= -4:
                    continue
                if np.any(d[t:t+8] > -4) or np.min(precios[t:t+9]) <= 8:
                    continue
                if port[t, 0] < 3005 + 21 * int(precios[t]):
                    continue
                # Se comparan exactamente la misma caja, señal, inventario y ocho fills.
                c0 = c1 = int(port[t, 0])
                q0 = q1 = 0
                diferencias = []
                for i in range(t, t+8):
                    p = int(precios[i])
                    precio_fill = int(precios[i+1])
                    k0 = min(63, max(0, c0-3005)//p)
                    nivel = min(3, 1 + (-int(d[i])-4)//16)
                    k1 = min(nivel*21, max(0, c1-3005)//p)
                    c0, q0 = llena(c0, q0, 64+k0 if k0 else 0, precio_fill)
                    c1, q1 = llena(c1, q1, 64+k1 if k1 else 0, precio_fill)
                    diferencias.append(q0-q1)
                muestras.append(dict(tanda=panel,clave=m["clave"],mercado=m["mercado"],tick=t,
                        brecha_1=diferencias[0],brecha_4=diferencias[3],brecha_8=diferencias[7],q_SW1=q0,q_Claude=q1))
    escribir_csv(OUT/"episodios_compra.csv",muestras)
    partes = {}
    for tag in ("L","M","todas"):
        filas = [r for r in muestras if tag == "todas" or r["tanda"] == tag]
        partes[tag] = dict(episodios=len(filas),ventanas=len({(r["tanda"],r["clave"]) for r in filas}),
                    mediana_brecha_1=float(np.median([r["brecha_1"] for r in filas])),
                    mediana_brecha_8=float(np.median([r["brecha_8"] for r in filas])),
                    dentro_dos_8=sum(abs(r["brecha_8"])<=2 for r in filas))
    p = np.array([100]+[98]*9, dtype=np.uint8)
    control = {}
    for n, o in (("SW1", bot_revisor(p,0)), ("Claude",bot_revisor(p,1)), ("una_por_nivel",compras_por_nivel(p,False))):
        c=10000;q=orden=0
        for precio, nueva in zip(p,o):
            c,q=llena(c,q,orden,int(precio));orden=int(nueva)
        w,ordenes,comision,*_=cuenta(p,o)
        control[n] = dict(acciones=q,caja=c,comisiones=int(comision),ordenes=int(ordenes))
    result=dict(episodios=partes,control_100_a_98=control)
    (OUT/"diagnostico.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)

if __name__=="__main__":
    medir_secuencias()
