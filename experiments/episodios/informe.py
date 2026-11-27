"""Anexa los resultados a las 61 páginas previas sin modificar su contenido."""
import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.ancla_cierre.informe import Pagina,M,W,H,WIDTH,TEAL,MUTED,NAVY,LIGHT,INK,PALE,LINE,tinta
OUT=ROOT/'evidence/competition/episodios'
REV=OUT.parent/'movimientos'
NOMBRES={'NFLX':'Netflix','AAPL':'Apple','TSLA':'Tesla','AMD':'AMD','META':'Meta','TODOS':'25 rondas'}
BASE='fcd8188b032ab74009b63ef1a5fdd7b5dec1e5322374abe327e280df54f07692'

def datos(f,folder=OUT):
    with (folder/f).open(encoding='utf-8',newline='') as a:return list(csv.DictReader(a))
def numero(x, dec=0):
    return f'{float(x):,.{dec}f}'.replace(',','@').replace('.',',').replace('@','.')
def sig(x,dec=0):
    return ('+' if float(x)>0 else '−' if float(x)<0 else '')+numero(abs(float(x)),dec)
def tabemp(pg,y,etapa,nombres,labels,pref='',folder=OUT):
    rows=datos(pref+etapa+'_empresas.csv',folder)
    rs=[]
    for k,lab in NOMBRES.items():
        sel=[r for r in rows if r['mercado']==k and r['escala']=='banda25']
        rs.append([lab,*[numero(next(r['media'] for r in sel if r.get('regla',r.get('estrategia'))==nn),2) for nn in nombres]])
    cols=([95,102,102,103,103] if len(nombres)==4 else [121,128,128,128])
    return pg.tabla(y,cols,['Mercado',*labels],rs,(5,),19)
def cab(pg,i,tema,titulo,bajada):
    pg.rect(0,0,W,6,TEAL)
    pg.texto(M,42,'PROYECTO 4  /  TRADER FPGA',9,TEAL,True)
    pg.texto(W-M,42,'26 NOV 2026  /  '+tema,8.8,MUTED,True,'right')
    pg.texto(M,90,titulo,25,NAVY,True)
    pg.p(M,103,bajada,size=11.2,leading=16,color=MUTED)
    pg.rect(M,790,WIDTH,.7,LINE)
    pg.texto(M,809,'UAndes  /  Arquitectura de Computadores',8.5,MUTED)
    pg.texto(W-M,809,'Competencia de tres rondas  /  '+str(i),8.5,MUTED,align='right')
def p(pg,y,s):
    end=pg.p(M,y,s,size=10.5,leading=15)
    assert end<784,(y,end)
    return end
def pie(pg,y,s):
    end=pg.p(M,y,s,size=9.3,leading=13.4,color=MUTED)
    assert end<784,(y,end)
def st(z,n,scale='banda25',cond='todas',pref=''):
    return next(r for r in datos(pref+z+'_ternas.csv') if r['regla']==n and r['escala']==scale and r['filtro']==cond)

