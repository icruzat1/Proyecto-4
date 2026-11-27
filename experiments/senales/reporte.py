"""Añade cinco páginas de resultados a la versión vigente del informe acumulativo.
Uso: python reporte.py ENTRADA.pdf SALIDA.pdf. Requiere reportlab y pypdf.
"""
import argparse
import csv
from io import BytesIO
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
import reportlab
from pypdf import PdfReader, PdfWriter

ROOT=Path(__file__).resolve().parents[2]; E=ROOT/'evidence/competition/senales_paralelas'
W,H=595,842; L=48; R=547
NAVY='#19334A'; TEAL='#00756D'; TEXT='#243B50'; MUTED='#526C7F'; PALE='#EAF4F2'; SOFT='#F1F4F6'; RULE='#CDD9E0'
FONT_DIR=Path(reportlab.__file__).resolve().parent/'fonts'
for alias,name in [('V','Vera.ttf'),('VB','VeraBd.ttf')]:
    pdfmetrics.registerFont(TTFont(alias,str(FONT_DIR/name)))
pdfmetrics.registerFontFamily('V',normal='V',bold='VB')


def rows(n):
    with (E/n).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
def fmt(x,d=None):
    x=float(x)
    if d is None:d=0 if x.is_integer() else 1
    return f'{x:,.{d}f}'.replace(',','~').replace('.',',').replace('~','.')
def cc(s):return colors.HexColor(s)


