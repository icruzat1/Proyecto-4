"""Contrastes emparejados, contribución de cada cambio y cobertura temporal."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
import json
from statistics import mean,median
from competir import OUT,ETAPAS,CAUSALES,ejecutar,construir,simular,leer,escribir_csv,reserva
from evaluacion import conocidas
from fuentes_feedback23 import sessions

NUEVA="ar_base_ruptura_reservar"
RECARGA="ar_base_ruptura_base"
PROFUNDA="ar_base_base_reservar"
TRAMOS="es_profunda_igual_maximo_seguir"
BASES=("SW1","amplitud",NUEVA,TRAMOS)


def sesiones(r):
    return set(sessions(date.fromisoformat(r["inicio"][:10]),date.fromisoformat(r["fin"][:10])))


def pares(filas,base="amplitud",nombre=NUEVA):
    a={r["clave"]:r for r in filas if r["nombre"]==base}
    b={r["clave"]:r for r in filas if r["nombre"]==nombre}
    assert set(a)==set(b)
    return [(k,int(a[k]["patrimonio"]),int(b[k]["patrimonio"])) for k in a]


def resumen(par):
    dif=[b-a for _,a,b in par]
    return dict(n=len(par),media_base=round(mean(a for _,a,_ in par),2),
                media_nueva=round(mean(b for _,_,b in par),2),dif_media=round(mean(dif),2),dif_mediana=median(dif),
                a_favor=sum(x>0 for x in dif),empates=dif.count(0),en_contra=sum(x<0 for x in dif),
                meta15_base=sum(a>=15610 for _,a,_ in par),meta15_nueva=sum(b>=15610 for _,_,b in par),
                meta23_base=sum(a>=23000 for _,a,_ in par),meta23_nueva=sum(b>=23000 for _,_,b in par),
                perdidas_base=sum(a<10000 for _,a,_ in par),perdidas_nueva=sum(b<10000 for _,_,b in par))


def ejecutar_diagnostico(procesos):
    dia="oficial"
    oficial=leer(OUT/(dia+"_rondas.csv"))
    fuentes=leer(ETAPAS[dia]/"sorteo25.csv")
    reservas={r["mercado"]:set() for r in fuentes}
    desarrollo={k:set() for k in reservas}
    fechas_c={k:set() for k in reservas}
    fechas_b={k:set() for k in reservas}
    for r in fuentes:
        ss=sesiones(r)
        assert len(ss)==52 and len(ss&reservas[r["mercado"]])==0
        reservas[r["mercado"]].update(ss)
    for e in ("formacion","seleccion","anterior_c"):
        d=fechas_c if e=="anterior_c" else desarrollo
        for r in leer(ETAPAS[e]/"sorteo25.csv"):
            d[r["mercado"]].update(sesiones(r))
    for r in leer(ETAPAS["anterior_c"].parent/"validacion_b/sorteo25.csv"):
        fechas_b[r["mercado"]].update(sesiones(r))
    assert all(not ss&desarrollo[m] for m,ss in reservas.items())
    solapes={m:dict(con_c=len(ss&fechas_c[m]),con_b=len(ss&fechas_b[m]),con_desarrollo=len(ss&desarrollo[m]))
             for m,ss in reservas.items()}
    trabajos=[(dia,m,px,("amplitud",RECARGA,PROFUNDA,NUEVA)) for m,px in reserva(ETAPAS[dia]) if m["escala"] in CAUSALES]
    with ProcessPoolExecutor(max_workers=procesos) as pool:
        filas=[r for bloque in pool.map(ejecutar,trabajos) for r in bloque]
    cf={(r["escala"],r["clave"],r["nombre"]):int(r["patrimonio"]) for r in oficial}
    for r in filas:
        if r["nombre"] in ("amplitud",NUEVA):
            assert int(r["patrimonio"])==cf[r["escala"],r["clave"],r["nombre"]]
    escribir_csv(OUT/"descomposicion_rondas.csv",filas)
    diagnostico={}
    pares_salida=[]
    ab=[]
    for escala in CAUSALES:
        tabla=[r for r in oficial if r["escala"]==escala]
        for control in ("amplitud","SW1"):
            for etiqueta,sub in (("todos",tabla),("sin_piso",[r for r in tabla if int(r["piso"])==0])):
                combinacion=pares(sub,control)
                pares_salida.append(dict(escala=escala,control=control,grupo=etiqueta,**resumen(combinacion)))
            combinacion=pares(tabla,control)
            mayor=max(combinacion,key=lambda x:x[2])
            pares_salida.append(dict(escala=escala,control=control,grupo="sin_mayor_cierre",**resumen([x for x in combinacion if x[0]!=mayor[0]])))
        for k in ("amplitud",RECARGA,PROFUNDA,NUEVA):
            sub=[r for r in filas if r["escala"]==escala and r["nombre"]==k]
            val=[r["patrimonio"] for r in sub]
            ab.append(dict(escala=escala,nombre=k,media=round(mean(val),2),mediana=median(val),meta15=sum(v>=15610 for v in val),
                           meta23=sum(v>=23000 for v in val),perdidas=sum(v<10000 for v in val)))
    pr=[r for r in oficial if r["escala"]=="banda25" and r["nombre"]==NUEVA]
    mayor=max(pr,key=lambda r:int(r["patrimonio"]))
    diagnostico["mayor_ronda"]=mayor
    diagnostico["minimo"]=min(pr,key=lambda r:int(r["patrimonio"]))
    diagnostico["solape"]=solapes
    diagnostico["desde"]=min(r["inicio"][:10] for r in fuentes)
    diagnostico["hasta"]=max(r["fin"][:10] for r in fuentes)
    _,_,px=next(x for x in conocidas() if x[1]["clave"].startswith("AAPL_20220712_") and x[1]["escala"]=="banda25")
    apple={}
    for nombre in BASES:
        bot=construir(nombre)
        eventos=[]
        sin=0
        acciones_pico=0
        pico_precio=px.index(max(px))
        for i,p in enumerate(px):
            antes=bot.account.shares
            bot.receive(p)
            if bot.account.shares!=antes:
                eventos.append((i,p,bot.account.shares-antes))
            if i==pico_precio:
                acciones_pico=bot.account.shares
            sin+=not bot.account.shares
        a=bot.account
        cero=construir(nombre)
        cero.account.commission=0
        apple[nombre]=dict(patrimonio=a.cash+px[-1]*a.shares,comision=a.orders*a.commission,ordenes=a.orders,
                           sin_tarifa=simular(cero,px)["patrimonio"],acciones_maximo=acciones_pico,ticks_caja=sin,eventos=eventos)
    diagnostico["apple"]=apple
    for n,secuencia in (("paridad_control",("formacion","seleccion")),("otros",("anterior_c","historico_1","historico_2"))):
        for e in secuencia:
            ref=ETAPAS[e]
            ref_c=(ref/"amplitud_rondas.csv") if "alternativas_52" not in str(ref) else (ref/"comparacion_cuatro.csv")
            base={(r["clave"],r["escala"],r["nombre"]):r["patrimonio"] for r in leer(ref_c) if r["nombre"] in ("SW1","amplitud_participar_4")}
            for r in leer(OUT/(e+"_rondas.csv")):
                nombre="amplitud_participar_4" if r["nombre"]=="amplitud" else r["nombre"]
                k=r["clave"],r["escala"],nombre
                if k in base:
                    assert r["patrimonio"]==base[k]
    escribir_csv(OUT/"comparacion_pareada.csv",pares_salida)
    escribir_csv(OUT/"descomposicion.csv",ab)
    (OUT/"diagnostico.json").write_text(json.dumps(diagnostico,indent=2,ensure_ascii=False)+"\n")
    print("Ablaciones",ab[:4])
    print("Pares",pares_salida[:3])
    print("Apple",{n:d["patrimonio"] for n,d in apple.items()})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--procesos",type=int,default=3)
    ejecutar_diagnostico(p.parse_args().procesos)