def decision(pg,i):
    cab(pg,i,'DECISIÓN','Qué llevaría a la competencia','Ancla en SW1 sigue siendo la opción que elegiría para entregar. El rebalanceo al 50 % dio la mejora más clara en una tanda, pero su ventaja se redujo y cambió de signo al repetir el sorteo.')
    pg.subtitulo(182,'La misma regla de mitad en cuatro sorteos')
    pts=[(z,st(z,'mitad' if z in ('N','O') else 'mitad_previa',pref='' if z in ('N','O') else 'asignacion_')) for z in ('N','O','P','Q')]
    # Escala lineal de dinero, con origen y referencia de avance compartidos para las cuatro barras.
    xleft=M+75; wr=345; lo=-1000; hi=5500
    xx=lambda v:xleft+(v-lo)*wr/(hi-lo)
    for val,lab in ((-1000,'−1.000'),(0,'0'),(3000,'+3.000'),(5000,'+5.000')):
        pg.rect(xx(val),225,.7,126,LINE);pg.texto(xx(val)+9,219,lab,8,MUTED,align='right')
    for j,(z,v) in enumerate(pts):
        y=236+j*30;d=float(v['mediana_pareada'])
        pg.texto(M,y+2,'Tanda '+z,10,INK,True);pg.rect(min(xx(d),xx(0)),y-7,max(1,abs(xx(d)-xx(0))),10,TEAL if d>0 else '#9A542F')
        pg.texto(W-M,y+2,sig(d,1).removesuffix(',0'),10,TEAL if d>0 else '#9A542F',True,'right')
    pie(pg,365,'Diferencia mediana frente a SW1 en la suma de tres patrimonios. Cada tanda tiene 25 ventanas y 2.300 combinaciones posibles. N y P cubren la primera época. O y Q cubren la segunda.')
    pg.subtitulo(442,'Qué ocurrió al repetir la medición')
    p(pg,457,'La mitad ganó el 91,7 % y el 62,4 % de las ternas en N y O. En P y Q ganó el 61,4 % y el 47,4 %. La regla fijada en desarrollo para ajustar la posición según la tendencia obtuvo +1.454 en P y −1.998 en Q. Los rivales del curso no entran en estos porcentajes.')
    pg.nota(555,'Criterio de competición','En ambas tandas se exigió una ventaja mediana de al menos 3.000 por terna, una victoria en al menos el 60 % de las ternas y un cuartil inferior del puntaje igual o mayor al de SW1. También se midió qué pasaba al cambiar la escala y al retirar el mejor caso.')
    pie(pg,702,'Referencia física comunicada por Ignacio en Apple, julio de 2022. SW1 cerró en 11.275 y el primer lugar en 15.610. Los resultados de esta ampliación proceden de software, salvo las observaciones de laboratorio identificadas expresamente.')

def extern(pg,i):
    cab(pg,i,'REVISIONES','Qué aportaron las tres revisiones','Grok, Gemini y Claude recibieron el mismo encargo. Reprodujimos las reglas que propusieron. Cada empresa aporta cinco intervalos de 52 sesiones y 20.000 ticks a cada media.')
    pg.subtitulo(173,'L   ·   enero de 2022 a febrero de 2024')
    tabemp(pg,187,'L',['SW1','Claude','Gemini','Grok'],['SW1','Claude','Gemini','Grok'],'ia_',REV)
    pg.subtitulo(369,'M   ·   desde febrero de 2024')
    tabemp(pg,383,'M',['SW1','Claude','Gemini','Grok'],['SW1','Claude','Gemini','Grok'],'ia_',REV)
    p(pg,553,'En las ternas, Claude obtuvo +24 en L y +104 en M. Gemini consiguió +48 y +141,5. Grok perdió 2.238,5 y 895,5. La venta parcial de Grok elevó las comisiones medias por ronda a 650 y 542,8, frente a 119,4 y 67,6 de SW1. En ninguno de los tres casos se alcanzó la mejora fijada.')
    pg.nota(649,'Cómo resolvimos diferencias del pseudocódigo','Para Claude se midió primero el cambio de tamaño y se comprobó por separado su precio de compra pesimista. Para Gemini se conservaron la referencia y el modo profundo de SW1, con el bloqueo de compras al tocar 1. También se midieron el tamaño solo y una lectura alternativa del pseudocódigo. Ninguna cambió la decisión.')