def agregar(base,salida):
    store=BytesIO();c=canvas.Canvas(store,pagesize=(W,H))
    normals=['Ancla','Swing v2','Swing v2.1','Swing v3','Swing v3.1']
    lookup={r['estrategia']:r for r in rows('azar_resumen.csv') if r['grupo']=='40_movil' and r['mercado']=='TOTAL'}
    cen={r['estrategia']:r for r in rows('azar_resumen.csv') if r['grupo']=='40_centrada' and r['mercado']=='TOTAL'}
    pa={(r['base'],r['comparada']):r for r in rows('azar_pareadas.csv') if r['grupo']=='40_movil' and r['mercado']=='TOTAL'}
    prac={r['estrategia']:r for r in rows('rondas.csv') if r['grupo']=='practica'}
    caps={r['estrategia']:r for r in rows('exposicion_resumen.csv') if r['grupo']=='TOTAL'}
    calendario={r['estrategia']:r for r in rows('calendario_resumen.csv') if r['grupo']=='calendario_40' and r['mercado']=='TOTAL'}
    calpares={(r['base'],r['comparada']):r for r in rows('calendario_pareadas.csv') if r['grupo']=='calendario_40' and r['mercado']=='TOTAL'}
    aud=json.loads((E/'auditoria.json').read_text());hw={s:json.loads((E/f'hw_{s}.json').read_text()) for s in ('ancla','giro_sw','selector')}
    orig=PdfReader(str(base));prev=len(orig.pages)
    assert prev>=7 and 'Rondas de 52 días' in orig.pages[6].extract_text(), 'Falta la corrección de alcance de la otra revisión.'
    assert all('Entrar en un minuto al azar' not in x.extract_text() for x in orig.pages), 'Este ensayo ya está incorporado.'
    def txt(x,y,s,size=10,font='V',color=TEXT,align='left'):
        c.setFillColor(cc(color));c.setFont(font,size)
        getattr(c,{'left':'drawString','right':'drawRightString','center':'drawCentredString'}[align])(x,H-y,str(s))
    def par(x,t,s,width=499,size=10,lead=15,color=TEXT):
        st=ParagraphStyle('_',fontName='V',fontSize=size,leading=lead,textColor=cc(color),alignment=TA_LEFT,spaceAfter=0)
        ob=Paragraph(s,st);_,h=ob.wrap(width,1000);ob.drawOn(c,x,H-t-h);return t+h
    def box(x,t,w,h,color=PALE):
        c.setFillColor(cc(color));c.roundRect(x,H-t-h,w,h,7,stroke=0,fill=1)
    def call(t,s):
        o=Paragraph(s,ParagraphStyle('_',fontName='V',fontSize=10,leading=15,textColor=cc(NAVY)))
        _,h=o.wrap(R-L-30,400); box(L,t,R-L,h+23);o.drawOn(c,L+15,H-t-h-11)
        return t+h+23
    def h2(t,s):txt(L,t,s,13,'VB',NAVY);return t+10
    def header(i,title,sub):
        txt(L,39,'PROYECTO 4  /  SEÑALES Y ARQUITECTURA',8.2,'VB',TEAL)
        txt(R,39,'24 NOV 2026  ·  AMPLIACIÓN',8,'V',MUTED,'right')
        txt(L,83,title,22,'VB',NAVY)
        p=par(L,95,sub,size=10,lead=15,color=MUTED)
        c.setStrokeColor(cc(RULE));c.setLineWidth(.65);c.line(L,44,R,44)
        txt(L,816,'Proyecto 4  /  Arquitectura de Computadores',8,'V',MUTED)
        txt(R,816,f'Anexo {i}/5  ·  página {prev+i}',8,'V',MUTED,'right')
        return p+18
    def table(t,widths,headers,body,aligns=None,rh=23,fs=9):
        xs=[L]
        for w in widths:xs.append(xs[-1]+w)
        assert xs[-1]==R
        aligns=aligns or ['left']+['right']*(len(widths)-1)
        c.setFillColor(cc(NAVY));c.rect(L,H-t-rh,R-L,rh,stroke=0,fill=1)
        for idx,row in enumerate([headers]+body):
            y=t+idx*rh
            if idx and idx%2:
                c.setFillColor(cc(SOFT));c.rect(L,H-y-rh,R-L,rh,stroke=0,fill=1)
            for j,val in enumerate(row):
                ha=aligns[j]; x=xs[j]+8 if ha=='left' else xs[j+1]-8 if ha=='right' else (xs[j]+xs[j+1])/2
                font='VB' if not idx else 'V';fz=fs if idx else fs-.5
                assert pdfmetrics.stringWidth(str(val),font,fz)<=widths[j]-11,(val,widths[j])
                txt(x,y+rh*.64,val,fz,font,'#FFFFFF' if not idx else TEXT,ha)
        return t+rh*(1+len(body))
    def footcheck(v):assert v<780, f'Desborde de página: {v}'

    t=header(1,'Entrar en un minuto al azar','Ensayo con históricos fechados, separado de la práctica autorizada y de la competencia.')
    t=call(t,'<b>Mantendría el selector actual y probaría la conexión con Swing v3 en SW3.</b> El filtro no mejoró de forma repetida a las cinco estrategias. Con 52 sesiones, Giro32 tuvo menor caída mediana, pero terminó por debajo de Ancla en 26 de las 40 rondas.')
    t+=19
    for j,(v,label) in enumerate([('40','rondas sorteadas'),('52','sesiones por ronda'),('20.000','precios por ronda')]):
        x=L+j*170;box(x,t,159,57,SOFT);txt(x+12,t+25,v,17,'VB',NAVY);txt(x+12,t+45,label,8.8,'V',MUTED)
    t+=77
    t=par(L,t,'Amazon, Microsoft, Nvidia y PayPal aportaron diez rondas cada una. Se sortearon 24 inicios en 2022-23 y 16 en 2024-junio de 2025. No se repiten sesiones dentro de una misma acción; distintas acciones pueden compartir fechas. El primer precio recibido varió de 18 a 255.')
    t=h2(t+26,'Qué patrimonio quedó al cabo de 52 sesiones')
    body=[]
    for n in [*normals,'Giro32','Brújula','No operar','Banco']:
        r=lookup[n];body.append([n if n!='Banco' else 'Comprar y mantener',fmt(r['mediana']),r['pierde'],
                                  r['meta23'],r['supera_banco'] if n!='Banco' else '—',fmt(r['mediana_caida'],1)+' %'])
    t=table(t,[133,70,75,62,80,79],['Estrategia','Mediana','Bajo 10.000','≥ 23.000','Vence banco','Caída med.'],body,rh=22,fs=8.6)
    t=par(L,t+9,'Cada recuento es sobre 40 rondas. «Caída med.» es la mediana de la peor caída porcentual dentro de cada ronda. El banco compra virtualmente al primer precio; las estrategias ejecutan al siguiente. Las comisiones ya están descontadas.',size=8.5,lead=13,color=MUTED)
    t=par(L,t+17,'Las 52 sesiones se comprueban con fechas reales de estos históricos. El CSV del curso solo contiene ticks y precios: su duración en días no está verificada. En la página siguiente se cortan los mismos recorridos al cumplirse 52 días calendario, sin fijar un número de ticks.')
    footcheck(t);c.showPage()

    t=header(2,'Si la ronda dura 52 días calendario','Comparación de horizontes: misma entrada, mismos precios hasta el corte y una sola cartera por estrategia.')
    t=par(L,t,'Desde el minuto sorteado se avanza 52 días civiles a la misma hora de Nueva York. Si al término la bolsa está cerrada, se valoran las acciones al último precio observado. Estos 40 intervalos tocaron entre 34 y 39 sesiones y tuvieron de 13.080 a 14.820 precios. No se rellena el tiempo en que la bolsa está cerrada.')
    t=h2(t+29,'El plazo cambia el patrimonio')
    body=[]
    for n in [*normals,'Giro32','Brújula','Banco','No operar']:
        y=calendario[n];z=lookup[n]
        body.append([n if n!='Banco' else 'Comprar y mantener',fmt(y['mediana']),fmt(z['mediana']),y['pierde']+'/40',y['meta23']+'/40'])
    t=table(t,[130,91,91,97,90],['Sin filtro','52 días*','52 sesiones*','Bajo 10.000**','≥ 23.000**'],body,rh=23,fs=9)
    t=par(L,t+9,'* Mediana del patrimonio neto. ** Recuentos al cabo de 52 días calendario. Las dos columnas de patrimonio usan exactamente los mismos 40 inicios; no constituyen 80 observaciones independientes.',size=8.5,lead=13,color=MUTED)
    t=h2(t+28,'¿Cambiaría la decisión sobre el filtro?')
    t=par(L,t,'En 52 días calendario, Ancla con el veto ganó 9 comparaciones, empató 26 y perdió 5 frente a Ancla sola. En v2 y v3 el balance fue 3 / 28 / 9; en v2.1 y v3.1, 5 / 28 / 7. En las cinco, la diferencia mediana ronda por ronda volvió a ser cero.')
    t=call(t+18,'<b>Lectura para la competencia:</b> las dos interpretaciones del plazo llevan a la misma decisión de conservar los originales. Los experimentos se hicieron con históricos ajenos a la maestra; no permiten estimar la probabilidad de ganar una ronda oficial.')
    footcheck(t);c.showPage()

    t=header(3,'El filtro frente a cada estrategia','Evidencia para 52 sesiones y para la práctica oficial completa, cuya duración en días no consta.')
    t=par(L,t,'El observador mira el bloque anterior de 32 precios. Lo clasifica como bajista si su rango alcanzó 8 puntos y cayó desde la apertura al cierre al menos la mitad de ese rango. Un rebote exige subir al menos 3 puntos desde el mínimo reciente y subir respecto del tick anterior.')
    t=call(t+16,'<b>Qué cambia:</b> si Ancla o Swing quiere comprar durante esa caída y no hay rebote, espera. Las ventas y la cartera siguen a cargo de la estrategia base. Permitir una compra no la ordena: la base tiene que proponerla.')
    t=h2(t+29,'Resultado de agregar el mismo filtro')
    body=[]
    for n in normals:
        k=n+' + filtro';q=pa[n,k];delta=int(prac[k]['cierre'])-int(prac[n]['cierre'])
        body.append([n,fmt(lookup[n]['mediana']),fmt(lookup[k]['mediana']),f"{q['gana']} / {q['empata']} / {q['pierde']}",fmt(delta)])
    t=table(t,[94,90,94,111,110],['Base','Mediana base','Con filtro','Mejor / = / peor','Cambio práctica*'],body,rh=25,fs=9)
    t=par(L,t+9,'* Diferencia de patrimonio en la única práctica multimercado completa. Las dos medianas se calculan por separado. La mediana de las 40 diferencias ronda por ronda fue cero en las cinco estrategias.',size=8.5,lead=13,color=MUTED)
    t=h2(t+28,'Qué se repitió y qué cambió')
    t=par(L,t,'En las 16 rondas más recientes, ninguna Swing mejoró al aplicar el filtro: las cuatro empataron su versión base 13 veces y empeoraron 3. Con Ancla hubo 3 mejoras, 12 empates y 1 retroceso. Ninguna cumplió el criterio previo de mejora pareada positiva en ambas épocas sin añadir pérdidas.')
    t=par(L,t+13,'En las 60 ventanas conocidas del proyecto, Ancla con filtro ganó / empató / perdió 19 / 32 / 9; en la reserva previa de 26, cambió a 4 / 11 / 11. Son conjuntos separados del sorteo principal. No se suman como si fueran nuevas rondas de la maestra.')
    t=call(t+18,'<b>¿Anticipa el rebote una subida?</b> En una observación fija por bloque, 32 ticks después de detectar una caída con rebote hubo 48 subidas, 47 bajadas y 14 empates. Es una comprobación posterior; esos precios nunca entraron al algoritmo.')
    footcheck(t);c.showPage()

    t=header(4,'Dos estrategias independientes','El mismo planteamiento también puede generar órdenes sin depender de Ancla ni de Swing.')
    t=h2(t+9,'Giro32: comprar después de una caída que empieza a revertirse')
    t=par(L,t,'Compra un solo lote de hasta 63 acciones cuando aparece un rebote tras un bloque bajista. Vende si hay un retroceso tras un bloque alcista o si el precio cae 16 puntos desde la compra ejecutada. La orden sale para el tick siguiente: ese límite no garantiza un precio de venta.')
    t=h2(t+26,'Brújula: seguir una tendencia en varias escalas')
    t=par(L,t,'Cada 32 precios compara el cierre con el de 64, 256 y 1.024 ticks atrás. Para contar un movimiento exige al menos 3 puntos o la mitad del rango del bloque si es mayor. Compra si dos horizontes suben; vende si dos bajan. Espera 1.056 precios para la primera decisión posible.')
    t=h2(t+28,'¿Menor riesgo por la señal o por el tamaño de la posición?')
    body=[]
    for n in ('Ancla tope 63','Swing v3 tope 63','Giro32','Brújula','Mantener un lote'):
        q=caps[n];body.append([n,fmt(q['mediana']),fmt(q['mediana_caida'],1)+' %',fmt(q['mediana_tiempo_invertido'],1)+' %',q['pierde']+'/40'])
    t=table(t,[138,80,81,104,96],['Máximo 63 acciones','Mediana','Caída med.','Tiempo invertido','Bajo 10.000'],body,rh=24,fs=9)
    t=par(L,t+9,'Control posterior: mismo tope en todas las filas; el tiempo invertido es la mediana del porcentaje de ticks con acciones. «Mantener un lote» compra al segundo precio, paga comisión y conserva el lote. No es la referencia virtual del banco.',size=8.5,lead=13,color=MUTED)
    t=par(L,t+17,'Giro32 tuvo menor caída mediana que Ancla, incluso igualando el tope, pero pasó menos tiempo invertida. Ancla con tope ganó el cara a cara 25/40. Giro32 superó a Ancla sin tope en 14/40 y no llegó a 23.000. Brújula tampoco llegó a esa meta.')
    t=call(t+19,'<b>Interpretación:</b> Giro32 sí ofrece un comportamiento distinto para comparar riesgo. El resultado no demuestra que sus señales predigan mejor el precio. Brújula tuvo más comisiones medianas: 210 por ronda frente a 75 de Giro32.')
    footcheck(t);c.showPage()

    t=header(5,'Del cálculo al circuito','Go Board iCE40 HX1K · Espino a 25 MHz · la maestra física sigue pendiente.')
    t=par(L,t,'Implementamos el observador en Verilog: al completarse un byte SPI, actualiza el rango, la dirección y el giro usando el mismo precio. Espino consulta un bit de veto y publica una única orden. También implementamos Giro32 en 104 instrucciones de assembly para comprobar si realmente hacía falta un bloque adicional.')
    t=h2(t+26,'Qué cabe y qué llegó a tiempo')
    table_hw=[['Selector actual','1.230 / 1.280','13 / 16','434','Imagen de referencia'],
              ['Ancla + filtro P32',fmt(hw['ancla']['sintesis']['celdas'])+' / 1.280','12 / 16','393','Ruteo correcto'],
              ['Selector + P32',fmt(hw['selector']['sintesis']['celdas'])+' / 1.280','13 / 16','—','No cabe'],
              ['Giro32 en Espino',fmt(hw['giro_sw']['sintesis']['celdas'])+' / 1.280','12 / 16','903','Ruteo correcto']]
    t=table(t,[125,91,65,66,152],['Diseño','Celdas','RAM','Ciclos*','Resultado'],table_hw,['left','right','right','right','left'],rh=24,fs=9)
    t=par(L,t+9,'* Peor latencia observada en la práctica; 2.262 ciclos disponibles en el banco rápido. Se comparan algoritmos distintos: estos máximos no miden la aceleración de una misma regla.',size=8.5,lead=13,color=MUTED)
    t=par(L,t+14,'Ancla + P32 coincidió con el modelo durante los 20.000 ticks de práctica. Giro32 coincidió durante 20.000 ticks de práctica (patrimonio 11.209) y otros 20.000 de una ronda sorteada de Amazon (10.643; máximo 901 ciclos). Las tres simulaciones aprobaron los cinco controles. La unidad de señales también coincidió en 25.628 precios, incluidos reinicios y extremos.')
    t=h2(t+26,'Cuánto depende de cómo la maestra codifica el precio')
    t=par(L,t,'La prueba principal usó una escala fija por ronda con referencia de 20 sesiones antes, conocida solo por el generador. Quince de las 40 rondas tocaron 1 o 255; el 11,59 % de los ticks quedó en esos extremos. Entre las 25 que no los tocaron, Ancla tuvo mediana 11.912 y Giro32, 10.936.')
    t=par(L,t+11,f'Si se fuerza a abrir en 128 en las mismas 40 fechas, las medianas cambian a {fmt(cen["Ancla"]["mediana"])} para Ancla y {fmt(cen["Giro32"]["mediana"])} para Giro32. No son 40 ensayos adicionales. Aún se desconoce la conversión de las rondas oficiales.')
    t=call(t+16,'<b>Próximo paso:</b> probar la conexión con Swing v3 en SW3. Capturar los precios de la maestra y reproducirlos con Ancla, las otras Swing y Giro32 desde el mismo reinicio. Así se separa la comunicación SPI del mérito de la estrategia.')
    t=par(L,t+13,f'Fuentes reproducibles: experiments/senales/ y evidence/competition/senales_paralelas/. Las páginas 1 a {prev} conservan íntegro el informe previo y su numeración.',size=8.2,lead=12,color=MUTED)
    footcheck(t);c.showPage();c.save();store.seek(0)
    w=PdfWriter(clone_from=str(base))
    w.append(PdfReader(store),import_outline=False)
    for i,n in enumerate(('Rondas aleatorias de 52 sesiones','52 días calendario','Comparación del filtro','Giro32 y Brújula','Validación en simulación y síntesis')):
        w.add_outline_item(n,prev+i)
    salida.parent.mkdir(parents=True,exist_ok=True)
    with salida.open('wb') as f:w.write(f)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('base',type=Path);args.add_argument('salida',type=Path)
    a=args.parse_args();agregar(a.base,a.salida)
