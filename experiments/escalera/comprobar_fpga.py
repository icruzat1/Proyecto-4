"""Ensambla y verifica en RTL la estrategia con la práctica y los cinco mercados."""
import argparse
import sys
from pathlib import Path
from competir import ROOT,OUT,ETAPAS,construir,leer,reserva,simular
from confirmacion import motor
import rv_escalera
import rv_recarga
import rv_meta_amplitud
import rv_caja
from caja import CajaProtegida
from datos import controles
from evaluacion import conocidas
sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
from verificar_hw import verificar_programa


def ejecutar(nombre):
    d=OUT/"firmware"/nombre
    build=ROOT/"build/escalera"/nombre
    d.mkdir(parents=True,exist_ok=True)
    if nombre==rv_recarga.NOMBRE:
        generar,datos=rv_recarga.generar,rv_recarga.INICIO_DATOS
    elif nombre=="caja_protegida":
        generar,datos=rv_caja.generar,rv_recarga.INICIO_DATOS
    elif nombre=="cierre_16000_amplitud":
        generar,datos=rv_meta_amplitud.generar,rv_recarga.INICIO_DATOS
    elif nombre in ("reservaamp","reservasw"):
        generar,datos=(rv_recarga.solo_reserva,rv_recarga.INICIO_DATOS) if nombre=="reservaamp" else (rv_recarga.reserva_sw1,1024)
    elif nombre==rv_escalera.NOMBRE or nombre in (f"cierre_{u}_{rv_escalera.NOMBRE}" for u in (16000,23500)):
        umbral=int(nombre.split("_")[1]) if nombre.startswith("cierre_") else 0
        generar,datos=lambda:rv_escalera.generar(umbral),rv_escalera.DATOS
    else:
        raise ValueError(nombre)
    px={"practica":next(v for m,v in controles() if m["clave"]=="practica")}
    ronda={m["clave"]:(m,v) for m,v in reserva(ETAPAS["oficial"]) if m["escala"]=="banda25"}
    for empresa in ("NFLX","AAPL","TSLA","AMD","META"):
        clave=next(k for k,(m,_) in ronda.items() if m["mercado"]==empresa)
        px[clave]=ronda[clave][1]
    # Además se incluyen el mejor y peor cierre de esta candidata en la reserva.
    def fabrica():
        if nombre=="caja_protegida":
            return CajaProtegida()
        return motor(nombre) if nombre in ("reservaamp","reservasw") else construir(nombre)
    archivo="filtro_oficial_d_rondas.csv" if nombre in ("reservaamp","reservasw") else "oficial_rondas.csv"
    if nombre=="caja_protegida":
        archivo="caja_D_rondas.csv"
    dev=[r for r in leer(OUT/archivo) if r["nombre"]==nombre and r["escala"]=="banda25"]
    for f in (min,max):
        clave=f(dev,key=lambda r:int(r["patrimonio"]))["clave"]
        px[clave]=ronda[clave][1]
    _,_,px["Apple_julio_2022"]=next(r for r in conocidas() if r[1]["clave"].startswith("AAPL_20220712_") and r[1]["escala"]=="banda25")
    if nombre=="cierre_16000_amplitud":
        con_meta=[r for r in leer(OUT/"metas_repetidas_rondas.csv") if r["etapa"]=="E" and r["nombre"]==nombre
                  and r["escala"]=="banda25" and int(r["patrimonio"])>=15610 and int(r["piso"])==0]
        k=con_meta[0]["clave"]
        px["E_"+k]=next(v for m,v in reserva(OUT/"confirmacion") if m["clave"]==k and m["escala"]=="banda25")
    if nombre=="caja_protegida":
        finales=[r for r in leer(OUT/"caja_F_rondas.csv") if r["nombre"]==nombre and r["escala"]=="banda25"]
        for etiqueta,clave in (("F_primer_piso",next(r["clave"] for r in finales if r["nivel"]=="1")),
                               ("F_segundo_piso",next(r["clave"] for r in finales if r["nivel"]=="2"))):
            px[etiqueta+"_"+clave]=next(v for m,v in reserva(OUT/"confirmacion_f") if m["clave"]==clave and m["escala"]=="banda25")
    assert all(len(v)==20000 for v in px.values())
    objetivos={k:simular(fabrica(),v)["patrimonio"] for k,v in px.items()}
    verificar_programa(generar,build,d,fabrica,px,objetivos,nombre+".bin",
                       registrar_cierres=False,inicio_datos=datos)
    (d/(nombre+".s")).write_text(generar(),encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("nombre")
    ejecutar(p.parse_args().nombre)