def entradas(pg,i):
    cab(pg,i,'INVENTARIO','Qué sucede al comprar en tramos','Reducir el tamaño de cada orden podía dejar más efectivo para una caída posterior. La prueba distingue la cantidad de una orden de la cantidad de acciones que se acaba acumulando.')
    d=json.loads((OUT/'diagnostico.json').read_text())
    pg.subtitulo(176,'Un ejemplo reproducible con 10.000 de caja')
    c=d['control_100_a_98']; rs=[(t,numero(c[k]['acciones']),numero(c[k]['caja']),numero(c[k]['ordenes']),numero(c[k]['comisiones'])) for k,t in [('SW1','Ancla SW1'),('Claude','Claude'),('una_por_nivel','Una por nivel')]]
    pg.tabla(190,[135,83,100,91,96],['Regla','Acciones','Caja','Órdenes','Comisiones'],rs,(),23)
    p(pg,300,'El precio parte en 100 y permanece nueve ticks en 98. SW1 compra 71 acciones en dos órdenes. Claude llega a las mismas 71 en cuatro. La regla que recuerda cada escalón compra 21 y espera una caída adicional para volver a comprar.')
    pg.subtitulo(395,'Qué tan frecuente fue en los históricos')
    ep=d['episodios']['todas'];assert ep['episodios']==78 and ep['dentro_dos_8']==73
    p(pg,409,'En 36 ventanas de L y M hubo 78 episodios comparables de al menos ocho ticks de compra, con ambas reglas partiendo de la misma caja y sin inventario. La brecha mediana tras la primera ejecución fue de 34,5 acciones. Tras ocho ejecuciones posibles pasó a cero. En 73 episodios la diferencia final fue de dos acciones o menos.')
    pg.subtitulo(514,'Cuánto ganó o perdió cada cambio por terna')
    rr=[]
    for k,lab in [('Claude_repite','Lote repetido'),('una_por_nivel','Un lote por nivel'),('presupuesto_tercios','Capital en tercios')]:
        a,b=st('N',k),st('O',k);rr.append((lab,sig(a['mediana_pareada'],1),numero(a['gana_pct'],1)+' %',sig(b['mediana_pareada'],1),numero(b['gana_pct'],1)+' %'))
    pg.tabla(528,[149,88,89,90,89],['Compra','Dif. N','Gana N','Dif. O','Gana O'],rr,(),22)
    pie(pg,647,'Un lote por nivel fija un objetivo acumulado de 21, 42 o 63 acciones al cruzar las tres profundidades. Capital en tercios asigna un tercio adicional del presupuesto en cada cruce. En banda50 el esquema de tercios cambió la mediana en −680,5 y −703 por terna.')

def primera(pg,i):
    cab(pg,i,'HISTÓRICOS','Saldo medio de las tandas N y O','La media de cada fila de empresa usa cinco ventanas. Las ventanas de cada tanda no comparten sesiones para una misma empresa. Las cifras incluyen las comisiones y el valor final de las acciones.')
    ks=['SW1','una_por_nivel','presupuesto_tercios','mitad'];labels=['SW1','Un lote/nivel','Tercios','Mitad']
    pg.subtitulo(178,'N   ·   enero de 2023 a febrero de 2024')
    tabemp(pg,191,'N',ks,labels)
    pg.subtitulo(371,'O   ·   desde febrero de 2024')
    tabemp(pg,385,'O',ks,labels)
    p(pg,556,'En N, SW1 cerró por debajo de 10.000 en cuatro de las 25 rondas. Las dos reglas que reservan dinero para el siguiente nivel redujeron el recuento a una. En O las tres cerraron bajo 10.000 en cuatro rondas. Los cambios de tamaño redujeron pérdidas en una época y no resolvieron la brecha de puntaje en ambas.')
    pg.nota(654,'Qué hace la regla Mitad','Un libro virtual busca invertir el 50 % y actúa cuando el peso se aparta en más de 6,25 puntos porcentuales. La cuenta real reproduce su objetivo con lotes enteros y la misma tolerancia. El redondeo y el momento de las órdenes pueden separarla de una implementación directa de una sola cuenta.')

def segunda(pg,i):
    cab(pg,i,'CONFIRMACIÓN','Saldo medio de las tandas P y Q','Las reglas se fijaron antes de abrir P y Q. En el desarrollo temprano se estudiaron 108 ventanas deslizantes que comparten sesiones. Las medias que se muestran aquí usan los sorteos posteriores.')
    ks=['SW1','mitad_directa','seguir','contraria'];labels=['SW1','Mitad directa','Tendencia','Contraria']
    pg.subtitulo(178,'P   ·   enero de 2023 a febrero de 2024')
    tabemp(pg,191,'P',ks,labels,'asignacion_')
    pg.subtitulo(371,'Q   ·   desde febrero de 2024')
    tabemp(pg,385,'Q',ks,labels,'asignacion_')
    p(pg,556,'Tendencia parte con el 50 % y puede pasar a 25 % o 75 % si el desplazamiento de doce cierres de bloque supera la mitad de su recorrido total. Contraria inclina el saldo en el sentido opuesto. Cada bloque contiene 128 precios recibidos. La formación eligió Tendencia.')
    pg.nota(649,'Por qué la media de SW1 subió a 29.165,88 en Q','Una sola ventana de AMD convirtió la caída a un precio de 1 y SW1 terminó en 461.591. Al quitar esa ventana, la media de los otros 24 casos fue 11.148,17. La mediana de las 25 fue 11.642. El promedio completo se conserva en la tabla.')

