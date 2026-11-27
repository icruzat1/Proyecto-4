"""Cruza los tres modos cargados, Giro32-R y la referencia sobre los mismos bytes."""
import argparse
from io import BytesIO
from pathlib import Path
from statistics import median
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from datos import ANTERIOR, OUT, escribir_csv, leer, panel
from reglas import ROOT
from informe import H, M, MUTED, Pagina, W, numero

sys.path.insert(0, str(ROOT / "experiments/giro32_mejora"))
from giro32r import Giro32R
from observador import Observador

MODOS = {"SW1": "Ancla", "SW2": "Swing v2", "SW3": "Swing v3"}
META = 23_000
ESCALA = "banda25"


def giro(precios):
    observador, regla = Observador(), Giro32R()
    for precio in precios:
        regla.decidir(precio, observador.recibir(precio))
    return regla.account.cash + regla.account.shares * precios[-1]


def cruzar():
    anteriores = {(r["clave"], r["estrategia"]): r for r in leer(ANTERIOR / "rondas.csv")
                  if r["escala"] == ESCALA}
    oportunidades = {r["clave"]: int(r["cota_un_ciclo_23"])
                     for r in leer(OUT / "oportunidad_evaluacion.csv") if r["escala"] == ESCALA}
    filas = []
    for caso, precios in panel("evaluacion"):
        if caso["escala"] != ESCALA:
            continue
        clave = caso["clave"]
        resultados = {sw: anteriores[clave, estrategia] for sw, estrategia in MODOS.items()}
        finales = {sw: int(r["patrimonio"]) for sw, r in resultados.items()}
        mejor_con_reintegro = max(finales[sw] + int(r["comisiones"]) for sw, r in resultados.items())
        filas.append(dict(clave=clave, mercado=caso["mercado"], inicio=caso["inicio"], fin=caso["fin"],
                          escala=ESCALA, **finales, banco=int(anteriores[clave, "Banco"]["patrimonio"]),
                          giro32r=giro(precios), mejor_final=max(finales.values()),
                          mejor_con_reintegro=mejor_con_reintegro, cota_un_ciclo_23=oportunidades[clave]))
    assert len(filas) == len(oportunidades) == 35 and {r["clave"] for r in filas} == oportunidades.keys()
    return filas


def pagina(filas, n):
    memoria = BytesIO()
    dibujo = canvas.Canvas(memoria, pagesize=(W, H), pageCompression=1)
    pg = Pagina(dibujo)
    pg.titulo("PRUEBA CON LA MAESTRA", "Qué modo llevar al laboratorio",
              "El selector ya cargado se comparó en las mismas 35 rondas históricas posteriores a 2023. "
              "Cada ronda empezó con 10.000, usó 20.000 precios y aplicó la escala de banda ±25 %.", n)
    pg.nota(157, "Qué significa terminar con 11.960",
            "La ganancia sería 1.960 (+19,6 %). 11.960 fue la mediana de la compra en dos tramos, una regla experimental. "
            "Con una serie oculta de la maestra todavía desconocemos el patrimonio final.")
    pg.subtitulo(266, "Qué lograron los tres botones")
    practica = {r["estrategia"]: int(r["patrimonio"]) for r in leer(ANTERIOR / "rondas.csv")
                if r["clave"] == "practica" and r["escala"] == "price"}
    tabla = []
    for sw, nombre in MODOS.items():
        valores = [r[sw] for r in filas]
        tabla.append((f"{sw}  {nombre}", numero(practica[nombre]), numero(median(valores)),
                      str(sum(x >= META for x in valores)), str(sum(x < 10000 for x in valores)),
                      str(sum(r[sw] > r["banco"] for r in filas))))
    pg.tabla(281, [112,76,78,69,78,92], ["Modo", "Práctica¹", "Mediana", "Llegó a 23k", "Bajo 10k", "Superó banco²"],
             tabla, acento=(0,), paso=24)
    pg.p(M, 391, "¹ Práctica multimercado original completa del curso.  ² Comprar y mantener. "
         "Las tres columnas de la derecha cuentan rondas entre las 35 históricas.", size=9.1, leading=13, color=MUTED)

    metas = sum(r["mejor_final"] >= META for r in filas)
    faltan = [r for r in filas if r["mejor_final"] < META]
    insuficiente = sum(not r["cota_un_ciclo_23"] for r in faltan)
    giro_metas = sum(r["giro32r"] >= META for r in filas)
    reintegros = sum(r["mejor_con_reintegro"] >= META for r in faltan)
    pg.subtitulo(451, "Por qué mover el selector no alcanza")
    pg.p(M, 465, f"El mejor botón de cada ronda, elegido después de ver el cierre, alcanzó la meta en "
         f"<b>{metas} de {len(filas)}</b>. De las {len(faltan)} restantes, en <b>{insuficiente}</b> "
         "ni la mejor compra seguida de una sola venta habría multiplicado el capital por 2,3, "
         "incluso con ejecución ideal y sin comisión. Esas rondas exigían varias operaciones rentables.")
    pg.p(M, 542, f"Reintegrar todas las comisiones de las órdenes ya ejecutadas habría rescatado "
         f"{reintegros} de esas {len(faltan)}. La alternativa experimental Giro32-R también quedó corta "
         f"en este panel, con {giro_metas} de {len(filas)} sobre la meta y mediana {numero(median(r['giro32r'] for r in filas))}.",
         size=10.3, leading=15)
    pg.nota(609, "La primera sesión con la maestra",
            "En la práctica original, elegir SW3 antes del primer precio y comprobar 36.339 al tick 20.000. "
            f"Para una serie desconocida, SW1 superó comprar y mantener en {tabla[0][-1]} de 35. "
            "Registrar el patrimonio del grupo y la referencia. Si el laboratorio permite guardar la práctica, "
            "capturar desde el reinicio los precios y, si están disponibles, las respuestas de la placa.")
    pg.p(M, 740, "Reproducir los tres modos desde la raíz del proyecto (sustituir N por los ticks observados).",
         size=9.1, leading=13, color=MUTED)
    pg.texto(M, 771, "python tools/verificar_ronda.py captura.csv --ticks N --comparar", size=10.2)
    dibujo.showPage()
    dibujo.save()
    memoria.seek(0)
    return memoria


def main(base, salida):
    if base.resolve() == salida.resolve():
        raise ValueError("Se requieren rutas distintas para el original y el resultado.")
    anterior = PdfReader(base)
    if len(anterior.pages) != 25 or "Dos rondas nuevas de Tesla" not in anterior.pages[-1].extract_text():
        raise ValueError("La base debe ser el informe de 25 páginas que termina con las pruebas de Tesla.")
    filas = cruzar()
    escribir_csv(OUT / "selector_maestra.csv", filas)
    escritor = PdfWriter(clone_from=anterior)
    escritor.append(PdfReader(pagina(filas, len(anterior.pages) + 1)), import_outline=False)
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = salida.with_suffix(".tmp")
    escritor.write(temporal)
    nuevo = PdfReader(temporal)
    assert len(nuevo.pages) == len(anterior.pages) + 1
    for a, b in zip(anterior.pages, nuevo.pages):
        assert a.extract_text() == b.extract_text() and a.get_contents().get_data() == b.get_contents().get_data()
    temporal.replace(salida)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()
    main(args.base, args.salida)
