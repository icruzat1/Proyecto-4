"""Añade los históricos de las cinco empresas evaluables al informe acumulativo."""
from argparse import ArgumentParser
import csv
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evidence/competition/ancla_maestra"
sys.path.insert(0, str(ROOT/"experiments/ancla_cierre"))
from informe import H, M, W, MUTED, Pagina, numero

FECHA = "25 NOV 2026"
EMPRESAS = {"NFLX":"Netflix", "AAPL":"Apple", "TSLA":"Tesla", "AMD":"AMD", "META":"Meta"}
REGLAS = {"SW1":"Ancla original", "tramos_rango":"Dos tramos", "segundo_confirmado":"Tramo confirmado",
          "lote8":"Lote mínimo de 8", "proteccion":"Venta defensiva", "rebote":"Entrada por rebote",
          "salida":"Salida tras retroceso", "inicio25":"Compra inicial del 25 %"}


def leer(nombre):
    with (OUT/nombre).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def pct(x):
    return f"{float(x):.1f}".replace(".",",")+" %"


def empresas(panel="total", escala="banda25"):
    return {(r["mercado"], r["regla"]): r for r in leer("por_empresa_cinco.csv")
            if r["panel"]==panel and r["escala"]==escala}


def pesos(panel="total", escala="banda25"):
    return {r["regla"]:r for r in leer("equilibrado_cinco.csv")
            if r["panel"]==panel and r["escala"]==escala}


def eleccion(pg,n):
    datos = empresas()
    total = sum(int(datos[t,"SW1"]["rondas"]) for t in EMPRESAS)
    pg.titulo("MERCADOS DE LA COMPETENCIA","Ancla en los cinco mercados",
        f"Se compararon ocho reglas de Ancla sobre {total} ventanas de Netflix, Apple, Tesla, AMD y Meta. Cada empresa recibe el 20 % de peso en la decisión para la maestra.",n,fecha=FECHA)
    pg.subtitulo(176,"Patrimonio mediano, después de comisiones")
    filas = []
    for t, nombre in EMPRESAS.items():
        base = datos[t,"SW1"]
        filas.append((nombre,base["rondas"],numero(base["mediana"]),numero(datos[t,"tramos_rango"]["mediana"]),
            numero(datos[t,"inicio25"]["mediana"]),numero(base["mediana_mantener"])))
    pg.tabla(193,[96,54,88,87,93,87],["Empresa","Rondas","Ancla SW1","Dos tramos","Inicio 25 %","Mantener"],filas,paso=24)
    pg.p(M,354,"Caja inicial de 10.000, sin acciones ni historial. Cada ventana incluye 20.000 precios de minuto observados en 52 sesiones. Las alternativas reciben los mismos precios y pagan 5 por orden ejecutada al tick siguiente. El benchmark del curso compra al primer precio.",size=10.4,leading=15,color=MUTED)
    pg.subtitulo(444,"Por qué el número de rondas cambia la interpretación")
    pg.p(M,458,"AMD y Meta aportan 88 de las 127 ventanas, mientras que Tesla aporta seis. Para evaluar una meta se calcula primero el porcentaje de rondas de cada empresa que la alcanzan, y luego se promedian los cinco porcentajes. Las fechas de una misma empresa son disjuntas. Dos empresas pueden compartir calendario.")
    pg.p(M,549,"La escala principal convierte los precios a bytes usando el cierre de la sesión anterior y una banda del ±25 %. Se repitió el ensayo con una banda del ±50 % y con los extremos de cada ventana llevados a 100–255. Son tres versiones de los mismos minutos.")
    pg.nota(665,"Qué explica el saldo observado en Apple",
        "La prueba física terminó en 11.275. Las épocas de inicio y la conversión de precios afectan la simulación. La ventana pública de julio sirve como comparación histórica hasta disponer de la secuencia de la maestra.")