def deriva(pg,i):
    cab(pg,i,'ATRIBUCIÓN','Por qué cambió la ventaja','Se comparó el rebalanceo con comprar la mitad del saldo al inicio y conservar las acciones. Luego se volvió a generar el precio en bytes con varios cierres de referencia y niveles iniciales.')
    pg.subtitulo(177,'Qué aportó rebalancear sobre la compra inicial')
    rr=[(r['tanda'],'±25 %' if r['escala']=='banda25' else '±50 %',numero(r['media_mitad'],2),numero(r['media_pasiva'],2),sig(r['mediana_dif_rebalanceo_terna'])) for r in datos('efecto_resumen.csv')]
    pg.tabla(193,[60,79,116,117,133],['Tanda','Banda','Mitad activa','Mitad pasiva','Dif. por terna'],rr,(),22)
    pie(pg,327,'Las medias son por ronda. La última columna es la mediana de la diferencia de las sumas de tres rondas. Los dos cálculos resumen distribuciones distintas.')
    pg.subtitulo(404,'Dos sorteos con casi las mismas sesiones')
    s=next(v for v in datos('fechas_referencia_resumen.csv') if v['resumen']=='mediana_terna')
    p(pg,420,'N y P compartieron 1.295 de 1.300 sesiones contadas por empresa. Al emparejar los cinco bloques cronológicos de cada acción, 15 de 25 comenzaron el mismo día. La ventaja mediana de Mitad bajó de '+numero(s['NN'])+' a '+numero(s['PP'],1)+' por terna.')
    p(pg,492,'En simulación se intercambiaron entre N y P la trayectoria y el cierre usado para convertir dólares a bytes. Al promediar los dos órdenes de sustitución, '+numero(abs(float(s['efecto_referencia'])),2)+' de la caída correspondieron al cambio de referencia y '+numero(abs(float(s['efecto_fechas'])),2)+' al cambio del tramo. Se trata de una atribución del simulador.')
    pg.nota(596,'Sensibilidad al precio inicial y a la conversión','Se repitieron las 50 ventanas de P y Q partiendo en 112, 165 y 212, con dos pendientes fijas y una escala proporcional al primer precio. La regla de tendencia pasó los tres criterios en 1 de 18 combinaciones de tanda y conversión. Mitad directa también pasó en 1 de 18. Son distintas representaciones de los mismos precios en dólares.')
    pie(pg,733,'La media del 50 % pasivo y el resultado de intercambiar el cierre de referencia son controles diagnósticos. La FPGA solo recibe los bytes del mercado.')

def otras(pg,i):
    cab(pg,i,'ENSAYO PREVIO','Rendimiento de las señales aprendidas','Esta página incorpora la tanda de anoche pendiente de documentar. El árbol aprendió en el período de diseño cuándo tomar o soltar una posición a partir de oportunidades amplias.')
    rr=[]
    for em,lab in NOMBRES.items():
        ss=[]
        for z in ('J','K'):
            vs=datos(z+'_empresas.csv',REV)
            for k in ('SW1','parada'):
                ss.append(numero(next(r['media'] for r in vs if r['escala']=='banda25' and r['mercado']==em and r['estrategia']==k),2))
        rr.append([lab,*ss])
    pg.subtitulo(176,'Media por empresa en los dos paneles anteriores')
    pg.tabla(192,[95,102,102,103,103],['Mercado','SW1 J','Árbol J','SW1 K','Árbol K'],rr,(5,),21)
    p(pg,369,'En J el árbol ganó 3.713 de mediana por terna frente a SW1. En K perdió 33. Cuatro ventanas de K tocaron el precio 1. El árbol promedió 10.125 en las otras 21. Las reglas para conservar una posición tras la venta de Ancla y para seguir tres escalas de rebote ganaron 4.170 y 3.514 en J, pero perdieron 899 y 7.869,5 en K.')
    pg.subtitulo(489,'Una política que busca pequeños movimientos')
    p(pg,504,'En la prueba de la mañana el objetivo era comprar en el siguiente precio y vender después de 8, 32 o 128 ticks. Se descontaron las dos comisiones y se excluyeron los extremos artificiales al formar la señal. Cada empresa quedó fuera al estimar su resultado en desarrollo.')
    pg.nota(607,'Qué ocurrió en N y O','Los filtros elegidos no emitieron compras independientes en la banda principal de ninguna de las 50 ventanas. La política sola terminó en 10.000 en todas. Al aplicarla como complemento a la reserva de SW1 dejó sus dos medias y sus carteras finales iguales a las del control.')
    pie(pg,737,'Las etiquetas retrospectivas del árbol se utilizaron solo para aprender en el período de diseño. Las cotizaciones futuras permanecen fuera de las decisiones operativas.')

