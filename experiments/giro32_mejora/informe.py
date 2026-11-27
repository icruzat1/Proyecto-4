"""Añade el estudio de Giro32-R sin reconstruir ni borrar las páginas existentes."""
from io import BytesIO
from pathlib import Path
import csv,json,sys
from pypdf import PdfReader,PdfWriter
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'experiments/senales'))
from reporte import fmt, NAVY, TEAL, TEXT, MUTED, PALE, SOFT, RULE, W, H, L, R, cc
E=ROOT/'evidence/competition/giro32_mejora'
def filas(n):
    with (E/n).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def generar(base,salida):
    prev=PdfReader(str(base));npag=len(prev.pages)
    assert npag>=13 and any('Rondas de 20.000 ticks' in p.extract_text() for p in prev.pages)
    assert not any('Giro32: una salida distinta' in p.extract_text() for p in prev.pages)
    su={(r['grupo'],r['mercado'],r['estrategia']):r for r in filas('resumen.csv')}
    pa={(r['grupo'],r['mercado'],r['estrategia']):r for r in filas('pareadas.csv')}
    datos=filas('reserva_fechas.csv'); hw=json.loads((E/'hardware.json').read_text());sint=hw['sintesis']
    s=json.loads((E/'seleccion.json').read_text())
    oo=BytesIO();c=canvas.Canvas(oo,pagesize=(W,H));c.setTitle('Giro32-R · Ajuste y reserva de validación')
    def t(x,y,s,size=10,font='V',color=TEXT,align='left'):
        c.setFillColor(cc(color));c.setFont(font,size);getattr(c,{'left':'drawString','right':'drawRightString'}[align])(x,H-y,str(s))
    def para(y,s,size=10.4,lead=15,x=L,width=R-L,color=TEXT):
        ob=Paragraph(s,ParagraphStyle('body',fontName='V',fontSize=size,leading=lead,textColor=cc(color)))
        _,h=ob.wrap(width,800);ob.drawOn(c,x,H-y-h);return y+h
    def caja(y,s):
        ob=Paragraph(s,ParagraphStyle('clave',fontName='V',fontSize=10.8,leading=16,textColor=cc(NAVY)))
        _,h=ob.wrap(R-L-27,400);c.setFillColor(cc(PALE));c.roundRect(L,H-y-h-24,R-L,h+24,8,fill=1,stroke=0)
        ob.drawOn(c,L+13,H-y-h-12);return y+h+24
    def seccion(y,s):
        t(L,y+11,s,12,'VB',NAVY);return y+22
    def tabla(y,labels,widths,body,fs=9.1,highlight=()):
        assert sum(widths)==R-L
        rh=24; xs=[L]
        for w in widths:xs.append(xs[-1]+w)
        for i,row in enumerate([labels]+list(body)):
            top=y+i*rh
            col=NAVY if i==0 else (PALE if row[0] in highlight else (SOFT if i%2 else '#FFFFFF'))
            c.setFillColor(cc(col));c.rect(L,H-top-rh,R-L,rh,fill=1,stroke=0)
            for j,val in enumerate(row):
                font='VB' if i==0 or row[0] in highlight else 'V'
                size=fs if i else fs-.4;assert pdfmetrics.stringWidth(str(val),font,size)<=widths[j]-10,(val,widths[j])
                t(xs[j]+7 if j==0 else xs[j+1]-7,top+15.6,val,size,font,'#FFFFFF' if not i else TEXT,'left' if j==0 else 'right')
        return y+rh*(len(body)+1)
    def cab(n,tit,sub):
        t(L,39,'ARQUITECTURA DE COMPUTADORES  /  PROYECTO 4',8.2,'VB',TEAL)
        t(R,39,'24 NOV 2026',8.1,'VB',MUTED,'right');t(L,82,tit,22,'VB',NAVY)
        para(97,sub,9.6,14,color=MUTED)
        c.setStrokeColor(cc(RULE));c.line(L,42,R,42);t(L,816,'UAndes · Trader FPGA  /  Ensayo de estrategia',8,'V',MUTED)
        t(R,816,f'Página {npag+n}',8,'V',MUTED,'right');return 130
    def cerrar(y):
        assert y<780,(y,'desborde');c.showPage()
    def st(g,n):return su[(g,'TOTAL',n)]
    def versus(g,n):
        v=pa[g,'TOTAL',n];return '/'.join(v[k] for k in ('R_gana','empata','R_pierde'))
    # 1. Qué cambió, después cómo se eligió y cuánto rindió en la práctica.
    y=cab(1,'Giro32: una salida distinta','Ajuste realizado sin consultar a Ancla ni a Swing. Un lote de 63 acciones en ambas versiones.')
    y=caja(y,'<b>De 11.209 a 14.782 en la práctica: +3.573 de patrimonio.</b> Giro32-R conserva la entrada. El beneficio vino de cambiar cuándo vende, sin aumentar el capital inicial ni el tamaño de las posiciones.')
    y=seccion(y+19,'Las tres decisiones de venta')
    y=para(y,'<b>1. Cortar antes.</b> Envía la venta si el precio cae 12 puntos desde el precio de compra ejecutado; antes esperaba 16.')
    y=para(y+8,'<b>2. Dar espacio al rebote.</b> Solo vende por el retroceso ordinario de un bloque alcista si el precio está al menos 16 puntos sobre la entrada. El Giro original vendía sin exigir ganancia.')
    y=para(y+8,'<b>3. Proteger una subida amplia.</b> Si el precio llega a subir 24 puntos desde la compra, activa una salida al caer 12 desde el máximo posterior a esa compra. La señal se ejecuta al precio siguiente.')
    y=seccion(y+18,'Una ronda del curso · 20.000 ticks')
    ns=['Giro32','Giro32-R','Ancla','Swing v3','Swing v3.1']
    y=tabla(y,['Estrategia','Patrimonio','Órdenes','Comisiones','Caída máx.'],[119,107,83,91,99],
           [[n,fmt(st('practica',n)['mediana']),fmt(st('practica',n)['ordenes_med']),fmt(float(st('practica',n)['ordenes_med'])*5),fmt(st('practica',n)['caida_med_pct'],2)+' %'] for n in ns],highlight=('Giro32-R',))
    y=para(y+10,'Al cierre, Giro32-R tenía 8.608 de caja y 63 acciones valoradas a 98: 14.782 en total. No se añade una venta ficticia. Mantener efectivo dio 10.000; comprar y mantener del banco, 6.497.',9,13,color=MUTED)
    y=seccion(y+16,'Cómo se fijó la candidata')
    y=para(y,f'Se probaron {s["variantes"]} combinaciones de entrada, salida y protección en dos paneles conocidos de 24 y 60 rondas. Solo {s["elegibles"]} pasaron los filtros de mejora, caída, cierres bajo 10.000 y práctica. La mediana de la diferencia frente a Giro original fue +320 y +153, respectivamente. La regla quedó fijada antes de enfrentar a otras estrategias.')
    cerrar(y)
    # 2. Resultados principales.
    y=cab(2,'Qué llevaría a la competencia','31 rondas distintas, con inicio al azar y el mismo camino de precios para cada estrategia.')
    y=caja(y,'<b>Para una sola ronda desconocida, elegiría Ancla (SW1).</b> Giro32-R mejora la práctica, pero Ancla lo superó en 19 de 31 rondas nuevas; Giro ganó 10 y hubo 2 empates. Swing v3 sigue siendo la opción preparada para probar primero la conexión.')
    y=seccion(y+17,'Reserva nueva · desde 10.000 de caja, sin acciones ni historial')
    names=['Giro32-R','Giro32','Ancla','Swing v2','Swing v2.1','Swing v3','Swing v3.1','Banco','No operar']
    def row(n):
        r=st('nueva_movil',n)
        return [n,fmt(r['mediana']),r['bajo_10000'],r['sobre_23000'],r['supera_banco'] if n!='Banco' else '—',fmt(r['caida_med_pct'],1)+' %']
    y=tabla(y,['Estrategia','Mediana','<10.000','≥23.000','Gana a banco','Caída med.'],[94,82,65,71,99,88],[row(n) for n in names],fs=8.8,highlight=('Ancla','Giro32-R'))
    y=para(y+10,'Los tres conteos usan 31 rondas. «Gana a banco» exige superar el patrimonio virtual de comprar y mantener. «Caída med.» es la mediana de la peor caída desde un máximo dentro de cada ronda; difiere de la pérdida al cierre. 23.000 es una meta del proyecto.',8.9,13,color=MUTED)
    y=seccion(y+17,'Cara a cara, sobre los mismos precios')
    y=para(y,'Frente a Giro original, Giro32-R ganó 15 veces, empató 3 y perdió 13; la mediana de las diferencias fue cero y la caída mediana aumentó de 21,5 % a 24,2 %. Frente a Swing v3 ganó 15, empató 3 y perdió 13. Contra Swing v3.1: 13, 3 y 15. Ninguna de las dos versiones de Giro alcanzó 23.000.')
    y=para(y+10,'En las 16 rondas B de cuatro acciones, también excluidas del ajuste pero ya conocidas para las estrategias anteriores, Ancla superó a Giro32-R en 10 de 16; la mediana fue 12.146 frente a 10.362,5. El resultado del curso favorece a Swing, pero es un solo recorrido conocido.')
    cerrar(y)
    # 3. Robustez y coste de llevarlo a la placa.
    y=cab(3,'Qué puede cambiar la elección','Pruebas de sensibilidad, protocolo de precios y verificación de la implementación.')
    y=seccion(y,'Cambiar una condición cada vez')
    def sens(label,g,n):
        return [label,st(g,n)['n'],fmt(st(g,'Giro32-R')['mediana']),fmt(st(g,n)['mediana']),versus(g,n)]
    y=tabla(y,['Condición','Rondas','Giro32-R','Ancla¹','G/E/P²'],[204,67,81,77,70],[
        sens('Principal: inicio variable','nueva_movil','Ancla'),
        sens('Ambas con tope de 63 acciones','nueva_movil','Ancla tope 63'),
        sens('Mismas fechas, primer byte a 128','nueva_centrada','Ancla'),
        sens('Máximo 5 % de ticks en 1 o 255','nueva_movil_borde_max_5pct','Ancla'),
        sens('Reserva B, panel de cuatro mercados','azar_B_movil','Ancla')],fs=8.6)
    y=para(y+9,'¹ En la segunda fila se limita la posición total de Ancla a 63 para igualar la exposición máxima de Giro. ² Victorias / empates / derrotas de Giro32-R. Las tres variantes de las 31 fechas son controles de sensibilidad, no rondas adicionales.',8.7,12.8,color=MUTED)
    y=seccion(y+16,'Dónde está la incertidumbre')
    y=para(y,'Se sortearon minutos con 20.000 observaciones consecutivas cubriendo 52 sesiones: 12 AMD, 12 META, 2 MSFT, 2 NVDA, 2 PYPL y 1 AMZN. Sin superponer fechas de un mismo activo dentro de la reserva o con los paneles documentados de Giro. La práctica no tiene fechas: 20.000 ticks no demuestran 52 días calendario.')
    y=para(y+8,'En la escala principal, el conversor usa una cotización de 20 sesiones antes y limita los precios a 1–255; la estrategia no recibe ese historial. En dos rondas el byte quedó en un extremo durante toda la serie. En las 20 rondas con hasta 5 % de precios en los extremos, Giro y Ancla empataron 10–10 en enfrentamientos, sin empates individuales. La distribución oculta de la maestra y la del resto de equipos se desconocen.')
    y=seccion(y+18,'¿Cabe y responde a tiempo?')
    y=para(y,f'La versión de Giro32-R en assembly usa {hw["instrucciones"]} instrucciones. El diseño independiente ocupó {fmt(sint["celdas"])}/{fmt(sint["capacidad"])} celdas; alcanzó {fmt(sint["fmax_mhz"],2)} MHz en ruteo para un objetivo de 25 MHz. Tres simulaciones del SoC cotejaron los 20.000 ticks de cada serie: respuesta SPI, próxima orden, caja, acciones y patrimonio.')
    y=para(y+8,'Peor latencia observada: 919 ciclos con plazo de 2.262. La práctica cerró en 14.782 y una ronda variable AMD en 13.151; la serie plana quedó en 10.000 sin operar. No se grabó la placa ni se validó la maestra física.')
    y=caja(y+16,'<b>Uso complementario:</b> registrar en el computador qué habría hecho Giro en la ronda de la maestra es útil. Que a veces compense una pérdida de Ancla no da todavía una señal validada para decidir en vivo qué estrategia debe operar.')
    cerrar(y);c.save();oo.seek(0);w=PdfWriter(clone_from=str(base));w.append(PdfReader(oo),import_outline=False)
    for i,n in enumerate(['Giro32-R: ajuste de salidas','Decisión para la competencia','Sensibilidad y hardware']):w.add_outline_item(n,npag+i)
    salida.parent.mkdir(parents=True,exist_ok=True)
    with salida.open('wb') as f:w.write(f)
if __name__=='__main__':generar(Path(sys.argv[1]),Path(sys.argv[2]))
