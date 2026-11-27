#!/usr/bin/env python3
"""Anexa la revisión del 27 de noviembre al PDF acumulativo de 72 páginas."""
import argparse
import csv
import os
import statistics
import tempfile
import textwrap
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'p4-matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

NAVY, TEAL, INK = '#142E43', '#126E67', '#1C3242'
MUTED, LINE, LIGHT, PALE = '#4B6370', '#CCD9DB', '#F1F5F5', '#E1F1ED'
MARKETS = [('NFLX','Netflix'), ('AAPL','Apple'), ('TSLA','Tesla'), ('AMD','AMD'), ('META','Meta')]
W, H, M = 595, 842, 45

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def number(value, decimals=0):
    return f'{value:,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')

def panel():
    rows = read_csv(ROOT/'evidence/competition/ancla_maestra/rondas_cinco.csv')
    rows = [r for r in rows if r['escala']=='banda25' and r['inicio'] >= '2022-01-01']
    by_market, pairs = {}, {}
    for code, _ in MARKETS:
        sub = [r for r in rows if r['regla']=='SW1' and r['mercado']==code]
        by_market[code] = (
            len(sub),
            statistics.median(int(r['patrimonio']) for r in sub),
            statistics.median(int(r['comprar_mantener']) for r in sub),
        )
    for r in rows:
        if r['regla'] in ('SW1', 'inicio25'):
            pairs.setdefault((r['mercado'], r['clave']), {})[r['regla']] = int(r['patrimonio'])
    matched = [p for p in pairs.values() if set(p)=={'SW1','inicio25'}]
    counts = (sum(p['inicio25']>p['SW1'] for p in matched),
              sum(p['inicio25']==p['SW1'] for p in matched),
              sum(p['inicio25']<p['SW1'] for p in matched))
    if [by_market[c][0] for c,_ in MARKETS] != [13,16,4,19,17] or counts != (15,4,50):
        raise ValueError('El panel cambió: revisar los datos antes de generar el anexo.')
    return by_market, counts

def official():
    rows = [r for r in read_csv(ROOT/'evidence/competition/escalera/oficial_rondas.csv')
            if r['nombre']=='SW1' and r['escala']=='banda25']
    by_market = {}
    for code, _ in MARKETS:
        sub=[r for r in rows if r['mercado']==code]
        if len(sub)!=5: raise ValueError('La tanda debe tener cinco ventanas por empresa.')
        by_market[code]=(statistics.mean(int(r['patrimonio']) for r in sub),
                         statistics.mean(int(r['comprar_mantener']) for r in sub))
    values=[int(r['patrimonio']) for r in rows]
    hold=[int(r['comprar_mantener']) for r in rows]
    result=dict(mean=statistics.mean(values), hold=statistics.mean(hold),
                med=statistics.median(values), hold_med=statistics.median(hold),
                better=sum(x>y for x,y in zip(values,hold)),
                below=sum(x<10000 for x in values), goal=sum(x>=23000 for x in values))
    if len(rows)!=25 or (result['better'],result['below'],result['goal'])!=(13,5,2):
        raise ValueError('La tanda de 25 cambió: revisar resultados.')
    return by_market,result

def page():
    fig=plt.figure(figsize=(W/72,H/72))
    ax=fig.add_axes([0,0,1,1]); ax.set_xlim(0,W); ax.set_ylim(H,0); ax.axis('off')
    return fig,ax

def box(ax,x,y,w,h,color):
    ax.add_patch(Rectangle((x,y),w,h,facecolor=color,edgecolor='none'))

def text(ax,x,y,s,size=10,color=INK,bold=False,align='left'):
    ax.text(x,y,str(s),fontsize=size,color=color,fontweight='bold' if bold else 'normal',
            ha=align,va='top',family='DejaVu Sans')

def paragraph(ax,x,y,s,width=91,size=10.2,leading=15,color=INK):
    lines=[]
    for p in s.split('\n'):
        lines.extend(textwrap.wrap(p,width=width,break_long_words=False,break_on_hyphens=False) or [''])
    for line in lines:
        text(ax,x,y,line,size,color);y+=leading
    return y