def apple(pg,i):
    cab(pg,i,'MAESTRA Y CONTABILIDAD','La comparación con Apple','La única ronda física del equipo con resultado documentado fue Apple, julio de 2022. Se usó una reconstrucción histórica ya seleccionada en el estudio anterior por el estado visible del día 50.')
    regs=datos('apple_reconstruida.csv')
    rr=[('Equipo en la maestra','9.772','11.275','—'),('Ganador en la maestra','—','15.610','—')]
    for k,label in [('SW1','SW1 simulada'),('presupuesto_tercios','Capital en tercios'),('mitad_previa','Mitad'),('seguir','Tendencia'),('contraria','Contraria')]:
        vs=[v for v in regs if v['regla']==k];q=next(r for r in vs if r['seleccion_previa']=='1')
        vals=[int(v['final']) for v in vs]
        rr.append((label,numero(q['parcial']),numero(q['final']),numero(min(vals))+' a '+numero(max(vals))))
    pg.subtitulo(175,'Mismo corte y mismo cierre para las alternativas')
    pg.tabla(190,[153,97,95,160],['Caso','Día 50','Cierre','Seis reconstrucciones'],rr,(0,2),22)
    p(pg,393,'Seis reconstrucciones empataron al comparar el día 50. En la seleccionada, SW1 quedó 262 por encima de la foto y 254 por encima del cierre informado. Los saldos simulados de las otras versiones dependen del precio reconstruido. Las capturas de Tesla y Meta corresponden a otros equipos.')
    pg.subtitulo(496,'El porcentaje de la pantalla usa otra referencia')
    p(pg,512,'El líder en la pantalla de Tesla tenía 16.581. Eso equivale a +104,3 % frente a los 8.115 de comprar y mantener y a +65,81 % sobre la caja inicial. En Apple, comprar 89 acciones a 112 con una comisión de 5 y valorarlas al precio visible de 115 reproduce los 10.262 de la pantalla.')
    pg.nota(630,'Comprobación técnica sobre el archivo del curso','Con la práctica multimercado original de 20.000 ticks se cotejaron el byte de respuesta, la caja y las acciones de SW1 contra el emulador de su programa RV32E. Se comprobaron además las cuentas de once políticas de software. La comparación de rendimiento utiliza las ventanas históricas.')

