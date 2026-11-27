"""Compara software, emulador de instrucciones y RTL ciclo a ciclo, y construye la imagen aislada."""
import argparse
import sys
from amplitud import AnclaAmplitud, NOMBRES
from rv_amplitud import generar as amplitud, INICIO_DATOS
from generar_rv import oscilador, retencion
from evaluar_cosecha import ROOT, OUT, crear, reserva, simular
from datos import controles
sys.path.insert(0, str(ROOT/"experiments/ancla_cierre"))
from verificar_hw import verificar_programa

GENERADORES = {"retener_1_16":retencion, "osc_64_8_16_0":oscilador, "amplitud_participar_4":amplitud}


def main(nombre):
    generar=GENERADORES[nombre]
    datos={"practica":next(raw for m,raw in controles() if m["clave"]=="practica")}
    for m,raw in reserva(OUT/"validacion_b"):
        if m["escala"]=="banda25" and m["mercado"] not in datos:
            datos[m["mercado"]]=raw
    assert len(datos)==6 and all(len(raw)==20000 for raw in datos.values())
    if nombre in NOMBRES:
        from evaluacion import conocidas
        _,_,datos["Apple_julio_2022"]=next(t for t in conocidas() if t[1]["clave"].startswith("AAPL_20220712_")
                                              and t[1]["escala"]=="banda25")
        # Mayor residencia en el byte mínimo: ejercita acumulación y ventas sucesivas.
        candidatas=((m,raw) for m,raw in reserva(OUT/"contraste_c") if m["escala"]=="banda25")
        minimos,precios=max(candidatas,key=lambda t:t[1].count(1))
        assert precios.count(1)>0
        datos[minimos["clave"]]=precios
    def fabricar():
        return AnclaAmplitud(*NOMBRES[nombre]) if nombre in NOMBRES else crear(nombre)
    objetivo={key:simular(fabricar(),raw)["patrimonio"] for key,raw in datos.items()}
    d=OUT/nombre
    d.mkdir(exist_ok=True)
    verificar_programa(generar, ROOT/"build/cosecha"/nombre, d, fabricar,datos,objetivo,
                       nombre+".bin", registrar_cierres=False, inicio_datos=INICIO_DATOS if nombre in NOMBRES else 1024)
    (d/(nombre+".s")).write_text(generar(),encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modelo",choices=GENERADORES)
    main(parser.parse_args().modelo)
