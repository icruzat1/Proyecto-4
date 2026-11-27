"""Añade la comparación de comisiones y seis señales al informe acumulativo."""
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
OUT = ROOT/"evidence/competition/ancla_seguimiento"
sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
from informe import H, M, W, MUTED, Pagina, numero

FECHA = "25 NOV 2026"
EMPRESAS = {"NFLX":"Netflix","AAPL":"Apple","TSLA":"Tesla","AMD":"AMD","META":"Meta"}
NOMBRES = {"SW1":"Ancla original","mitad":"Conservar la mitad","mitad_protegida":"Mitad protegida",
           "seis_alza":"Seis · seguir alzas","seis_ambos":"Seis · alzas y bajas","seis_mitad":"Seis · media posición"}


def leer(n):
    with (OUT/n).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def escala_principal(tabla):
    return [r for r in tabla if r["escala"]=="banda25"]


def comisiones(pg,n):
    pg.titulo("COSTO DE OPERAR","Cuánto cuestan las comisiones",
        "Se repitieron las 127 rondas de Ancla original con comisión de 5 y con comisión cero. Se recalcularon todas las compras, ventas y cantidades al recibir cada precio.",n,fecha=FECHA)
    datos=escala_principal(leer("comisiones.csv"))
    filas=[]
    for t,nombre in EMPRESAS.items():
        rs=[r for r in datos if r["mercado"]==t]
        filas.append((nombre,len(rs),numero(median(int(r["tarifa"]) for r in rs)),
                      numero(median(int(r["delta"]) for r in rs)),
                      sum(int(r["neto"])<10000 for r in rs),sum(int(r["sin_comision"])<10000 for r in rs)))
    pg.subtitulo(172,"Efecto sobre el cierre en cada empresa")
    pg.tabla(190,[84,53,85,99,89,95],["Empresa","Rondas","Comisión¹","Mejora neta²","Pierde con³","Pierde sin³"],filas,paso=23)
    pg.p(M,338,"¹ Total pagado por ronda, mediana. ² Diferencia mediana entre el patrimonio al operar gratis y el patrimonio con comisión. Una caja distinta puede cambiar la cantidad de acciones que se compra. ³ Número de cierres por debajo de 10.000.",size=10,leading=14.5,color=MUTED)
    pg.nota(420,"El coste típico fue pequeño frente a la brecha de Apple",
        "En la escala principal, la comisión total mediana fue 55 y eliminarla mejoró el cierre en 42 de mediana. Fueron las mismas 34 fechas bajo 10.000, las mismas 23 que alcanzaron 15.610 y las mismas 10 que alcanzaron 23.000.")
    pg.subtitulo(561,"Cuándo sí puede ser decisiva")
    pg.p(M,577,"La comisión es fija por orden ejecutada. Si se compran dos acciones y se venden las dos un punto más arriba, la operación gana 2 antes de comisiones y pierde 8 después de pagar 5 en cada orden. La exposición, el recorrido del precio y el tamaño del lote determinan si la operación compensa.")
    pg.p(M,659,"En la ronda física de Apple, Fila 5 terminó en 11.275 y el ganador en 15.610. El número de ejecuciones físicas se desconoce. En el histórico público que comienza el 12 de julio, SW1 pagó 55 en banda ±25 %. Esa reconstrucción sirve de referencia para esa fecha.",size=10.4,leading=15,color=MUTED)


def ganancias(pg,n):
    pg.titulo("DECISIÓN DE COMPETENCIA","Ancla con seis señales de precio",
        "Cada 128 precios se compara el cierre con seis horizontes, de 128 a 4.096 ticks. Una tendencia necesita dos lecturas consecutivas con al menos cuatro votos netos a favor.",n,fecha=FECHA)
    rs=escala_principal(leer("resumen_posterior.csv"))
    filas=[(NOMBRES[r["regla"]],r["meta15"],r["meta23"],r["bajo"],r["mejor"]+" / "+r["peor"]) for r in rs]
    pg.subtitulo(175,"35 rondas desde 2024, reservadas para estas reglas")
    pg.tabla(192,[168,80,73,81,103],["Regla","≥ 15.610","≥ 23.000","Bajo 10.000","Mejor / peor¹"],filas,paso=23,acento=(0,3))
    pg.p(M,370,"¹ Número de cierres superiores o inferiores a SW1 en las mismas fechas. Las rondas empatadas se omiten de esta columna. Los objetivos y las pérdidas son conteos observados, con banda ±25 %.",size=10,leading=14.5,color=MUTED)
    pg.subtitulo(448,"Más ocasiones de alcanzar al ganador de Apple")
    pg.p(M,463,"Seis · seguir alzas compra al confirmarse la tendencia, conserva la reserva ordinaria de 3.000 y pospone ventas normales durante el alza. En las 92 rondas de desarrollo alcanzó 15.610 en 22 frente a 16 de SW1. En las 35 posteriores lo hizo en 9 frente a 7. Al dar un quinto de peso a cada empresa, las frecuencias posteriores fueron 35,6 % y 30,9 %, respectivamente.")
    pg.p(M,550,"El coste fue un aumento de 7 a 11 rondas bajo 10.000 en el grupo posterior y una mediana conjunta de 11.167 frente a 11.514. Ambas alcanzaron 23.000 tres veces. La comisión mediana de la alternativa fue 30 frente a 40 de SW1.")
    pg.nota(656,"Qué resultado depende de la selección",
        "El orden fijado antes de la validación priorizó 23.000, luego 15.610. En desarrollo eligió Mitad protegida y Seis · alzas y bajas dentro de sus familias. Ninguna mejoró los aciertos a 23.000 en el corte posterior. Seguir alzas es una candidata para el objetivo de 15.610.")