def metodo(pg,i):
    cab(pg,i,'DATOS Y MÉTODO','Evidencia para la siguiente decisión','Cada ronda empieza con 10.000 y sin acciones. La orden se ejecuta al siguiente precio, hasta 63 acciones por orden. El patrimonio final suma caja y acciones al último precio e incluye 5 por cada orden ejecutada.')
    pg.subtitulo(177,'Alcance de las repeticiones')
    ver=json.loads((OUT/'verificacion.json').read_text())
    rr=[]
    for k in ('N','P','O','Q'):
        t=ver['calendario'][k];rr.append((k,'2023 a inicios de 2024' if k in 'NP' else '2024 en adelante',numero(t['sesiones']),numero(t['comunes_con_anteriores'])))
    pg.tabla(192,[64,172,125,144],['Tanda','Época','Sesiones-empresa','Vistas en G–M¹'],rr,(),22)
    pie(pg,321,'¹ Comparación con la unión de D, G, H, J, K, L y M. D termina el 18 de enero de 2023. Ninguna sesión de D reaparece en N, O, P o Q. O y Q comparten 829 de 1.300 sesiones-empresa. Las 2.300 ternas por tanda reutilizan las mismas 25 rondas.')
    pg.subtitulo(432,'Una hipótesis publicada también se pudo contrastar')
    p(pg,449,'Gao, Han, Li y Zhou describieron en ETF una relación entre la primera y la última media hora bursátil. En nuestros cinco activos, la correlación de rendimientos en dólares fue −0,017 en 1.240 sesiones-empresa de P y +0,028 en 1.200 de Q. Operar el último tramo con la apertura estimada a partir de los precios redujo la mediana por terna en 1.132,5 y 1.854. Incluso el control con horario observado perdió en ambas.')
    pie(pg,557,'<link href="https://doi.org/10.1016/j.jfineco.2018.05.009" color="#126E67">Gao et al., Market intraday momentum, Journal of Financial Economics (2018).</link> La mezcla de asignaciones se inspira en <link href="https://www-isl.stanford.edu/people/cover/papers/universal_portfolios.pdf" color="#126E67">Cover, Universal Portfolios</link>. Los resultados numéricos del juego se calcularon con el coste fijo del curso.')
    pg.nota(646,'Reproducción','En el repositorio, experiments/episodios/README.md identifica los comandos, los sorteos y las huellas. evidence/competition/episodios contiene los resultados por ventana, por empresa y por terna. Se contrastaron tres millones de pasos de N/O/P/Q con la contabilidad independiente y se verificó que recortar la serie reproduce las órdenes de su prefijo.')

def exposicion_apple(pg,i):
    cab(pg,i,'DIAGNÓSTICO DE APPLE','Cuándo estuvo invertida Ancla','Se reconstruyó la posición de SW1 entre cada par de precios de Apple. Así se puede seguir el dinero desde los 10.000 iniciales hasta la remontada que vieron en la maestra.')
    muestras = datos('apple_tramos_ancla.csv')
    seleccion = [r for r in muestras if r['caso']=='1']
    tramos = ['Inicio a máximo','Máximo a foto del día 50','Foto del día 50 a cierre']
    filas = [(lab, r['precio_inicial']+' a '+r['precio_final'], numero(r['pct_patrimonio_medio_invertido'],1)+' %',
              numero(r['comisiones']),sig(r['resultado_neto'])) for lab,r in zip(tramos,seleccion)]
    pg.subtitulo(171,'Reconstrucción seleccionada de julio de 2022')
    pg.tabla(186,[146,73,105,76,105],['Tramo','Precio','Capital invertido¹','Comisiones','Ganancia neta'],filas,(),25)
    pie(pg,307,'¹ Promedio de la fracción del patrimonio en acciones en cada paso. Los precios están expresados en unidades del juego. El máximo se identifica después de la ronda.')
    p(pg,376,'Durante la subida de 112 a 251, Ancla pasó el 93,3 % de los pasos sin acciones. Al llegar al máximo tenía 11.224. En el descenso hasta la foto perdió 1.190 y quedó en 10.034. Desde la foto hasta el cierre recuperó 1.495 y terminó en 11.529.')
    pg.subtitulo(463,'Cuánto costaron las órdenes')
    p(pg,478,'Las seis reconstrucciones cobraron 90 por las 18 órdenes ejecutadas de SW1. Devolver cada comisión y conservar las operaciones eleva el cierre simulado seleccionado a 11.619. En la placa, los resultados informados fueron 11.275 para el equipo y 15.610 para el ganador.')
    h = [r for r in datos('exposicion_resumen.csv') if r['escala']=='banda25' and r['filtro']=='todas']
    extremos=[int(r['mas_invertido_en_baja']) for r in h if r['medida']=='mayor_tramo']
    bloques=[r['mas_invertido_en_baja'] for r in h if r['medida']=='bloques_390']
    assert extremos==[13,13,13,13]
    pg.nota(607,'Qué se repitió en las otras empresas','En cada tanda, 13 de 25 ventanas tuvieron más capital invertido durante la mayor caída que durante la mayor subida. Al comparar la posición al inicio de bloques fijos de 390 pasos, eso ocurrió en '+', '.join(bloques[:-1])+' y '+bloques[-1]+' de las 25 ventanas, respectivamente. El patrón tan marcado de Apple aparece con menos claridad en el conjunto de los cinco mercados.')

