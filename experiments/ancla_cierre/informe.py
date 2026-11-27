"""Añade el ensayo de cierre confirmado al informe acumulativo y verifica sus páginas previas."""
import argparse
import csv
import io
import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[2]
EVIDENCIA = ROOT / "evidence/competition/ancla_cierre"
W, H = 595, 842
M, WIDTH = 45, 505
NAVY, TEAL, INK = "#142E43", "#126E67", "#1C3242"
MUTED, LINE, LIGHT, PALE, AMBER = "#4B6370", "#CCD9DB", "#F1F5F5", "#E1F1ED", "#92591D"


def leer(nombre):
    with (EVIDENCIA / nombre).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def numero(valor):
    return f"{float(valor):,.1f}".removesuffix(".0").replace(",", "_").replace(".", ",").replace("_", ".")


def tinta(code):
    return colors.HexColor(code)


class Pagina:
    def __init__(self, dibujo):
        self.c = dibujo

    def texto(self, x, top, s, size=10, color=INK, bold=False, align="left"):
        self.c.setFillColor(tinta(color))
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        draw = self.c.drawRightString if align == "right" else self.c.drawString
        draw(x, H-top, str(s))

    def rect(self, x, top, w, h, fill):
        self.c.setFillColor(tinta(fill))
        self.c.rect(x, H-top-h, w, h, stroke=0, fill=1)

    def p(self, x, top, s, w=WIDTH, size=10.7, leading=15.7, color=INK):
        style = ParagraphStyle("cuerpo", fontName="Helvetica", fontSize=size, leading=leading,
                               textColor=tinta(color), spaceBefore=0, spaceAfter=0)
        item = Paragraph(s, style)
        _, h = item.wrap(w, H)
        item.drawOn(self.c, x, H-top-h)
        return top+h

    def titulo(self, seccion, titulo, bajada, n, fecha="24 NOV 2026"):
        self.rect(0, 0, W, 5, TEAL)
        self.texto(M, 43, "PROYECTO 4  /  TRADER FPGA", 9.2, TEAL, True)
        self.texto(W-M, 43, fecha + "  /  " + seccion, 8.8, MUTED, True, "right")
        self.texto(M, 91, titulo, 28, NAVY, True)
        self.p(M, 105, bajada, size=11.3, leading=16, color=MUTED)
        self.rect(M, 792, WIDTH, 0.8, LINE)
        self.texto(M, 811, "UAndes  /  Arquitectura de Computadores", 8.5, MUTED)
        self.texto(W-M, 811, f"Modo equilibrado  /  {n}", 8.5, MUTED, align="right")

    def subtitulo(self, top, s):
        self.texto(M, top, s, 16.2, NAVY, True)

    def tabla(self, top, anchos, cabecera, filas, acento=(), paso=22):
        assert sum(anchos) == WIDTH
        self.rect(M, top, WIDTH, 25, NAVY)
        x = M
        for j, (w, title) in enumerate(zip(anchos, cabecera)):
            self.texto(x+9 if not j else x+w-10, top+16.5, title, 9.2, "#FFFFFF", True,
                       "left" if not j else "right")
            x += w
        y = top+25
        for i, fila in enumerate(filas):
            fuerte = i in acento
            if fuerte or i % 2 == 0:
                self.rect(M, y, WIDTH, paso, PALE if fuerte else LIGHT)
            x = M
            for j, (w, valor) in enumerate(zip(anchos, fila)):
                self.texto(x+9 if not j else x+w-10, y+paso*0.67, valor, 10.1,
                           TEAL if fuerte else INK, fuerte, "left" if not j else "right")
                x += w
            y += paso
        self.rect(M, y, WIDTH, 0.7, LINE)
        return y

    def nota(self, top, titulo, s, relleno=PALE, banda=TEAL):
        body = Paragraph(s, ParagraphStyle("nota", fontName="Helvetica", fontSize=10.5,
                         leading=15.3, textColor=tinta(INK)))
        _, h = body.wrap(WIDTH-30, H)
        self.rect(M, top, WIDTH, h+43, relleno)
        self.rect(M, top, 3.5, h+43, banda)
        self.texto(M+14, top+19, titulo, 10.8, banda, True)
        body.drawOn(self.c, M+14, H-top-27-h)
        return top+43+h