def heading(ax,section,title,subtitle,page_number):
    box(ax,0,0,W,5,TEAL)
    text(ax,M,33,'PROYECTO 4  /  TRADER FPGA',9,TEAL,True)
    text(ax,W-M,33,'27 NOV 2026  /  '+section,8.3,MUTED,True,'right')
    text(ax,M,70,title,24,NAVY,True)
    paragraph(ax,M,108,subtitle,width=86,size=10.7,leading=15,color=MUTED)
    box(ax,M,792,505,.8,LINE)
    text(ax,M,804,'UAndes  /  Arquitectura de Computadores',8,MUTED)
    text(ax,W-M,804,'Revisión de estrategia  /  '+str(page_number),8,MUTED,align='right')

def table(ax,top,widths,headers,rows,row_h=25):
    if sum(widths)!=505: raise ValueError('Ancho incorrecto de la tabla.')
    box(ax,M,top,505,26,NAVY)
    x=M
    for i,(w,h) in enumerate(zip(widths,headers)):
        text(ax,x+8 if i==0 else x+w-8,top+7,h,8.2,'#FFFFFF',True,
             'left' if i==0 else 'right')
        x+=w
    y=top+26
    for i,row in enumerate(rows):
        if i%2==0:box(ax,M,y,505,row_h,LIGHT)
        x=M
        for j,(w,val) in enumerate(zip(widths,row)):
            text(ax,x+8 if j==0 else x+w-8,y+7,val,9.4,INK,False,
                 'left' if j==0 else 'right')
            x+=w
        y+=row_h
    box(ax,M,y,505,.7,LINE)
    return y

def make_annex(dest):
    by_market,counts=panel()
    official_market,summary=official()
    with PdfPages(dest,metadata={'Title':'Revisión externa del Proyecto 4'}) as pdf:
        fig,ax=page()
        heading(ax,'REVISIÓN EXTERNA','Ancla bajo otra mirada',
                'Contraste de las observaciones de Grok con el firmware, el período autorizado y los registros del proyecto.',73)
        box(ax,M,155,505,77,PALE);box(ax,M,155,4,77,TEAL)
        text(ax,M+15,168,'Hallazgo confirmado',10.4,TEAL,True)
        paragraph(ax,M+15,189,'La guía anterior describía la reversión 64/8/16. El modo SW1 del selector usa Ancla; las comparaciones de hardware de esa etapa se conservan como antecedentes.',width=79,size=9.7,leading=14)
        text(ax,M,256,'El período de evaluación importa',15,NAVY,True)
        paragraph(ax,M,281,'De las 127 ventanas citadas, 58 comienzan antes de 2022. Se muestran las 69 restantes, con las mismas series y la escala hipotética de banda ±25 %.')
        rows=[]
        for code,label in MARKETS:
            n,a,h=by_market[code]
            decimals=1 if a%1 else 0
            rows.append((label,str(n),number(a,decimals),number(h,1 if h%1 else 0)))
        table(ax,327,[135,80,145,145],['Empresa','Ventanas','Ancla SW1','Mantener'],rows,25)
        paragraph(ax,M,494,'Medianas separadas, no victorias por ronda. La muestra es exploratoria y desigual: Tesla aporta cuatro ventanas. La escala real de la maestra no está identificada.',width=91,size=9.4,leading=13,color=MUTED)
        text(ax,M,548,'Más exposición: hipótesis, no garantía',14.5,NAVY,True)
        paragraph(ax,M,574,'La variante con compra inicial de hasta 25 % de la caja cerró mejor en 15 ventanas, igual en 4 y peor en 50 frente a SW1. Se formuló tras observar Netflix y se midió en fechas ya conocidas.')
        box(ax,M,655,505,82,LIGHT);box(ax,M,655,4,82,TEAL)
        text(ax,M+15,667,'La señal no es una distancia fija',10.1,TEAL,True)
        paragraph(ax,M+15,687,'d = 2 × (precio − ancla) + limitar(ancla − apertura, −24, 24). Compra normal si d ≤ −4; venta si d ≥ 32. Si apertura y ancla valen 100, un precio de 98 da d = −4.',width=78,size=9.5,leading=14)
        pdf.savefig(fig);plt.close(fig)

        fig,ax=page()
        heading(ax,'EVIDENCIA Y LÍMITES','Qué sabemos de SW1',
                'Las mediciones de simulación, síntesis y programación física se presentan por separado.',74)
        text(ax,M,158,'Selector de cuatro modos',15,NAVY,True)
        paragraph(ax,M,184,'La carga del 25 de noviembre registró VERIFY OK, CDONE alto y lectura idéntica al bitstream. El bloqueo intermitente comunicado al alternar pulsadores sigue sin diagnóstico físico.')
        table(ax,240,[230,140,135],['Medición','Resultado','Condición'],[
            ('Latencia máxima SW1','417 ciclos','20.000 ticks'),
            ('Presupuesto del banco','2.262 ciclos','Período 100 µs'),
            ('Fmax del selector','46,19 MHz','Estimación nextpnr'),
            ('Celdas / BRAM','1.240 / 13','de 1.280 / 16'),
        ],24)
        paragraph(ax,M,380,'La imagen experimental de dos tramos registró 544 ciclos y 47,21 MHz; esos valores no describen SW1. El 27 de noviembre se reconstruyó el selector y coincidió su SHA-256, sin leer ni programar la placa.',width=91,size=9.5,leading=13.5,color=MUTED)
        text(ax,M,448,'Tanda posterior de 25 ventanas',15,NAVY,True)
        paragraph(ax,M,473,'Cinco ventanas por empresa, 52 sesiones y 20.000 ticks por ventana. Las cifras son patrimonios medios simulados con banda ±25 %.')
        rows=[(label,number(official_market[code][0],1),number(official_market[code][1],1)) for code,label in MARKETS]
        table(ax,517,[175,165,165],['Empresa','Ancla SW1','Mantener'],rows,23)
        text(ax,M,674,'Balance de las 25 rondas',11,TEAL,True)
        paragraph(ax,M,695,'SW1 superó a mantener en 13/25, cerró bajo 10.000 en 5/25 y llegó a 23.000 en 2/25. Su media fue 13.991,72 y su mediana 11.407; la media es sensible a valores extremos.',width=91,size=9.6,leading=13.5)
        text(ax,M,762,'Simulaciones del proyecto; no son resultados oficiales de la competencia.',8.4,MUTED)
        pdf.savefig(fig);plt.close(fig)

