"""Anexa al PDF existente el contraste AMD, sin modificar páginas previas."""
import argparse
import csv
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
import reportlab

ROOT = Path(__file__).resolve().parents[1]
E = ROOT/'evidence/competition/amd_2022_enero'
W, H = 595, 842
L, R = 48, 547
NAVY, TEAL, BODY, MUTED, PALE, SOFT, RULE = (
    '#19334A', '#00756D', '#243B50', '#526C7F', '#EAF4F2', '#F1F4F6', '#CDD9E0')
font_dir = Path(reportlab.__file__).resolve().parent/'fonts'
pdfmetrics.registerFont(TTFont('V', str(font_dir/'Vera.ttf')))
pdfmetrics.registerFont(TTFont('VB', str(font_dir/'VeraBd.ttf')))
pdfmetrics.registerFontFamily('V', normal='V', bold='VB')


def csvrows(name):
    with (E/name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def fmt(value):
    v = float(value)
    decimals = 0 if v.is_integer() else 1
    return f'{v:,.{decimals}f}'.replace(',', '~').replace('.', ',').replace('~', '.')


def build(base, destination):
    orig = PdfReader(base)
    previous = len(orig.pages)
    before = [p.extract_text() for p in orig.pages]
    assert not any('AMD: enero de 2022' in s for s in before), 'El informe AMD ya fue incorporado.'
    rows = csvrows('rondas.csv')
    summary = csvrows('resumen.csv')
    control = {(r['escala'], r['estrategia']): r for r in rows
               if r['tipo'] == 'referencia_3_enero_apertura'}
    lookup = {(r['escala'], r['estrategia']): r for r in summary}
    names = ['Ancla', 'Swing v2', 'Swing v2.1', 'Swing v3', 'Swing v3.1']
    store = BytesIO()
    c = canvas.Canvas(store, pagesize=(W, H))

    def cc(value):
        return colors.HexColor(value)

    def text(x, top, s, size=10, font='V', color=BODY, align='left'):
        c.setFillColor(cc(color)); c.setFont(font, size)
        getattr(c, {'left':'drawString', 'right':'drawRightString'}[align])(x, H-top, str(s))

    def paragraph(top, s, size=9.5, lead=14, color=BODY, x=L, width=499):
        style = ParagraphStyle('body', fontName='V', fontSize=size, leading=lead,
                               textColor=cc(color), alignment=TA_LEFT)
        p = Paragraph(s, style); _, h = p.wrap(width, 1000); p.drawOn(c, x, H-top-h)
        return top+h

    def header(title, subtitle, page_no):
        text(L, 39, 'PROYECTO 4  /  AMD 2022', 8.2, 'VB', TEAL)
        text(R, 39, '24 NOV 2026  ·  COMPARACIÓN', 8, 'V', MUTED, 'right')
        text(L, 82, title, 21, 'VB', NAVY)
        top = paragraph(95, subtitle, 9.4, 13.5, MUTED)
        c.setStrokeColor(cc(RULE)); c.setLineWidth(.65); c.line(L, 44, R, 44)
        text(L, 816, 'Proyecto 4  /  Arquitectura de Computadores', 8, 'V', MUTED)
        text(R, 816, f'AMD {page_no}/2  ·  página {previous+page_no}', 8, 'V', MUTED, 'right')
        return top+15

    def callout(top, message):
        st = ParagraphStyle('call', fontName='V', fontSize=9.2, leading=13.2, textColor=cc(NAVY))
        p = Paragraph(message, st); _, h = p.wrap(475, 1000)
        c.setFillColor(cc(PALE)); c.roundRect(L, H-top-h-20, 499, h+20, 7, fill=1, stroke=0)
        p.drawOn(c, L+12, H-top-h-10)
        return top+h+20

    def table(top, widths, headers, values, height=22, fs=9):
        assert sum(widths) == 499
        xs = [L]
        for width in widths: xs.append(xs[-1]+width)
        c.setFillColor(cc(NAVY)); c.rect(L, H-top-height, 499, height, fill=1, stroke=0)
        for i, row in enumerate([headers]+values):
            y = top+i*height
            if i and i % 2:
                c.setFillColor(cc(SOFT)); c.rect(L, H-y-height, 499, height, fill=1, stroke=0)
            for j, value in enumerate(row):
                font = 'VB' if i == 0 else 'V'; size = fs-.4 if i == 0 else fs
                assert pdfmetrics.stringWidth(str(value), font, size) <= widths[j]-9, (value, widths[j])
                text(xs[j]+5 if j==0 else xs[j+1]-5, y+height*.65, value, size,
                     font, '#ffffff' if i==0 else BODY, 'left' if j==0 else 'right')
        return top+height*(len(values)+1)

    top = header('AMD: enero de 2022', 'Ejemplo reproducido: 20.000 cierres de un minuto y cinco estrategias.', 1)
    top = callout(top, '<b>Tu referencia: Ancla terminó en 10.017.</b> No sabemos el minuto de inicio ni la transformación de la maestra, por lo que este ejemplo no puede identificarse como esa misma ronda.')
    top = paragraph(top+14, 'Ejemplo: del <b>3 de enero a las 09:30</b> al <b>17 de marzo a las 11:19</b> de Nueva York. Son 52 sesiones bursátiles y 20.000 barras; no son 52 días calendario. El precio pasó de USD 146,22 a USD 111,47.', 9.2, 13.4)
    img_top = top+10
    c.drawImage(str(E/'curvas_3ene.png'), L, H-img_top-235, width=499, height=235, preserveAspectRatio=True, anchor='c')
    top = img_top+240
    text(L, top, 'Resultado del mismo recorrido con dos conversiones hipotéticas', 11, 'VB', NAVY)
    values = []
    for name in names:
        a = control[('dolar_redondeado', name)]; b = control[('inicio128_banda50', name)]
        values.append([name, fmt(a['patrimonio']), fmt(a['caida_pct'])+' %',
                       fmt(b['patrimonio']), fmt(b['caida_pct'])+' %'])
    top = table(top+12, [155,95,70,99,80], ['Estrategia','Dólar*','Caída','Banda 50*','Caída'], values, 21.5, 8.8)
    top = paragraph(top+9, '* Ninguna escala está confirmada por la maestra. La banda 50 fija el primer byte en 128. Referencia comprar y mantener: 7.615 y 5.315, respectivamente; no operar: 10.000.', 8.5, 12.2, MUTED)
    assert top < 790, f'Desborde primera página: {top}'
    c.showPage()

    top = header('40 inicios de enero', 'Dos minutos sorteados por sesión, con 20.000 precios; los intervalos se solapan.', 2)
    top = callout(top, '<b>Una advertencia relevante:</b> son 40 inicios sobre el mismo episodio de AMD, no 40 mercados independientes. No permiten calcular la probabilidad de éxito en la competencia.')
    top = paragraph(top+16, 'Cada estrategia comienza con 10.000, cero acciones y sin historial. La orden se ejecuta al precio siguiente y paga comisión 5. El patrimonio incluye las acciones valorizadas al final.', 9.4, 13.5)
    text(L, top+22, 'Resultados según la conversión del precio', 11, 'VB', NAVY)
    values = []
    zero = {name: sum(int(r['ordenes']) == 0 for r in rows
                      if r['tipo'] == 'sorteada' and r['escala'] == 'dolar_redondeado'
                      and r['estrategia'] == name) for name in names}
    for name in names:
        a = lookup[('dolar_redondeado', name)]; b = lookup[('inicio128_banda50', name)]
        values.append([name, fmt(a['mediana']), a['bajo_10000']+'/40',
                       fmt(b['mediana']), b['bajo_10000']+'/40', str(zero[name])+'/40'])
    top = table(top+35, [108,86,76,86,76,67],
        ['Estrategia','Med. dólar','Bajo 10k','Med. b50','Bajo 10k','Sin op.*'], values, 24, 8.3)
    top = paragraph(top+9, '* Sin operaciones con dólar redondeado. Con esa escala, v2/v3 no operaron en 30 de 40 inicios y v2.1/v3.1 no operaron en ninguno: conservar caja no significa que hayan encontrado ganancias.', 8.6, 12.4, MUTED)
    top = paragraph(top+15, 'Ninguna de las cinco alcanzó 23.000 en esos 40 inicios bajo dólar redondeado ni bajo banda 50. Esto señala una debilidad para este episodio histórico y esas conversiones; no demuestra el resultado con la maestra.', 9.4, 13.5)
    top = paragraph(top+15, 'La tercera conversión, <b>banda 25</b>, recortó precios en 24 de 40 inicios; en el ejemplo recortó 3.713 de 20.000. Sus resultados están fuertemente afectados por ese límite y no se usan como criterio de selección.', 9.4, 13.5)
    top = paragraph(top+15, '<b>Verificación:</b> el assembly y la referencia coincidieron en decisión y cartera para las cinco estrategias, en las dos escalas del ejemplo: 10 recorridos de 20.000 ticks en el emulador. No es una prueba física ni RTL en esta serie.', 9.4, 13.5)
    top = paragraph(top+15, '<b>Fuente:</b> <link href="https://huggingface.co/datasets/Garyliuwen/historical-market-data" color="#00756D">Syncster Historical Market Data</link>, barras de un minuto. Control puntual: el cierre de barra del 4 de enero fue USD 144,42, igual al cierre citado por <link href="https://www.sec.gov/Archives/edgar/data/1114446/000111444622000068/tc7037436f_1fwp.htm" color="#00756D">SEC/UBS</link>; el 3 de enero la fuente indica 150,28 y SEC/UBS 150,24. La causa de esa diferencia no está determinada.', 8.7, 12.5, MUTED)
    assert top < 790, f'Desborde segunda página: {top}'
    c.showPage(); c.save(); store.seek(0)

    writer = PdfWriter(clone_from=base)
    writer.append(PdfReader(store), import_outline=False)
    writer.add_outline_item('AMD: enero de 2022 y cinco estrategias', previous)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('wb') as f:
        writer.write(f)
    result = PdfReader(destination)
    assert len(result.pages) == previous+2
    for index, old in enumerate(before):
        assert result.pages[index].extract_text() == old, f'Cambió la página {index+1}'
    assert '10.017' in result.pages[previous].extract_text()
    assert '40 inicios de enero' in result.pages[previous+1].extract_text()
    print(f'PASS: {previous} páginas preservadas; anexadas dos páginas AMD.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', required=True, type=Path)
    parser.add_argument('--salida', required=True, type=Path)
    args = parser.parse_args()
    build(args.base, args.salida)