def alternativas(pg,n):
    total, posterior = pesos(), pesos("desde_2024")
    pg.titulo("SELECCIÓN DE ESTRATEGIA","Qué regla llevar a la maestra",
        "Se comparan dos objetivos de patrimonio y el riesgo de terminar bajo los 10.000 iniciales. Cada cifra es una frecuencia histórica con igual peso para las cinco empresas.",n,fecha=FECHA)
    pg.subtitulo(172,"Resultados sobre las 127 ventanas en banda ±25 %")
    filas = [(nombre,pct(total[k]["sobre_15610_pct"]),pct(total[k]["sobre_23000_pct"]),pct(total[k]["bajo_10000_pct"]))
             for k,nombre in REGLAS.items()]
    pg.tabla(189,[205,101,98,101],["Versión","≥ 15.610","≥ 23.000","Bajo 10.000"],filas,paso=22,acento=(0,))
    pg.p(M,408,"15.610 fue el patrimonio final del ganador físico en Apple. Los resultados de las demás filas de la competencia en estos históricos se desconocen. 23.000 es el objetivo equilibrado del proyecto.",size=10.1,leading=14.5,color=MUTED)
    pg.subtitulo(483,"Cómo cambia al separar las fechas")
    a,b,c = (posterior[k] for k in ("SW1","rebote","inicio25"))
    pg.p(M,499,f"Desde 2024, el objetivo de 23.000 se alcanzó en el {pct(a['sobre_23000_pct'])} ponderado de SW1, {pct(b['sobre_23000_pct'])} con entrada por rebote y {pct(c['sobre_23000_pct'])} con compra inicial parcial. Este corte tiene 35 ventanas, entre ellas dos de Tesla.")
    pg.p(M,570,f"En el conjunto completo, el resultado de SW1 para 15.610 cambia del {pct(total['SW1']['sobre_15610_pct'])} en la banda principal al {pct(pesos(escala='banda50')['SW1']['sobre_15610_pct'])} con banda ±50 % y al {pct(pesos(escala='extremos100')['SW1']['sobre_15610_pct'])} en la escala 100–255.")
    pg.nota(665,"Elección práctica",
        "Ancla original en SW1 es la referencia física para la próxima ronda. La versión por rebote merece otra prueba para la meta de 23.000. Tesla tiene seis ventanas y la conversión exacta de la maestra aún está abierta.")


def diagnostico(pg,n):
    datos = empresas("solo_2022")
    pg.titulo("DIAGNÓSTICO DE LAS ENTRADAS","Qué pasó en las rondas de 2022",
        "La maestra mostró rondas de 2022. Las ventanas de esta tabla comienzan durante ese año y emplean la escala histórica principal. Son cierres medianos después de comisiones.",n,fecha=FECHA)
    filas = [(nombre,datos[t,"SW1"]["rondas"],*(numero(datos[t,k]["mediana"]) for k in ("SW1","rebote","inicio25")))
             for t,nombre in EMPRESAS.items()]
    pg.tabla(169,[129,60,103,108,105],["Empresa","Rondas","Ancla SW1","Rebote","Inicio 25 %"],filas,paso=22)
    pg.subtitulo(353,"Netflix y la compra de una primera posición")
    rondas=[r for r in leer("rondas_cinco.csv") if r["mercado"]=="NFLX" and r["escala"]=="banda25"]
    originales=[r for r in rondas if r["regla"]=="SW1"]
    cuenta=sum(int(r["patrimonio"])<int(r["comprar_mantener"]) for r in originales)
    exposicion=median(int(r["ticks_con_acciones"])/200 for r in originales)
    valor=empresas()["NFLX","inicio25"]
    pg.p(M,367,f"Comprar y mantener superó a SW1 en {cuenta} de {len(originales)} rondas de Netflix. En la ronda mediana SW1 tuvo acciones durante el {pct(exposicion)} de los ticks. Para poner a prueba la entrada se asignó un cuarto de la caja a la primera orden, una sola vez, y después se aplicaron las reglas originales.")
    pg.p(M,451,f"En Netflix esa compra inicial superó a SW1 en {valor['mejor']} rondas, empató en {valor['igual']} y perdió en {valor['peor']}. La diferencia mediana entre ambos cierres para una misma fecha fue de {numero(valor['delta_mediana'])}. Estas mismas fechas motivaron la prueba.")
    pg.subtitulo(536,"Las comisiones y las pérdidas de mercado")
    para_regla=lambda k:[r for r in leer("rondas_cinco.csv") if r["regla"]==k and r["escala"]=="banda25"]
    base,lote=para_regla("SW1"),para_regla("lote8")
    tarifa=lambda v: int(median(int(r["comision_total"]) for r in v))
    baja=lambda v: sum(int(r["patrimonio"])<10000 for r in v)
    pg.p(M,550,f"En las 127 fechas, exigir ocho acciones como mínimo en las compras ordinarias redujo la mediana de comisiones de {tarifa(base)} a {tarifa(lote)}. El número de cierres por debajo de 10.000 fue {baja(base)} para SW1 y {baja(lote)} con el filtro. La captura de Apple no registra las órdenes para atribuirle un coste exacto.")
    pg.nota(668,"Una ventana pública comparable",
        "En Apple, del 12 de julio al 22 de septiembre de 2022, SW1 simuló 11.383 en banda ±25 %. En Tesla se incluyeron julio y octubre de 2022. La captura de enero de 2022 queda como observación de otros equipos.")


