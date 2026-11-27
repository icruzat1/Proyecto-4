"""Sintetiza y coteja el programa de venta a ocho puntos en cuatro trazas de 20.000 ticks."""
from argparse import ArgumentParser
from functools import partial
from pathlib import Path

from datos import OUT, controles, huella_archivo, leer, panel
from programa import generar_ocho
from reglas import AnclaEntrada, ROOT, catalogo
from estudiar import finalistas
from tesla import series as series_tesla
from verificar_hw import verificar_programa


def main(ruta):
    nombre="G0-V8"
    if nombre not in finalistas():
        raise ValueError("La selección fijada no eligió el programa de ocho puntos.")
    pruebas={}
    for meta,raw in controles():
        if meta["clave"]=="practica":
            pruebas["practica"]=raw
        if meta["mercado"]=="AMD enero":
            pruebas["amd_enero"]=raw
    clave_amd="AMD_20260717_1200"
    pruebas["amd_julio"]=next(p for m,p in panel("evaluacion") if m["clave"]==clave_amd and m["escala"]=="banda25")
    externa=series_tesla(ruta)
    casos=externa[-1][1]
    clave_tsla=externa[-1][0]["clave"]
    pruebas["tesla_octubre"]=next(p for m,p in casos if m["escala"]=="banda25")
    todas=[r for f in ("controles.csv","evaluacion.csv","externa_resultados.csv") for r in leer(OUT/f)
           if r["regla"]==nombre]
    claves={"practica":("practica","price"),"amd_enero":("precios_AMD_3ene2022_20000_ticks","inicio128_banda25"),
            "amd_julio":(clave_amd,"banda25"),"tesla_octubre":(clave_tsla,"banda25")}
    referencias={k:next(r for r in todas if (r["clave"],r["escala"])==par) for k,par in claves.items()}
    esperados={k:int(v["patrimonio"]) for k,v in referencias.items()}
    assert esperados=={"practica":11685,"amd_enero":27330,"amd_julio":25127,"tesla_octubre":861}
    salida="ancla_venta_ocho_experimental.bin"
    final=verificar_programa(generar_ocho,ROOT/"build/ancla_entrada",OUT,
                           partial(AnclaEntrada,catalogo()[nombre]),pruebas,esperados,salida)
    assert huella_archivo(OUT/salida)==final["bitstream_sha256"]
    for ronda in final["simulaciones"]:
        ref=referencias[ronda["serie"]]
        assert ronda["sha_ordenes"]==ref["sha_ordenes"] and ronda["ordenes"]==int(ref["ordenes"])


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("tesla_zip",type=Path)
    main(parser.parse_args().tesla_zip)
