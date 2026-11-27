"""Añade tres páginas verificadas al informe de 22 páginas."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from datos import OUT, leer
from reglas import ROOT
sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
from informe import H, M, MUTED, Pagina, W, numero

NOMBRES=[("Referencia con cierre","Cierre confirmado"), ("Compra en dos tramos","T5000-2"),
         ("Venta a ocho puntos","G0-V8")]


def porcentaje(x):
    return f"{float(x):.2f}".replace(".",",")+" %"


def anexo(inicio):
    resumen={(r["escala"],r["grupo"],r["regla"]):r for r in leer(OUT/"resumen_evaluacion.csv")}
    def fila(regla, grupo="todos", escala="banda25"):
        return resumen[escala,grupo,regla]
    archivo=BytesIO()
    dibujo=canvas.Canvas(archivo,pagesize=(W,H),pageCompression=1)
    pg=Pagina(dibujo)
    pg.titulo("EVALUACIÓN CRONOLÓGICA","Comprar por tramos o vender antes",
        "Se probaron 15 reglas de compra y 9 con una venta adicional. Las dos finalistas se eligieron con 32 rondas de 2022–2023. Aquí se evalúan en las 35 rondas posteriores.",inicio+1)
    pg.nota(162,"Una meta adicional en AMD",
        "Vender al subir ocho puntos desde la primera compra elevó las metas de 3 a 4 en las 35 rondas de evaluación. Ambas estrategias cerraron siete rondas bajo 10.000. La variante de compra en dos tramos tuvo la mayor mediana final.")
    pg.subtitulo(274,"Resultado de las 35 rondas de 2024–2026")
    rows=[(label,r["metas"],r["perdidas"],numero(r["mediana"]),porcentaje(r["caida_med"])) for label,k in NOMBRES for r in [fila(k)]]
    pg.tabla(291,[170,54,86,94,101],["Estrategia","Metas","Bajo 10.000","Mediana final","Caída mediana"],rows,(2,),24)
    pg.p(M,398,"La meta son 23.000 después de comisiones, partiendo de 10.000. La caída mide la mayor bajada desde un máximo dentro de cada ronda. Escala principal de banda ±25 %.",size=9.6,leading=14,color=MUTED)
    pg.subtitulo(458,"Dónde se concentraron los resultados")
    rows=[]
    for m,titulo in [("AAPL","Apple"),("AMD","AMD"),("META","Meta"),("NFLX","Netflix"),("TSLA","Tesla")]:
        a,b=fila("Cierre confirmado",m),fila("G0-V8",m)
        rows.append((titulo,a["rondas"],a["metas"],b["metas"],a["perdidas"],b["perdidas"]))
    pg.tabla(475,[83,52,81,92,99,98],["Empresa","Rondas","Metas ref.","Metas a ocho","Pérdidas ref.","Pérdidas a ocho"],rows,(1,),22)
    pg.p(M,625,"La venta a ocho evitó dos pérdidas en AMD y añadió una en Meta y otra en Netflix. En el cara a cara terminó con más patrimonio en 17 rondas, empató en 3 y obtuvo menos en 15.",size=10.5,leading=15)
    pg.nota(688,"Cómo funciona la compra conservadora",
        "Al entrar deja 5.000 en caja. Si el precio cae un cuarto desde la primera compra ejecutada, libera el segundo tramo hasta la reserva ordinaria de 3.000. En la evaluación alcanzó las mismas tres metas que la referencia y redujo su caída mediana a 33,04 %.")
    dibujo.showPage()

    pg.titulo("ORDEN Y PRECIO DE EJECUCIÓN","La operación que cambió AMD",
        "Ronda del 17 de julio al 29 de septiembre de 2026. De sus 20.000 precios, 450 tocaron un límite de la placa (2,25 %).",inicio+2)
    auditoria=json.loads((OUT/"atribucion_amd.json").read_text(encoding="utf-8"))
    evento=auditoria["primera_orden_distinta"]; ejec=auditoria["ejecucion_siguiente"]
    pg.nota(157,"La primera diferencia ocurrió en el tick "+numero(evento["tick"]),
        f"Las dos estrategias tenían 55 acciones y 3.065 de caja. La primera compra se había ejecutado a {evento['primera_compra']}. Al ver el precio {evento['precio']}, la variante ordenó vender. En el minuto siguiente vendió las 55 a {ejec['precio']} y pasó a 10.760 de caja. La referencia conservó las acciones.")
    pg.subtitulo(274,"Qué cambió al completar la ronda")
    rs=[r for r in leer(OUT/"evaluacion.csv") if r["escala"]=="banda25" and r["clave"]==auditoria["clave"]]
    rs={r["regla"]:r for r in rs}
    rows=[(label,numero(r["patrimonio"]),r["ordenes"],numero(r["comisiones"]),porcentaje(r["caida_pct"])) for label,k in NOMBRES for r in [rs[k]]]
    pg.tabla(290,[161,90,66,84,104],["Estrategia","Final","Órdenes","Comisiones","Caída máx."],rows,(2,),23)
    pg.p(M,400,"La variante aseguró 25.127 en caja en el tick 16.623. La página 22 probaba adelantar la salida respecto de una media. Esta regla cuenta ocho puntos desde el precio efectivo de entrada. Una orden se ejecuta al precio siguiente.",size=10.3,leading=15)
    pg.subtitulo(477,"Hasta dónde alcanza una sola compra y venta")
    oportunidad=leer(OUT/"oportunidad_evaluacion.csv")
    rows=[]
    for nombre,esc in [("Banda ±25 %","banda25"),("Banda ±50 %","banda50"),("Extremos a 100–255","extremos100")]:
        s=[r for r in oportunidad if r["escala"]==esc]
        rows.append((nombre,fila("G0-V8",escala=esc)["metas"],
            str(sum(int(r["cota_un_ciclo_23"]) for r in s)),str(sum(int(r["testigo_varios_23"]) for r in s))))
    pg.tabla(492,[157,93,121,134],["Escala · 35 rondas","Metas a ocho","Cota de un ciclo¹","Varios ciclos²"],rows,paso=22)
    pg.p(M,598,"¹ Rondas en que comprar en un mínimo y vender en un máximo posterior habría permitido multiplicar el capital por 2,3, suponiendo ejecución ideal sin comisiones ni límite de cantidad. Es una cota favorable.",size=9.8,leading=14,color=MUTED)
    pg.p(M,647,"² Operaciones con conocimiento del futuro, con un máximo de 63 acciones en cartera, pago de comisiones y ejecución al tick siguiente. Alcanzaron 23.000 en las 35 rondas de cada escala. Sirven para medir qué trayectorias ofrecían la oportunidad.",size=9.8,leading=14,color=MUTED)
    pg.nota(706,"Sensibilidad de la meta",
        "En banda ±50 % y en la escala 100–255 las tres estrategias terminaron en 0 de 35. En banda ±25 %, la venta a ocho consiguió una meta entre las 26 rondas con hasta 5 % de precios en los límites.")
    dibujo.showPage()

    pg.titulo("DATOS EXTERNOS Y FPGA","Dos rondas nuevas de Tesla",
        "Se sortearon dos ventanas de 52 sesiones sin fechas compartidas con Tesla en los ensayos anteriores. Se usaron cierres de un minuto de la sesión regular, ajustados por la división de acciones de agosto de 2022.",inicio+3)
    muestra=leer(OUT/"externa_resultados.csv")
    filas=[]
    for k,label in [("TSLA_H2_20220705_1216","5 jul. a 15 sep. 2022"),("TSLA_H2_20221013_1018","13 oct. a 27 dic. 2022")]:
        r={v["regla"]:v for v in muestra if v["clave"]==k and v["escala"]=="banda25"}
        filas.append((label,numero(r["Cierre confirmado"]["patrimonio"]),numero(r["T5000-2"]["patrimonio"]),numero(r["G0-V8"]["patrimonio"])))
    pg.tabla(173,[178,100,120,107],["Intervalo","Referencia","Dos tramos","Venta a ocho"],filas,paso=25)
    pg.p(M,263,"En la segunda ronda, la venta a ocho acabó con 1 de caja y 860 acciones valoradas a 1. El patrimonio final fue 861. La regla de emergencia permitió comprometer casi todo el capital durante la caída.",size=10.6,leading=15.5)
    pg.p(M,320,'Fuente de los datos externos · <link href="https://historicaldata.net/stocks.html?direct=1" color="#126E67">HistoricalData.net, muestra de acciones del segundo semestre de 2022.</link>',size=9.4,leading=14,color=MUTED)
    pg.subtitulo(389,"El firmware reprodujo los resultados favorables y adversos")
    hw=json.loads((OUT/"hardware.json").read_text(encoding="utf-8"))
    rotulos={"practica":"Práctica oficial","amd_enero":"AMD · enero 2022","amd_julio":"AMD · julio 2026","tesla_octubre":"Tesla · octubre 2022"}
    filas=[(rotulos[x["serie"]],numero(x["patrimonio"]),numero(x["ordenes"]),numero(x["ciclos_max"])) for x in hw["simulaciones"]]
    pg.tabla(405,[181,101,100,123],["Simulación del circuito","Final","Órdenes","Máx. ciclos"],filas,(2,),24)
    pg.p(M,541,f"En 80.000 ticks coincidieron el byte de orden, la caja, las acciones y el patrimonio con el modelo de software. El emulador verificó además los registros de caja y acciones. Las cuatro simulaciones pasaron 5/5 pruebas. El caso más lento tomó 676 de 2.262 ciclos.",size=10.5,leading=15)
    pg.p(M,611,f"El programa ocupa {hw['instrucciones']} instrucciones y {numero(hw['celdas'])} de {numero(hw['capacidad'])} celdas del iCE40. El ruteo estimó {str(hw['fmax_mhz']).replace('.',',')} MHz para un reloj de 25 MHz. Se generó una imagen experimental independiente en macOS.",size=10.5,leading=15)
    pg.nota(686,"Decisión para el laboratorio",
        "La nueva imagen queda lista para una prueba comparativa con la maestra. El acierto adicional depende de un solo intervalo y Tesla mostró que el capital aún puede caer bajo 1.000. La imagen física conserva su selector. Quedan pendientes la prueba en placa y la ejecución en Windows.")
    dibujo.showPage()
    dibujo.save()
    archivo.seek(0)
    return archivo


def main(base,salida):
    if base.resolve()==salida.resolve():
        raise ValueError("Use rutas distintas para el original y el resultado.")
    viejo=PdfReader(base)
    if len(viejo.pages)!=22 or "Vender antes en los rebotes" not in viejo.pages[-1].extract_text():
        raise ValueError("La base esperada es el acumulativo de 22 páginas con la prueba de rebotes.")
    writer=PdfWriter(clone_from=viejo)
    writer.append(PdfReader(anexo(len(viejo.pages))),import_outline=False)
    salida.parent.mkdir(parents=True,exist_ok=True)
    temporal=salida.with_suffix(".tmp")
    writer.write(temporal)
    nuevo=PdfReader(temporal)
    assert len(nuevo.pages)==25
    for a,b in zip(viejo.pages,nuevo.pages):
        assert a.extract_text()==b.extract_text() and a.get_contents().get_data()==b.get_contents().get_data()
    temporal.replace(salida)
    print(f"{salida} · 25 páginas")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("salida",type=Path)
    args=parser.parse_args()
    main(args.base,args.salida)