def pagina_rebotes(pg, numero_pagina):
    resumen = {(r["grupo"], r["estrategia"]): r for r in leer("rebotes_resumen.csv")}
    filas = leer("rebotes_rondas.csv")
    pg.titulo("ENSAYO POSTERIOR", "Vender antes en los rebotes",
        "Se probó un único cambio después de identificar las 59 rondas en que Ancla nunca alcanzó 23.000. Se mantuvieron las compras, la reserva y el cierre confirmado.", numero_pagina)
    pg.nota(166, "La venta más temprana redujo pérdidas y costó una meta",
        "La variante vendió al quedar el precio cuatro unidades sobre su referencia interna. La regla anterior esperaba dieciséis. La mediana de órdenes pasó de 12 a 23 por ronda, y la mediana del patrimonio final bajó de 11.514 a 11.176.")
    pg.subtitulo(290, "Resultados en los dos modelos de software")
    grupos = [("Cinco mercados, banda ±25 %","principal"),
              ("Hasta 5 % en los límites","poco_borde"),
              ("Cinco fechas reservadas antes","cinco_reservadas"),
              ("Cinco mercados, banda ±50 %","banda50"),
              ("Extremos del tramo a 100–255","extremos100"),
              ("Otros cuatro mercados","otros_mercados")]
    datos = []
    for titulo, grupo in grupos:
        a, b = resumen[grupo,"confirmada"], resumen[grupo,"rebote"]
        datos.append((titulo, a["rondas"], a["meta"], b["meta"], a["perdidas"], b["perdidas"]))
    pg.tabla(307, [169,45,65,65,83,78],
             ["Grupo", "Rondas", "Meta ant.", "Meta nueva", "Pérd. ant.", "Pérd. nueva"],
             datos, acento=(0,), paso=22)
    pg.p(M,475,"Cada pareja compara el cierre confirmado anterior con la nueva venta en rebotes. Los grupos y escalas de los cinco mercados reutilizan rondas. El último grupo añade siete secuencias de Amazon, Microsoft, Nvidia y PayPal, archivadas en otro estudio con su propia conversión de precios.",size=9.6,leading=14,color=MUTED)
    pg.subtitulo(556, "Qué pasó en las rondas que podían cambiar el resultado")
    por_clave = {}
    for r in filas:
        if r["escala"] == "banda25":
            por_clave.setdefault(r["clave"], {})[r["estrategia"]] = int(r["patrimonio"])
    perdidas = [k for k, d in por_clave.items() if d["confirmada"] >= 23000 > d["rebote"]]
    nuevas = [k for k, d in por_clave.items() if d["rebote"] >= 23000 > d["confirmada"]]
    assert perdidas == ["AMD_20221012_1024"] and not nuevas
    caso = por_clave[perdidas[0]]
    pg.p(M,569,
        f"Ninguna de las 59 rondas que antes quedaron bajo la meta pasó a 23.000. En AMD, desde el 12 de octubre de 2022, vender antes redujo el cierre de {numero(caso['confirmada'])} a {numero(caso['rebote'])}. En la práctica oficial la nueva regla dejó 9.175, frente a 11.917 con la venta anterior.")
    pg.p(M,631,"La caída mediana desde el máximo mejoró de 39,27 % a 31,57 % en las 67 rondas. En las siete secuencias de otras empresas, ambas variantes terminaron con cuatro pérdidas y cero metas.",size=10.4,leading=15)
    end = pg.nota(690,"Decisión para el modo equilibrado",
        "Se conserva como candidata de hardware Ancla con cierre confirmado y su regla de venta original. Adelantar la venta redujo el riesgo mediano y la frecuencia de alcanzar 23.000. El nuevo umbral queda documentado como ensayo de software.")
    assert end < 782