def append_with_pypdf(base, annex, output):
    from pypdf import PdfReader, PdfWriter
    original=PdfReader(str(base)); addition=PdfReader(str(annex))
    if len(original.pages)!=72 or len(addition.pages)!=2:
        raise ValueError('Se esperan 72 páginas originales y dos de anexo.')
    # Clonar el documento completo conserva marcadores, metadatos y adjuntos.
    writer=PdfWriter(clone_from=original);writer.append(addition)
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, suffix='.pdf', delete=False) as f:
            temp=Path(f.name)
            writer.write(f)
        check=PdfReader(BytesIO(temp.read_bytes()))
        if len(check.pages)!=74:raise ValueError('Número de páginas incorrecto.')
        if dict(original.metadata or {})!=dict(check.metadata or {}):
            raise ValueError('Los metadatos originales cambiaron.')
        if dict(original.attachments)!=dict(check.attachments):
            raise ValueError('Los adjuntos originales cambiaron.')
        if len(original.outline)!=len(check.outline):
            raise ValueError('Los marcadores originales cambiaron.')
        for i,p in enumerate(original.pages):
            q=check.pages[i]
            if (p.extract_text() or '') != (q.extract_text() or ''):
                raise ValueError('El texto de la página original cambió: '+str(i+1))
            if (list(p.mediabox),list(p.cropbox),p.rotation)!=(list(q.mediabox),list(q.cropbox),q.rotation):
                raise ValueError('El formato de la página original cambió: '+str(i+1))
        os.replace(temp,output)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    base=args.base.resolve();output=args.output.resolve()
    if base==output:raise ValueError('La salida debe ser distinta del archivo original.')
    if not base.is_file():raise FileNotFoundError(base)
    try:
        import pypdf  # noqa: F401
    except ImportError as exc:
        raise RuntimeError('Instale pypdf: python -m pip install pypdf') from exc
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='p4-revision-grok-') as tmp:
        annex=Path(tmp)/'anexo.pdf'
        make_annex(annex)
        append_with_pypdf(base,annex,output)
    print('Informe revisado:',output)

if __name__=='__main__':main()
