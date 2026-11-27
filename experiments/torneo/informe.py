"""Anexa el análisis de tres rondas conservando las primeras 54 páginas y sus gráficos."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from statistics import median
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.ancla_cierre.informe import Pagina,M,W,H,WIDTH,TEAL,MUTED,NAVY,LINE,INK,PALE,LIGHT,tinta
from experiments.alternativas_52.informe_tandas import n
OUT=ROOT/'evidence/competition/torneo'
NOMBRES={'SW1':'Ancla SW1','reservasw':'Reserva SW1','amplitud':'Amplitud','arbol':'Árbol','onda':'Onda','seguro':'Seguro',
 'pulso':'Pulso','mantener':'Comprar y mantener','efectivo':'Efectivo','online':'Aprendizaje en ronda','fondo':'Posición de fondo','bandas':'Bandas','caja_protegida':'Caja protegida'}
EMP={'NFLX':'Netflix','AAPL':'Apple','TSLA':'Tesla','AMD':'AMD','META':'Meta'}
def leer(p):
    with (OUT/p).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def jsonf(p):return json.loads((OUT/p).read_text())
def cab(pg,seccion,t,b,nro):
    pg.titulo(seccion,t,b,nro,fecha='26 NOV 2026')
    pg.rect(342,794,213,24,'#FFFFFF')
    pg.texto(W-M,811,'Torneo de tres series  /  '+str(nro),8.5,MUTED,align='right')
def mapa(etapa,archivo,e='banda25',**f):
    return {(v.get('mercado',''),v['nombre']):v for v in leer(etapa+'_'+archivo+'.csv')
            if v['escala']==e and all(v[k]==x for k,x in f.items())}
def xyz(etapa,nombre,sub='todas',escala='banda25'):
    return mapa(etapa,'ternas',escala,base='SW1',subgrupo=sub)['',nombre]
def firmado(x):
    x=float(x);return ('+' if x>0 else '−' if x<0 else '')+n(abs(x),1)
def deltaypor(c):return firmado(c['mediana_pareada']),n(c['porcentaje_gana'],1)+' %'
def capt(pg,top,lines):
    return pg.p(M,top,lines,color=MUTED,size=9.1,leading=13.7)

def decision(pg,i):
    cab(pg,'DECISIÓN','El puntaje de las tres rondas',
        'Cada serie parte con 10.000 y sin acciones. Se registra cada patrimonio final y se suman los tres. La posición entre los 19 equipos determina la nota.',i)
    pg.subtitulo(174,'Mantendría Ancla SW1 como base de competencia')
    pg.p(M,188,'El objetivo fue ganar al menos 3.000 de diferencia mediana por terna, vencer a SW1 en el 60 % de las ternas y no empeorar el cuartil inferior en dos tandas nuevas. Ninguna de las siete familias elegidas antes de la prueba cumplió las tres condiciones.')
    pg.subtitulo(277,'Diferencia de las ternas respecto de Ancla')
    rs=[(NOMBRES[k],*deltaypor(xyz('G',k)),*deltaypor(xyz('H',k))) for k in ('arbol','pulso','bandas','onda','online','fondo','seguro','amplitud','caja_protegida')]
    pg.tabla(290,[151,84,91,87,92],['Estrategia','G: mediana','G: gana','H: mediana','H: gana'],rs,(0,),22)
    capt(pg,527,'G y H contienen 25 ventanas cada una. Comparación sobre 2.300 combinaciones sin reemplazo por tanda, evaluando siempre las mismas tres ventanas para ambas estrategias. Las combinaciones comparten datos; el porcentaje describe escenarios simulados, no la probabilidad de ganar a la clase.')
    pg.nota(596,'Qué cambia la decisión','El árbol ganaba en desarrollo y llegó a 12.306 de media en G, pero perdió la mayoría de las ternas y empeoró con claridad en H. Amplitud y Caja protegida mejoraron G y retrocedieron en H. Subir una imagen a partir de cualquiera de esos primeros resultados habría cambiado la estrategia por una evidencia incompleta.')
    capt(pg,719,'Banda principal: 128 + 508 × cambio relativo al cierre anterior, redondeada y limitada a 1–255. La conversión del generador oficial de las series ocultas no se conoce.')

def mercados(pg,i):
    cab(pg,'CINCO MERCADOS','Media por empresa y por tanda',
        'Cada celda por empresa promedia cinco intervalos de 52 sesiones y exactamente 20.000 precios de minuto. El resultado incluye las comisiones y las acciones valoradas al último precio.',i)
    for j,e in enumerate(('G','H')):
        y=175+j*219; dat=mapa(e,'empresas'); tot=mapa(e,'resumen')
        ks=('SW1','arbol','caja_protegida','mantener'); rows=[]
        for em,label in (*EMP.items(),('TODOS','25 rondas')):
            rows.append((label,*[n((tot if em=='TODOS' else dat)[em,k]['media'],2) for k in ks]))
        pg.subtitulo(y,'Tanda '+e+('  ·  enero de 2023 a febrero de 2024' if e=='G' else '  ·  febrero de 2024 en adelante'))
        pg.tabla(y+12,[100,100,92,108,105],['Mercado','Ancla SW1','Árbol','Caja prot.','Mantener'],rows,(5,),21)
    pg.subtitulo(616,'Qué recibió el cuarto de escenarios con menor puntaje')
    pg.p(M,632,'El percentil 25 de los totales de Ancla fue 33.453 en G y 34.700 en H; el del árbol bajó a 31.100 y 25.317. Al exigir tres empresas distintas quedaron 1.250 ternas por tanda y el árbol venció a Ancla en el 48,6 % y el 15,1 %. La conclusión se mantiene.')
    capt(pg,713,'La media del total de tres rondas de Ancla fue 36.776,88 en G y 40.917,84 en H. Las medianas de esos totales fueron 35.051,5 y 38.804. La diferencia mediana entre estrategias siempre se calcula sobre la misma terna.')

def oportunidades(pg,i):
    cab(pg,'DIAGNÓSTICO','Cuándo faltaron las ganancias',
        'Separamos las comisiones, las oportunidades que Ancla dejó pasar y el patrimonio que devolvió antes del cierre. Se usa únicamente la historia de los cinco activos.',i)
    atrib=leer('atribucion_resumen.csv')
    pg.subtitulo(172,'Llegar a 15.610: crear la ganancia o conservarla')
    rows=[]
    for r in atrib:rows.append((r['tanda'],n(r['pico_mediano']),n(r['retroceso_al_cierre_mediano']),r['toco15610']+' de 25',r['cerro15610']+' de 25'))
    pg.tabla(187,[61,108,129,105,102],['Tanda','Pico mediano','Devuelto¹','Lo alcanzó','Cerró ≥ meta'],rows,(),27)
    capt(pg,277,'¹ Mediana de la diferencia entre el máximo patrimonio marcado de cada cartera y su cierre. Los 15.610 son el cierre observado del ganador en Apple, no un umbral oficial del curso.')
    pg.p(M,324,'En 41 de las 50 rondas, SW1 nunca llegó a 15.610. Solo tres de las nueve que sí lo alcanzaron terminaron por debajo. Asegurar el saldo con una venta al final de la ronda ayudaría en esos tres casos; en los otros haría falta cambiar la exposición antes.')
    pg.subtitulo(411,'El costo de operar no explica miles de diferencia')
    pg.p(M,426,'SW1 pagó 47 y 66,4 por ronda en promedio; las medianas fueron 30 y 55. Se repitió toda la simulación sin comisión, permitiendo que cambiaran el saldo, el tamaño y las órdenes. La mejora mediana fue 31 en G y 50 en H.')
    pg.subtitulo(510,'Los mayores cambios se concentran en las aperturas')
    for j,(et,fr,col) in enumerate([('G',416/500,TEAL),('H',425/500,'#45668A')]):
        y=540+j*36; pg.texto(M,y,et,10.4,NAVY,True);pg.rect(M+31,y-10,304,11,LIGHT);pg.rect(M+31,y-10,304*fr,11,col)
        pg.texto(W-M,y,f'{round(fr*500)} de 500 ({n(fr*100,1)} %)',10.4,col,True,'right')
    capt(pg,597,'Veinte mayores cambios absolutos por ventana. Una apertura es el primer cierre de minuto observado en una sesión nueva. El tratamiento de empates de precio mantiene el orden temporal.')
    pg.nota(648,'Una señal que predice el momento, pero no el signo','Un detector que solo recibe precios cubrió 2.138 de 2.550 aperturas usando el 4,74 % de los ticks. Comprar antes de esa ventana con la mitad de la caja libre mejoró la terna mediana en 874,5 en G y la empeoró en 1.146,5 en H. Conocer el momento de un salto no es razón suficiente para operar.')

def fotos(pg,i):
    cab(pg,'EVIDENCIA FÍSICA','Qué muestran las tres fotografías',
        'El panel superior permite comparar formas. Con 33 lecturas aproximadas por captura, se buscaron fechas del mes indicado usando los 17 puntos pares; los 16 impares se dejaron para el contraste.',i)
    z=leer('contraste_fotos_puntos.csv');matches={r['mercado']:r for r in leer('contraste_fotos.csv')}
    for j,em in enumerate(('AAPL','TSLA','META')):
        a=[r for r in z if r['mercado']==em]; y=203+j*93;left=M+84;ww=286
        pg.texto(M,y,EMP[em],11,NAVY,True);pg.texto(W-M,y,'r = '+n(matches[em]['r_control_impares'],3),10,TEAL,True,'right')
        pg.rect(left,y-26,ww,55,LIGHT)
        for col,color in [('foto','#985078'),('historico',TEAL)]:
            c=pg.c;c.setStrokeColor(tinta(color));c.setLineWidth(1.25 if col=='historico' else 1.6)
            c.setDash([3,2] if col=='foto' else [])
            camino=c.beginPath()
            for h,item in enumerate(a):
                x=left+h*ww/32;yy=H-y+float(item[col])*11.3
                if h==0:camino.moveTo(x,yy)
                else:camino.lineTo(x,yy)
            c.drawPath(camino); c.setDash([])
    capt(pg,438,'Trazo discontinuo morado: lectura de la foto. Verde: cierres históricos de minuto. Ambos se centran y escalan para comparar forma. Los puntos vecinos están correlacionados; el reloj, el minuto inicial y la transformación exacta no quedan determinados.')
    pg.subtitulo(509,'Precios iniciales deducidos de «comprar y mantener»')
    pg.tabla(523,[109,115,140,141],['Mercado','Precio visible','Mantener','Inicio compatible'],
          [('Apple','115','10.262','112'),('Tesla','172','8.115','212'),('Meta','181','10.955','165')],(),22)
    pg.p(M,637,'En Apple únicamente, se usaron el mes, la forma del gráfico, el precio inicial, el precio del corte y el saldo del día 50 para elegir una reconstrucción. Dio 10.034 frente a 9.772 en el corte; el cierre no usado para elegir fue 11.529 frente a los 11.275 informados. No se obtuvo una reproducción exacta.')
    capt(pg,724,'El equipo participó en Apple (Fila 5); en Tesla y Meta solo observó. El rango 100–255 está documentado para una práctica de Meta; no se atribuye a todas las rondas.')

def controles(pg,i):
    cab(pg,'MÉTODO','Qué resistió las comprobaciones',
        'Las siete políticas finalistas y una principal se fijaron usando solo las 25 ventanas iniciales de 2022 a enero de 2023. Se conservaron los sorteos y los modelos aunque la evaluación posterior fuera desfavorable.',i)
    pg.subtitulo(174,'Dos escalas, las mismas fechas')
    rows=[]
    for et,es in [('G','banda25'),('H','banda25'),('G','banda50'),('H','banda50'),('G_100','extremos100'),('H_100','extremos100')]:
        r=xyz(et,'arbol',escala=es);s=xyz(et,'caja_protegida',escala=es)
        rows.append((et[0],{'banda25':'±25 %','banda50':'±50 %','extremos100':'100–255¹'}[es],*deltaypor(r),firmado(s['mediana_pareada'])))
    pg.tabla(187,[56,88,113,101,147],['Tanda','Escala','Árbol: dif.','Árbol: gana','Caja prot.: dif.'],rows,(),22)
    capt(pg,360,'¹ Sensibilidad del generador: mapea el mínimo y máximo de toda la ventana a 100–255. Usa el futuro al construir la serie, no para tomar decisiones dentro del trader; se presenta aparte de las dos conversiones causales.')
    pg.subtitulo(433,'Efecto del nivel inicial y de la magnitud de los cambios')
    pg.p(M,447,'Desplazamos las mismas trayectorias para que empezaran en 112, 165 o 212, y aplicamos tres pendientes (±25 %, ±50 % y proporcional al precio). En las 18 combinaciones de tanda, apertura y pendiente, el árbol tuvo diferencia mediana negativa contra SW1. Las 18 reutilizan los mismos históricos.')
    pg.subtitulo(543,'Separar el momento y la dirección del salto')
    pg.p(M,557,'Como ensayo posterior, un segundo árbol se entrenó exclusivamente con retornos ejecutables alrededor de saltos anticipados, excluyendo una empresa a la vez para seleccionar. En G y H la terna mediana quedó 1.068 y 1.848,5 por debajo de SW1. Tras esperar ocho ticks para confirmar la continuación de un salto observado, la diferencia cambió de −1.284 en G a +531 en H. Son ensayos exploratorios, pues los dos paneles ya se conocían.')
    pg.nota(652,'Trazabilidad','Las cotizaciones proceden de cuatro archivos Parquet locales con huellas verificadas y esquema numérico comprobado. Se cotejaron 14.000.000 de pasos de las siete políticas con un contador independiente; precio, comisión, cantidad, cartera y causalidad por prefijos fueron comprobados. Las prácticas oficiales se reservan para la verificación técnica.')

def amplitud(pg,i):
    cab(pg,'OPORTUNIDADES','Cuánto movimiento había disponible',
        'Para distinguir una mala ejecución de una oportunidad inexistente se calculó, después de cada ronda, el mejor movimiento entre una compra y una venta completas de hasta 63 acciones.',i)
    pg.subtitulo(172,'Compra y venta de un solo lote de hasta 63 acciones')
    datos={r['tanda']+r['apartado_de_cada_extremo']:r for r in leer('amplitud_sin_extremos.csv')}
    rows=[]
    for d,label in [(0,'En ambos extremos'),(64,'64 ticks por lado'),(390,'390 ticks por lado'),(780,'780 ticks por lado')]:
        g,h=datos['G'+str(d)],datos['H'+str(d)]
        rows.append((label,n(g['mediana']),g['alcanza_15610']+' de 25',n(h['mediana']),h['alcanza_15610']+' de 25'))
    pg.tabla(190,[143,91,87,96,88],['Referencia','Mediana G','≥15.610 G','Mediana H','≥15.610 H'],rows,(0,),25)
    capt(pg,326,'La primera fila usa los extremos elegidos con toda la historia: no es una estrategia operable. En las demás se compra exactamente el número de ticks indicado después del mínimo de esa referencia y se vende el mismo número antes de su máximo. Cuando se cruzan, se mantiene el efectivo.')
    pg.subtitulo(417,'Qué implica para una competencia de tres series')
    pg.p(M,433,'Con el mejor lote retrospectivo, 16 de 25 rondas por tanda llegaron a 15.610. Con hasta tres compras y tres ventas completas y sin reutilizar el mismo tick, las medianas retrospectivas fueron 22.633 y 21.625. Muestran que en los precios había movimientos amplios, no que pudieran reconocerse por adelantado.')
    pg.p(M,513,'Con 390 ticks de margen a cada lado de los extremos, la mediana de ese lote baja a unos 13.300 en ambas tandas. Un diseño que compre demasiado tarde y cierre demasiado pronto difícilmente alcanzará a los líderes, incluso si acierta la dirección general.')
    pg.nota(609,'La próxima hipótesis debe mover el puntaje completo','El objetivo es participar suficientemente en más de un tramo aprovechable y limitar la pérdida cuando no se confirma. Ni proteger un saldo que nunca se alcanzó ni multiplicar el número de hilos crea esa oportunidad. Cualquier nueva regla tiene que superar el mismo criterio de 3.000 en períodos no usados para construirla.')
    capt(pg,722,'Contexto de investigación: Harris estudia la medición de retornos con precios discretos; Boyarchenko, Larsen y Whelan, los movimientos nocturnos en futuros estadounidenses. Las magnitudes de este anexo proceden de los cinco históricos del proyecto.')
    pg.c.linkURL('https://www.newyorkfed.org/research/staff_reports/sr917',(M,H-765,W-M,H-742),relative=0,thickness=0)

def hardware(pg,i):
    cab(pg,'FPGA','Reiniciar la cuenta entre series',
        'La cartera oficial se reinicia siempre. El RTL de la esclava reinicia el procesador al encender. Si la organización deja la placa alimentada, el programa necesita una frontera de serie para llevar bien su contabilidad.',i)
    hw=jsonf('reinicio20k/hardware.json'); largo=OUT/'reinicio20k/tres_velocidades.json'
    cad=json.loads(largo.read_text()) if largo.exists() else None
    pg.subtitulo(173,'Mismo programa, tres carteras que empiezan en 10.000')
    pg.p(M,188,'Se preparó una imagen independiente de Ancla que emite mantener al terminar el precio 20.000 y vuelve a iniciar su estado. Elimina una orden pendiente y separa las tres carteras sin tocar los pulsadores. Solo corresponde usar este contador si las series tienen exactamente 20.000 precios.')
    rows=[]
    for j,c in enumerate(hw['series']):
        velo=(['10 ms','1 ms','100 µs'][j] if cad else '100 µs')
        ciclos=(cad['cadencias'][j]['ciclos_max'] if cad else c['ciclos_max'])
        rows.append((('Práctica oficial','Tesla histórica','Meta histórica')[j],velo,n(c['ticks']),n(c['patrimonio']),n(ciclos)))
    pg.tabla(283,[137,80,87,101,100],['Serie','Período','Ticks','Patrimonio','Ciclos máx.'],rows,(),25)
    pg.p(M,401,'Tres carteras simuladas: 11.917 + 10.605 + 14.141 = <b>36.663</b>. Es una prueba técnica que incluye la práctica. Su suma no representa un resultado probable de competencia.')
    t='Se ejecutaron tanto 60.000 ticks continuos a 100 µs como las tres cadencias anunciadas en orden. La cartera y las respuestas coincidieron tick a tick entre ambas corridas.' if cad else 'Se ejecutaron 60.000 ticks seguidos a la cadencia más exigente de 100 µs, con la cuenta externa reiniciada dos veces y sin reiniciar eléctricamente la FPGA simulada.'
    pg.p(M,465,t+' El emulador RV32E, el modelo y el RTL coincidieron; el ruteo alcanzó 47,21 MHz sobre un objetivo de 25 MHz. La placa física no se programó.')
    pg.subtitulo(562,'Qué confirmar antes de elegir esa imagen')
    pg.p(M,578,'Si la organización reinicia o vuelve a energizar la esclava antes de cada serie, la versión normal comienza limpia y el contador no añade rendimiento. Si la deja encendida y las longitudes son de 20.000 precios, la imagen evita arrastrar caja, acciones y órdenes. El anuncio no especifica el reinicio eléctrico ni una longitud universal.')
    pg.nota(676,'En VS Code · desde la raíz de proyecto-4','python experiments/torneo/torneo.py H<br/>python experiments/torneo/reinicio_hw.py<br/>python experiments/torneo/tres_velocidades.py')

def construir(base,salida):
    assert sha256(base.read_bytes()).hexdigest()=='b9b2da3f2ceb2f049b0e37260efb86d7cc28ccde85848655da75fb9c40651fc8'
    viejo=PdfReader(base,strict=True);assert len(viejo.pages)==54
    buf=BytesIO();c=canvas.Canvas(buf,pagesize=(W,H),pageCompression=1);pg=Pagina(c)
    for i,fn in enumerate((decision,mercados,oportunidades,fotos,controles,amplitud,hardware),55):fn(pg,i);c.showPage()
    c.save();buf.seek(0)
    w=PdfWriter(clone_from=viejo); w.append(PdfReader(buf),import_outline=False)
    salida.parent.mkdir(parents=True,exist_ok=True);tmp=salida.with_suffix('.tmp');w.write(tmp)
    doc=PdfReader(tmp,strict=True);assert len(doc.pages)==61
    for a,b in zip(viejo.pages,doc.pages):
        assert a.extract_text()==b.extract_text() and a.get_contents().get_data()==b.get_contents().get_data()
    assert all('UAndes' in p.extract_text() for p in doc.pages[54:])
    tmp.replace(salida); print('61 páginas; texto y contenido de las 54 anteriores idénticos.')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('salida',type=Path);p=a.parse_args();construir(p.base,p.salida)