def maestra(pg,n):
    pg.titulo("EVIDENCIA DE LABORATORIO","Lo que muestran las tres fotos",
        "El equipo de Ignacio participó en Apple. Las curvas de Tesla y Meta corresponden a otros equipos. Las cifras siguientes mantienen separados los cortes de pantalla y los cierres.",n,fecha=FECHA)
    pg.tabla(164,[151,87,92,78,97],["Mercado","Momento","Mantener","Fila propia","Primero"],[
        ("Apple · julio 2022","Día 50","10.262","9.772","16.178"),("Apple · julio 2022","Cierre","s/d","11.275","15.610"),
        ("Tesla · enero 2022","Día 48","8.115","—","16.581"),("Meta · febrero 2022","Día 52","10.955","—","23.215")],paso=22,acento=(1,))
    pg.p(M,292,"Apple remontó 1.503 después de la foto. Una diferencia de 4.335 atribuible solo a comisiones directas requeriría 867 ejecuciones más que el ganador a 5 cada una. El número real de operaciones del equipo sigue sin conocerse.",size=10.3,leading=15)
    pg.p(M,352,"Se contrastaron dos archivos independientes de cierres de Apple. En cada uno se revisaron los 7.800 inicios de minuto de julio que cubren 20.000 precios en 52 o 53 sesiones. Con la transformación 100–255 y los dos relojes ensayados, ninguna cartera coincidió con ambos saldos de la maestra.",size=10.3,leading=15)
    pg.subtitulo(438,"Meta permite medir la ganancia de una sola variación")
    registros={(r["regla"],int(r["tick"])):r for r in leer("meta_por_tick.csv")}
    filas=[]
    for k in ("SW1","rebote","tramos_rango"):
        ant,salto,corte,fin=(registros[k,i] for i in (17199,17200,19860,19999))
        filas.append((REGLAS[k],ant["acciones"],numero(int(salto["patrimonio"])-int(ant["patrimonio"])),
                     numero(corte["patrimonio"]),numero(fin["patrimonio"])))
    pg.tabla(456,[145,75,82,100,103],["Simulación","Acciones¹","Ganancia","Día 52","Final CSV"],filas,paso=22)
    pg.p(M,558,"¹ Acciones en cartera antes de pasar de 108 a 184 en el tick 17.200. En el tick 19.860 se reproducen el precio 181 y el benchmark de 10.955 de las 14:50 del día 52. SW1 pagó 40 en ocho compras y 30 en seis ventas durante los 20.000 ticks.",size=10.3,leading=15)
    pg.nota(654,"En la próxima prueba con la maestra",
        "Seleccionar SW1 una vez antes del primer precio. Si la maestra permite registrar la ronda, guardar los precios y las órdenes ejecutadas de la fila propia. Con ese registro se pueden enfrentar todas las variantes exactamente al mercado del laboratorio.")

    hw = json.loads((OUT/"hardware.json").read_text(encoding="utf8"))
    simulados = sum(r["ticks"] for r in hw["simulaciones"])
    pg.p(M,750,f"Control técnico del firmware experimental de dos tramos. El modelo y la simulación del procesador coincidieron en {numero(simulados)} ticks de práctica, Meta, AMD y Tesla.",size=9.4,leading=13,color=MUTED)


def construir(base, destino):
    anterior=PdfReader(base)
    if base.resolve()==destino.resolve() or len(anterior.pages)<26 or "Qué modo llevar al laboratorio" not in anterior.pages[25].extract_text():
        raise ValueError("Se requiere el informe acumulativo del proyecto y un destino distinto.")
    if any("Ancla en los cinco mercados" in p.extract_text() for p in list(anterior.pages)[26:]):
        raise ValueError("El informe ya contiene esta comparación.")
    buf=BytesIO()
    c=canvas.Canvas(buf,pagesize=(W,H))
    pg=Pagina(c)
    for i,funcion in enumerate((eleccion,alternativas,diagnostico,maestra),start=1):
        funcion(pg,len(anterior.pages)+i)
        c.showPage()
    c.save()
    buf.seek(0)
    escritor=PdfWriter(clone_from=anterior)
    escritor.append(PdfReader(buf),import_outline=False)
    destino.parent.mkdir(parents=True,exist_ok=True)
    temporal=destino.with_suffix(".tmp")
    escritor.write(temporal)
    nuevo=PdfReader(temporal)
    assert len(nuevo.pages)==len(anterior.pages)+4
    for a,b in zip(anterior.pages,nuevo.pages):
        assert a.get_contents().get_data()==b.get_contents().get_data() and a.extract_text()==b.extract_text()
    temporal.replace(destino)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("salida",type=Path)
    args=p.parse_args()
    construir(args.base,args.salida)