def verificacion(pg,n):
    pg.titulo("PRUEBA ADICIONAL Y FPGA","Comprobación sin la maestra",
        "Se localizaron tres ventanas adicionales de 52 sesiones que no comparten fechas con las 127 anteriores dentro de la misma empresa. Se compararon sobre las tres escalas del estudio.",n,fecha=FECHA)
    rs=escala_principal(leer("rondas_adicional.csv"))
    casos={}
    for r in rs:
        casos.setdefault(r["mercado"],{})[r["regla"]]=int(r["patrimonio"])
    fechas={r["mercado"]:r["inicio"][:10] for r in rs}
    filas=[(EMPRESAS[t],fechas[t],numero(casos[t]["SW1"]),numero(casos[t]["seis_alza"]),
            numero(casos[t]["seis_alza"]-casos[t]["SW1"])) for t in ("AAPL","META","NFLX")]
    pg.subtitulo(171,"Patrimonio en las fechas adicionales, banda ±25 %")
    pg.tabla(188,[97,101,112,112,83],["Empresa","Inicio","Ancla SW1","Seguir alzas","Diferencia"],filas,paso=24)
    pg.p(M,310,"Son tres ventanas de tres empresas. En la de Netflix la alternativa terminó en 9.993. La muestra adicional disponible carece de una ventana nueva completa de Tesla y AMD. En la muestra de 127, Tesla aporta seis.",size=10.4,leading=15,color=MUTED)
    hw=json.loads((OUT/"hardware.json").read_text())
    pruebas=hw["simulaciones"]
    ticks=sum(r["ticks"] for r in pruebas)
    pico=max(r["ciclos_max"] for r in pruebas)
    pg.subtitulo(415,"Las seis señales caben en el procesador actual")
    pg.p(M,431,f"El Espino ejecuta las seis comparaciones en secuencia cada 128 ticks usando un búfer circular de 32 cierres. Se verificaron {numero(ticks)} ticks en {len(pruebas)} series. El programa ensamblado, el simulador del SoC y el modelo coincidieron en las órdenes y en la cartera de cada tick.")
    pg.p(M,507,f"El peor tiempo observado fue de {numero(pico)} ciclos sobre un presupuesto de 2.262. El ruteo alcanzó {numero(round(hw['fmax_mhz'],1))} MHz para un reloj de 25 MHz y ocupó {numero(hw['celdas'])} de {numero(hw['capacidad'])} celdas lógicas. La imagen es experimental y se comprobó en simulación.")
    pg.nota(633,"Qué versión usar según el objetivo",
        "SW1 tiene menos cierres con pérdida en la validación de 35 rondas. Seguir alzas es la opción para probar si se acepta ese coste a cambio de más cierres sobre 15.610. El selector instalado queda en su estado actual.")


def construir(base, destino):
    anterior=PdfReader(base,strict=True)
    titulos=[p.extract_text() for p in list(anterior.pages)[26:]]
    if not any("Ancla en los cinco mercados" in t for t in titulos):
        raise ValueError("Falta el estudio de los cinco mercados en la base.")
    if any("Cuánto cuestan las comisiones" in t for t in titulos) or base.resolve()==destino.resolve():
        raise ValueError("La base debe ser anterior a este anexo y distinta del destino.")
    b=BytesIO()
    dibujo=canvas.Canvas(b,pagesize=(W,H))
    p=Pagina(dibujo)
    for j,func in enumerate((comisiones,ganancias,verificacion),1):
        func(p,len(anterior.pages)+j)
        dibujo.showPage()
    dibujo.save()
    b.seek(0)
    w=PdfWriter(clone_from=anterior)
    w.append(PdfReader(b),import_outline=False)
    tmp=destino.with_suffix(".tmp")
    with tmp.open("wb") as f:
        w.write(f)
    nuevo=PdfReader(tmp,strict=True)
    assert len(nuevo.pages)==len(anterior.pages)+3
    for a,b in zip(anterior.pages,nuevo.pages):
        assert a.extract_text()==b.extract_text() and a.get_contents().get_data()==b.get_contents().get_data()
    tmp.replace(destino)


if __name__=="__main__":
    arg=ArgumentParser()
    arg.add_argument("base",type=Path)
    arg.add_argument("salida",type=Path)
    p=arg.parse_args()
    construir(p.base,p.salida)