def armar_anexo(offset, incluir_rebotes=False):
    resumen = {(r["escala"], r["grupo"], r["mercado"], r["estrategia"]): r for r in leer("resumen.csv")}
    def dato(estrategia="Ancla confirmada", mercado="TOTAL", grupo="todas", escala="banda25"):
        return resumen[escala, grupo, mercado, estrategia]
    pares = next(r for r in leer("pares.csv") if (r["escala"], r["grupo"], r["mercado"], r["rival"]) ==
                 ("banda25", "todas", "TOTAL", "Ancla"))
    picos = leer("maximos_ancla.csv")
    picos_principal = {r["clave"] for r in picos if r["escala"] == "banda25" and int(r["maximo_ancla"]) >= 23000}
    ganadas = {r["clave"] for r in leer("rondas.csv") if r["escala"] == "banda25" and
               r["estrategia"] == "Ancla confirmada" and int(r["patrimonio"]) >= 23000}
    assert picos_principal == ganadas
    hardware = json.loads((EVIDENCIA / "hardware.json").read_text(encoding="utf-8"))
    prueba, amd = hardware["simulaciones"]
    total, base = dato(), dato("Ancla")
    buf = io.BytesIO()
    dibujo = canvas.Canvas(buf, pagesize=(W,H), pageCompression=1)
    pg = Pagina(dibujo)
    pg.titulo("ESTRATEGIAS", "Ancla con cierre confirmado",
              "Cada ronda parte con 10.000. La meta del modo equilibrado es terminar con al menos 23.000 de patrimonio después de comisiones.", offset+1)
    ancho = WIDTH/3
    pg.rect(M, 163, WIDTH, 72, LIGHT)
    for i, (valor, leyenda) in enumerate([
        (f"{total['meta']} de {total['rondas']}", "alcanzaron 23.000"),
        (f"{base['meta']} de {base['rondas']}", "con Ancla original"),
        (f"{total['perdidas']} de {total['rondas']}", "cerraron bajo 10.000")]):
        if i:
            pg.rect(M+i*ancho, 176, 0.8, 45, LINE)
        pg.texto(M+i*ancho+14, 197, valor, 25, TEAL if i == 0 else NAVY, True)
        pg.texto(M+i*ancho+14, 218, leyenda, 9.8, MUTED)
    pg.subtitulo(271, "Comparación sobre los mismos precios")
    nombres = [("Ancla original", "Ancla"), ("Ancla con un solo cierre","Ancla primer cierre"),
               ("Ancla con cierre confirmado","Ancla confirmada"), ("Ancla con reserva fija","Ancla reserva"),
               ("Ancla con reserva escalonada","Ancla escalonada"), ("Swing v2","Swing v2"),
               ("Swing v2.1","Swing v2.1"), ("Swing v3","Swing v3"), ("Swing v3.1","Swing v3.1"),
               ("Comprar y mantener","Banco"), ("No operar", "No operar")]
    filas = [(alias, d["meta"], d["perdidas"], numero(d["mediana"])) for alias, nombre in nombres for d in [dato(nombre)]]
    end = pg.tabla(286, [203, 89, 103, 110], ["Estrategia","Meta","Bajo 10.000","Mediana final"],
                   filas, (2,), 20)
    pg.p(M,end+11,"67 rondas con banda ±25 %. Cada compra o venta ejecutada cuesta 5. Comprar y mantener invierte al primer precio con una comisión y sirve como referencia.",size=9.1,leading=13,color=MUTED)
    pg.subtitulo(601, "Qué cambió al vender")
    pg.p(M,612,"Ancla inicia la venta cuando la caja más el valor de sus acciones llega a 23.500. Puede vender hasta 63 acciones por orden al precio siguiente. Si después de la última venta tiene menos de 23.000, retoma su estrategia. Al reunir 23.000 en caja y quedarse sin acciones, deja de operar.")
    end=pg.nota(674, "Qué ganó y qué cedió",
        f"Frente a Ancla original, la variante terminó con más patrimonio en {pares['gana']} rondas, empató en {pares['empata']} y terminó con menos en {pares['pierde']}. Conservó las cinco metas anteriores y añadió tres. Al asegurar la caja también renunció a parte de cinco subidas.")
    assert end < 782
    dibujo.showPage()

    pg.titulo("MERCADOS", "Dónde apareció la mejora",
        "Cada empresa aporta intervalos de 52 sesiones bursátiles consecutivas. Las estrategias reciben exactamente los mismos 20.000 cierres de un minuto por intervalo.", offset+2)
    filas=[]
    for mercado, nombre in [("AAPL","Apple"),("AMD","AMD"),("META","Meta"),("NFLX","Netflix"),("TSLA","Tesla")]:
        b, c = dato("Ancla", mercado), dato(mercado=mercado)
        filas.append((nombre,c["rondas"],b["meta"],c["meta"],c["perdidas"],numero(c["mediana"])))
    pg.tabla(164,[88,55,77,89,88,108],
        ["Mercado","Rondas","Meta Ancla","Meta cierre","Bajo 10.000¹","Mediana¹"],
        filas, paso=22)
    pg.p(M, 309,"¹ Pérdidas y mediana final de Ancla con cierre confirmado. Tesla aportó dos rondas entre marzo y septiembre de 2026.",size=9.2,leading=13,color=MUTED)
    pg.subtitulo(366,"Las cinco rondas con fechas nuevas")
    confi=dato(grupo="reserva")
    pg.p(M,378,f"Tres correspondieron a Meta y dos a Tesla. Ninguna compartía sesiones con los intervalos anteriores documentados para su empresa. Ancla original y la variante acertaron en {confi['meta']} de 5 y ambas evitaron pérdidas al cierre. Los tres aciertos adicionales del conjunto completo ocurrieron fuera de estas cinco rondas.")
    pg.subtitulo(468,"Cuánto pesa la conversión a precios de la placa")
    filas=[]
    for nombre,esc,grupo in [("Banda ±25 %","banda25","todas"),("Banda ±25 %, hasta 5 % en límites","banda25","max5pct"),
                             ("Banda ±50 %","banda50","todas"),("Extremos del tramo a 100–255","extremos100","todas")]:
        r=dato(grupo=grupo,escala=esc)
        filas.append((nombre,r["rondas"],r["meta"],r["perdidas"],numero(r["mediana"])))
    pg.tabla(484,[205,62,51,92,95],["Transformación","Rondas","Meta","Bajo 10.000","Mediana"],
             filas, acento=(1,),paso=21)
    pg.p(M,607,"Las bandas toman el cierre de la sesión anterior como referencia y recortan el precio a 1–255. La escala de extremos usa los máximos y mínimos de toda la ronda y solo sirve para medir sensibilidad. Las escalas comparten fechas.",size=9.8,leading=14,color=MUTED)
    end=pg.nota(662,"Qué limita el resultado",
       f"Ancla original llegó a valer 23.000 en algún minuto en solo {len(picos_principal)} de 67 rondas. La variante conservó la meta en esas mismas ocho. Las otras 59 requieren cambiar las decisiones anteriores a la venta. Las ocho metas aparecieron en rondas con más del 5 % de los precios en 1 o 255.")
    assert end < 782
    dibujo.showPage()

    pg.titulo("IMPLEMENTACIÓN","La prueba del firmware",
         "Se cotejó el programa que ejecuta el procesador de la placa con dos referencias de software y con las órdenes observadas en la interfaz SPI del simulador.", offset+3)
    pg.subtitulo(176, "AMD muestra por qué hace falta confirmar la caja")
    pg.p(M,188,"En el control del 3 de enero de 2022, el primer intento comenzó con 29.307 de patrimonio. Vender 1.274 acciones tomó varios ticks. Durante ese tiempo el precio cayó.",size=10.6,leading=15.2)
    filas=[]
    nombres=("Comienza la venta","Primer cierre","Vuelve a vender","Cierre confirmado")
    for nombre, ev in zip(nombres,amd["eventos"],strict=True):
        filas.append((nombre,numero(ev["tick"]),numero(ev["precio"]),numero(ev["acciones"]),numero(ev["caja"])))
    pg.tabla(240,[180,73,69,78,105],["Movimiento","Tick","Precio","Acciones","Caja"],
             filas, acento=(3,),paso=22)
    pg.p(M,366,"Sobre esta secuencia, Ancla original terminó en 13.086. Un único intento dejó 22.125. Al reanudar y vender una segunda vez, el firmware terminó en 27.330. El 10.017 observado con la maestra sigue como referencia separada porque desconocemos el inicio y la escala exactos.",size=10.4,leading=15)
    pg.subtitulo(442, "Dos controles de 20.000 ticks cada uno")
    filas=[(nombre,numero(s["patrimonio"]),numero(s["ordenes"]),numero(s["ciclos_max"])) for nombre,s in
           (("Práctica oficial",prueba),("AMD, control de enero",amd))]
    pg.tabla(459,[180,101,102,122],["Serie","Final","Órdenes","Máx. ciclos"],filas,paso=23)
    pg.p(M,545,f"En los 40.000 ticks coincidieron la orden emitida, la caja, las acciones y el patrimonio. Cada banco de pruebas aprobó sus cinco verificaciones. El mayor tiempo observado fue de {amd['ciclos_max']} ciclos, frente a un presupuesto de {numero(amd['plazo_ciclos'])} ciclos por decisión.",size=10.5,leading=15)
    pg.p(M,609,f"El programa ocupa {hardware['instrucciones']} instrucciones. La implementación en iCE40 utilizó {numero(hardware['celdas'])} de {numero(hardware['capacidad'])} celdas lógicas. El análisis posterior al ruteo estimó {str(hardware['fmax_mhz']).replace('.', ',')} MHz, por encima de los {hardware['objetivo_mhz']} MHz del proyecto.",size=10.5,leading=15)
    end=pg.nota(678,"Estado de la prueba en placa",
        "La imagen experimental está compilada y se comprobó en simulación en macOS. La prueba física con la maestra y la ejecución de estos comandos en Windows siguen pendientes. La placa de Ignacio conserva el selector SW1 Ancla, SW2 Swing v2 y SW3 Swing v3.")
    assert end < 782
    dibujo.showPage()
    if incluir_rebotes:
        pagina_rebotes(pg, offset+4)
        dibujo.showPage()
    dibujo.save()
    buf.seek(0)
    return buf


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("salida", type=Path)
    parser.add_argument("--rebotes", action="store_true", help="Incluir la prueba posterior de reventa.")
    args = parser.parse_args()
    if args.base.resolve() == args.salida.resolve():
        parser.error("Use una ruta distinta para el PDF de salida.")
    original = PdfReader(args.base)
    if "AMD" not in original.pages[-1].extract_text() or "40 inicios de enero" not in original.pages[-1].extract_text():
        parser.error("El documento de entrada debe terminar con el informe de AMD previo a este anexo.")
    contenido = armar_anexo(len(original.pages), args.rebotes)
    writer = PdfWriter(clone_from=original)
    writer.append(PdfReader(contenido), import_outline=False)
    args.salida.parent.mkdir(exist_ok=True, parents=True)
    temporal = args.salida.with_suffix(".tmp")
    writer.write(temporal)
    terminado = PdfReader(temporal)
    assert len(terminado.pages) == len(original.pages) + 3 + int(args.rebotes)
    for anterior, nueva in zip(original.pages, terminado.pages):
        assert anterior.extract_text() == nueva.extract_text()
        assert anterior.get_contents().get_data() == nueva.get_contents().get_data()
    temporal.replace(args.salida)
    print(f"{args.salida}  |  {len(terminado.pages)} páginas")


if __name__ == "__main__":
    main()
