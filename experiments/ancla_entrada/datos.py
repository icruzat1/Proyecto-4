"""Entradas, huellas y escritura reproducible del estudio."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from reglas import ROOT

EVIDENCIA = ROOT / "evidence/competition"
ANTERIOR = EVIDENCIA / "ancla_cierre"
OUT = EVIDENCIA / "ancla_entrada"
ESCALAS = ("banda25", "banda50", "extremos100")
CORTE = "2024-01-01"


def huella(datos):
    return sha256(datos).hexdigest()


def huella_archivo(ruta):
    return huella(ruta.read_bytes())


def leer(ruta):
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_texto(ruta, texto):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", newline="", encoding="utf-8", dir=ruta.parent,
                            delete=False) as f:
        temporal = Path(f.name)
        f.write(texto)
    try:
        os.replace(temporal, ruta)
    finally:
        temporal.unlink(missing_ok=True)


def escribir_csv(ruta, filas):
    from io import StringIO
    salida = StringIO(newline="")
    escritor = csv.DictWriter(salida, fieldnames=list(filas[0]), lineterminator="\n")
    escritor.writeheader()
    escritor.writerows(filas)
    escribir_texto(ruta, salida.getvalue())


def serializar(objeto):
    return json.dumps(objeto, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def panel(etapa):
    if etapa not in ("diseno", "evaluacion"):
        raise ValueError(etapa)
    manifest = leer(ANTERIOR/"fechas.csv")
    assert len(manifest) == 67 and len({v["clave"] for v in manifest}) == 67
    for activo in sorted({v["mercado"] for v in manifest}):
        del_activo = sorted((v for v in manifest if v["mercado"]==activo), key=lambda v:v["inicio"])
        assert all(a["fin"][:10]<b["inicio"][:10] for a,b in zip(del_activo,del_activo[1:]))
    validas = [v for v in manifest if (v["inicio"][:10]<CORTE)==(etapa=="diseno")]
    assert len(validas) == (32 if etapa=="diseno" else 35)
    if etapa == "diseno":
        assert all(v["fin"][:10] < CORTE for v in validas)
    with np.load(ANTERIOR/"precios.npz",allow_pickle=False) as datos:
        for v in validas:
            matriz=datos[v["clave"]]
            assert matriz.shape==(3,20000) and matriz.dtype==np.uint8 and int(v["sesiones"])==52
            for i,esc in enumerate(ESCALAS):
                raw=matriz[i].tobytes()
                assert huella(raw)==v["sha_"+esc] and min(raw)>=1
                yield dict(etapa=etapa,clave=v["clave"],mercado=v["mercado"],escala=esc,
                           inicio=v["inicio"],fin=v["fin"],extremos=int(v["extremos_"+esc])),raw


def controles():
    fuentes = [(ROOT/"tb/practica.csv","price","Práctica oficial"),
               (EVIDENCIA/"amd_2022_enero/precios_AMD_3ene2022_20000_ticks.csv","inicio128_banda25","AMD enero"),
               (ROOT/"tb/practica_meta.csv","price","Práctica histórica META")]
    for archivo,campo,nombre in fuentes:
        filas=leer(archivo)
        assert [int(r["tick"]) for r in filas]==list(range(20000))
        raw=bytes(int(r[campo]) for r in filas)
        yield dict(etapa="control",clave=archivo.stem,mercado=nombre,escala=campo,
                   inicio="",fin="",extremos=raw.count(1)+raw.count(255)),raw
