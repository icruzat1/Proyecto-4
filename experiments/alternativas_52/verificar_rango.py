"""Comprueba ensamblador, procesador, coste del circuito y plazo con 20.000 ticks por vector."""
import sys
from evaluacion import OUT, simular
from datos import controles
from datos_reserva import reserva
from modelos import ROOT, fabricar
sys.path.insert(0,str(ROOT))
from experiments.alternativas_52.firmware_rango import generar

def main():
    sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
    from verificar_hw import verificar_programa
    series={"practica":next(raw for m,raw in controles() if m["clave"]=="practica")}
    for m,raw in reserva():
        if m["escala"]=="banda25" and m["mercado"] not in series:
            series[m["mercado"]]=raw
    assert len(series)==6
    modelo=lambda:fabricar("rango256_coste")
    objetivos={clave:simular(modelo(),px)["patrimonio"] for clave,px in series.items()}
    assert generar()==(OUT/"rango256_coste.s").read_text()
    verificar_programa(generar,ROOT/"build/alternativas_52/rango",OUT/"firmware_rango",
                       modelo,series,objetivos,"rango256_coste_experimental.bin",registrar_cierres=False)

if __name__=="__main__":
    main()
