"""Mide el inventario de SW1 durante las subidas y caídas de los mismos históricos."""
import numpy as np

from funciones import ESCALAS, FRIO, OUT, escribir_csv, estado, ventanas


def tramo_mayor(precios, signo):
    """Mayor subida absoluta en precios*signo. En empate conserva el primer extremo."""
    serie = signo * precios
    recorrido = serie - np.minimum.accumulate(serie)
    fin = int(np.argmax(recorrido))
    if recorrido[fin] == 0:
        return None
    return int(np.argmin(serie[:fin])), fin


def inventario(precios):
    _, _, _, cuenta = estado(precios, FRIO)
    precios = precios.astype(np.int64)
    caja, acciones = cuenta.T
    patrimonio = caja + acciones * precios
    exposicion = 100 * acciones * precios / patrimonio
    salida = {}
    for nombre, signo in (('subida', 1), ('caida', -1)):
        tramo = tramo_mayor(precios, signo)
        if tramo is None:
            return None
        a, b = tramo
        salida.update({f'ticks_{nombre}': b-a, f'cambio_precio_{nombre}': int(precios[b]-precios[a]),
                       f'inventario_{nombre}_pct': float(np.mean(exposicion[a:b]))})
    # La posición del primer tick ya se conoce antes de observar el movimiento del bloque.
    # Se incluyen 51 bloques completos. Cada bloque tiene 390 cambios de precio.
    indices = np.arange(0, len(precios)-390, 390)
    variacion = precios[indices+390] - precios[indices]
    for nombre, mascara in (('alza', variacion>0), ('baja', variacion<0)):
        salida['bloques_'+nombre] = int(mascara.sum())
        if np.any(mascara):
            salida['posicion_previa_'+nombre+'_pct'] = float(exposicion[indices[mascara]].mean())
        else:
            salida['posicion_previa_'+nombre+'_pct'] = None
    return salida


def comparar():
    datos, resumen = [], []
    for nombre in ('N','O','P','Q'):
        for meta, precios in ventanas(nombre):
            fila = inventario(precios)
            if fila is not None:
                datos.append(dict(tanda=nombre, escala=meta['escala'], mercado=meta['mercado'],
                                  ventana=meta['clave'], toca_uno=int(precios.min()==1), **fila))
        for escala in ESCALAS:
            for filtro in ('todas','sin_precio_uno'):
                filas = [r for r in datos if r['tanda']==nombre and r['escala']==escala
                         and (filtro=='todas' or not r['toca_uno'])]
                extremos = [(r['inventario_subida_pct'],r['inventario_caida_pct']) for r in filas]
                bloques = [(r['posicion_previa_alza_pct'],r['posicion_previa_baja_pct']) for r in filas
                           if r['bloques_alza']>0 and r['bloques_baja']>0]
                for criterio, pares in (('mayor_tramo', extremos),('bloques_390', bloques)):
                    alza,baja = np.array(pares).T
                    resumen.append(dict(tanda=nombre, escala=escala, filtro=filtro, medida=criterio,
                                        ventanas=len(pares), mas_invertido_en_baja=int(sum(baja>alza)),
                                        mediana_alza_pct=float(np.median(alza)), mediana_baja_pct=float(np.median(baja)),
                                        mediana_baja_menos_alza_pp=float(np.median(baja-alza))))
    escribir_csv(OUT/'exposicion_rondas.csv',datos)
    escribir_csv(OUT/'exposicion_resumen.csv',resumen)
    for r in resumen:
        if r['filtro']=='todas' and r['escala']=='banda25':
            print(r['tanda'],r['medida'],r['ventanas'],r['mas_invertido_en_baja'],round(r['mediana_baja_menos_alza_pp'],1))


if __name__=='__main__':
    comparar()
