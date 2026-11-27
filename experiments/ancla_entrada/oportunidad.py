"""Mide la oportunidad retrospectiva sin entregar al trader ninguna señal futura."""
from collections import Counter

import numpy as np

from datos import OUT, escribir_csv, panel
from reglas import ROOT
from reference import Account
from testigo_retrospectivo23 import witness


def oportunidades(meta,raw):
    precios=np.frombuffer(raw,dtype=np.uint8).astype(np.int64)
    # El tick 0 solo permite emitir. La primera compra puede ejecutarse en el tick 1.
    minimos=np.minimum.accumulate(precios[1:-1])
    altos=precios[2:]
    factor=float(np.max(altos/minimos))
    cota_alcanza=bool(np.any(10000*altos>=23000*minimos))
    final,tick,ciclos,tape=witness(precios)
    account=Account()
    anterior=0
    for p, orden in zip(raw,tape):
        account.execute(anterior,p)
        assert account.cash>=0 and 0<=account.shares<=63
        anterior=int(orden)
    assert account.shares==0 and account.cash==final and account.orders==2*ciclos
    return dict(**meta,factor_un_ciclo=round(factor,5),cota_un_ciclo_23=int(cota_alcanza),
                testigo_varios_23=int(tick>=0),tick_testigo=tick,operaciones_completas=ciclos)


def main():
    for etapa in ("diseno","evaluacion"):
        filas=[oportunidades(m,p) for m,p in panel(etapa)]
        escribir_csv(OUT/("oportunidad_"+etapa+".csv"),filas)
        for esc in ("banda25","banda50","extremos100"):
            sub=[r for r in filas if r["escala"]==esc]
            print(etapa,esc,len(sub),sum(r["cota_un_ciclo_23"] for r in sub),sum(r["testigo_varios_23"] for r in sub))


if __name__=="__main__":
    main()
