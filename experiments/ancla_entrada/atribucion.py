"""Explica la diferencia en AMD, a partir de las dos cintas de órdenes ya seleccionadas."""
from datos import OUT, escribir_texto, panel, serializar
from reglas import AnclaCierre, AnclaEntrada, catalogo


def main():
    nombre="AMD_20260717_1200"
    raw=next(p for m,p in panel("evaluacion") if m["clave"]==nombre and m["escala"]=="banda25")
    modelos=[AnclaCierre(),AnclaEntrada(catalogo()["G0-V8"])]
    primera=None
    efectivo=None
    for i, p in enumerate(raw):
        decisiones=[t.receive(p) for t in modelos]
        if primera is not None and i==primera["tick"]+1:
            efectivo=dict(tick=i,precio=p,carteras=[dict(caja=t.account.cash,acciones=t.account.shares)
                                                    for t in modelos])
        if primera is None and len(set(decisiones))>1:
            primera=dict(tick=i,precio=p,primera_compra=modelos[1].primera_compra,
                decisiones=decisiones,caja=modelos[0].account.cash, acciones=modelos[0].account.shares)
    assert primera is not None and efectivo is not None
    assert all(t.account.shares==0 for t in modelos)
    saldos=[t.account.cash for t in modelos]
    assert saldos==[21303,25127]
    escribir_texto(OUT/"atribucion_amd.json",serializar(dict(clave=nombre,
        estrategias=["Cierre confirmado","Venta a ocho"],primera_orden_distinta=primera,
        ejecucion_siguiente=efectivo,finales=saldos,ordenes=[t.account.orders for t in modelos])))


if __name__=="__main__":
    main()