def espino(pg, i):
    cab(pg, i, 'ARQUITECTURA', 'El tiempo que necesita Espino',
        'Se reprodujo Apple con el RTL y el firmware del selector de cuatro modos. En SW1 se envió un precio cada 100 µs y se compararon las órdenes y la cartera en cada uno de los 20.000 ticks.')
    archivos = ROOT / 'evidence/rtl/selector4_display'
    filas = []
    for etiqueta, carpeta in [('Práctica del curso', 'sw1_practica'), ('Apple reconstruida', 'apple_reconstruida_100us')]:
        d = json.loads((archivos / carpeta / 'summary.json').read_text())
        tiempos = datos('timing.csv', archivos / carpeta)
        assert d['clock_hz'] == 25000000 and d['period_ns'] == 100000 and len(tiempos) == d['ticks'] == 20000
        pico = max(int(t['latency_cycles']) for t in tiempos)
        tardias = sum(int(t['latency_cycles']) > 2262 for t in tiempos)
        filas.append((etiqueta, numero(pico), numero(pico/25,2), numero((2262-pico)/25,2), str(tardias)))
    pg.subtitulo(177, 'Tiempo desde la recepción hasta publicar la orden')
    pg.tabla(192, [135,86,89,100,95], ['Serie','Máx. ciclos','Máx. µs','Margen µs','Tardías'], filas, (), 24)
    pie(pg,288,'El banco de pruebas reserva 9,5 µs para la transacción SPI. Con el reloj a 25 MHz quedan 2.262 ciclos enteros entre el fin de una recepción y la siguiente transacción. El margen de la tabla usa ese plazo.')
    pg.subtitulo(382, 'Qué hizo el circuito durante la subida de Apple')
    p(pg,398,'En el tick 9.008 el precio alcanzó 251. La cartera tenía 11.224 en caja y cero acciones. Las 20.000 decisiones calculadas coincidieron con el modelo y el circuito cerró en 11.529 tras 18 operaciones. El cierre comunicado en la maestra fue 11.275. La ruta histórica reconstruida es una aproximación a la serie física.')
    pg.subtitulo(520, 'Qué implican los seis horizontes')
    p(pg,536,'Una variante anterior calculó seis señales de tendencia con el mismo procesador. En ocho series de 20.000 ticks la mayor latencia fue de 725 ciclos, equivalentes a 29 µs. El selector completo ocupa 1.240 de las 1.280 celdas lógicas de la placa.')
    pg.nota(650, 'Decisión de arquitectura', 'Espino puede usar los ciclos disponibles para calcular más señales y elegir una sola orden por precio. Un periférico RTL para varias ventanas tendría sentido si una regla gana en históricos y se identifica un cálculo que pone en riesgo el plazo. La maestra ejecuta la decisión al precio siguiente.')

PAGINAS=[decision,extern,entradas,primera,segunda,deriva,otras,apple,metodo,exposicion_apple,espino]

def construir(original,salida):
    assert hashlib.sha256(original.read_bytes()).hexdigest()==BASE
    previo=PdfReader(original)
    assert len(previo.pages)==61
    temporal=io.BytesIO(); c=canvas.Canvas(temporal,pagesize=(W,H),pageCompression=1)
    pg=Pagina(c)
    for i,f in enumerate(PAGINAS,62):
        f(pg,i);c.showPage()
    c.save();anexo=temporal.getvalue();salida.parent.mkdir(parents=True,exist_ok=True)
    (salida.parent/'anexo_revision.pdf').write_bytes(anexo)
    writer=PdfWriter(clone_from=previo);writer.append(PdfReader(io.BytesIO(anexo)),import_outline=False)
    writer.write(salida)
    fin=PdfReader(salida);assert len(fin.pages)==61+len(PAGINAS)
    for a,b in zip(previo.pages,fin.pages):
        assert a.get_contents().get_data()==b.get_contents().get_data() and a.extract_text()==b.extract_text()
    for i,pag in enumerate(fin.pages[61:],62):
        assert 'Competencia de tres rondas' in pag.extract_text() and str(i) in pag.extract_text()
    print(len(fin.pages),hashlib.sha256(salida.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':
    par=argparse.ArgumentParser();par.add_argument('original',type=Path);par.add_argument('salida',type=Path);a=par.parse_args();construir(a.original,a.salida)
