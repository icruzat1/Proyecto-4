#!/usr/bin/env python3
"""Informe unificado de Proyecto 4: evidencia de Ancla SW1, sin alterar los ensayos."""
import csv
import json
import os
import statistics
import tempfile
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir()) / 'p4-mpl-informe'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build' / 'informes_anteriores' / 'Informe_Proyecto_4_Ancla_historico.pdf'
W, H, M = 595, 842, 52
NAVY, TEAL, INK = '#183248', '#126E67', '#233847'
MUTED, LINE, PALE = '#526775', '#CAD8DA', '#EFF5F4'
FONT = 'DejaVu Sans'


def leer_csv(path):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def fmt(value, decimals=0):
    return f'{value:,.{decimals}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def pagina(numero):
    fig = plt.figure(figsize=(W/72, H/72), facecolor='white')
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, W), ylim=(H, 0)); ax.axis('off')
    if numero > 1:
        ax.text(W-M, 27, 'ARQUITECTURA DE COMPUTADORES', ha='right', va='top',
                fontsize=8.3, color=MUTED, family=FONT)
        ax.plot([M, W-M], [46, 46], color=LINE, lw=.8)
        ax.plot([M, W-M], [792, 792], color=LINE, lw=.8)
        ax.text(M, 803, 'Facultad de Ingeniería y Ciencias Aplicadas  ·  Universidad de los Andes',
                va='top', fontsize=7.4, color=MUTED, family=FONT)
        ax.text(W-M, 803, str(numero), ha='right', va='top', fontsize=8, color=MUTED, family=FONT)
    return fig, ax


def texto(ax, x, y, value, size=10, color=INK, weight='normal', align='left'):
    return ax.text(x, y, str(value), va='top', ha=align, fontsize=size,
                   color=color, weight=weight, family=FONT)


def lineas(ax, value, width, size=10, weight='normal'):
    fig=ax.figure; fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    font=FontProperties(family=FONT, size=size, weight=weight)
    # Renderer widths are pixels; convert the available figure width from points.
    limit=width*fig.dpi/72
    lines=[]
    for paragraph in str(value).split('\n'):
        if not paragraph:
            lines.append('');continue
        line=''
        for word in paragraph.split():
            proposal=(line+' '+word).strip()
            px=renderer.get_text_width_height_descent(proposal,font,ismath=False)[0]
            if line and px>limit:
                lines.append(line);line=word
            else:line=proposal
        lines.append(line)
    return lines


def parrafo(ax, y, value, size=10.1, leading=15.5, color=INK, x=M, width=None):
    width=width if width is not None else W-M-x
    for line in lineas(ax,value,width,size):
        texto(ax,x,y,line,size,color);y+=leading
    return y+7


def titulo(ax, text):
    texto(ax,M,62,text,17,NAVY,'bold')
    return 95


def subtitulo(ax, y, text):
    texto(ax,M,y,text,11.4,TEAL,'bold')
    return y+20


def tabla(ax, y, widths, headers, rows, row_h=25, size=9.1):
    assert sum(widths)==W-2*M
    ax.add_patch(Rectangle((M,y),sum(widths),26,color=NAVY,lw=0))
    x=M
    for i,(width,heading) in enumerate(zip(widths,headers)):
        texto(ax,x+8 if i==0 else x+width-8,y+7,heading,8.2,'white','bold',
              'left' if i==0 else 'right');x+=width
    y+=26
    for i,row in enumerate(rows):
        if i%2==0:ax.add_patch(Rectangle((M,y),sum(widths),row_h,color=PALE,lw=0))
        x=M
        for j,(width,value) in enumerate(zip(widths,row)):
            texto(ax,x+8 if j==0 else x+width-8,y+6,value,size,INK,'normal',
                  'left' if j==0 else 'right');x+=width
        y+=row_h
    ax.plot([M,W-M],[y,y],color=LINE,lw=.7)
    return y+15


def fin(pdf, fig, y=0):
    if y>778:raise ValueError(f'Contenido fuera del área imprimible: y={y:.1f}')
    pdf.savefig(fig);plt.close(fig)


def main():
    s=json.loads((ROOT/'evidence/rtl/selector4_display/sw1_practica/summary.json').read_text())
    hw=json.loads((ROOT/'evidence/synthesis/selector4_display/candidata/resources.json').read_text())
    trace=leer_csv('evidence/rtl/selector4_display/sw1_practica/decisiones.csv')
    hist=leer_csv('evidence/competition/ancla_maestra/rondas_cinco.csv')
    hist=[r for r in hist if r['regla']=='SW1' and r['escala']=='banda25' and r['inicio']>='2022-01-01']
    rondas=leer_csv('evidence/competition/escalera/oficial_rondas.csv')
    rondas=[r for r in rondas if r['nombre']=='SW1' and r['escala']=='banda25']
    markets=[('NFLX','Netflix'),('AAPL','Apple'),('TSLA','Tesla'),('AMD','AMD'),('META','Meta')]
    assert len(trace)==20000 and int(trace[-1]['patrimonio'])==11917
    assert len(hist)==69 and len(rondas)==25 and all(sum(r['mercado']==m for r in rondas)==5 for m,_ in markets)
    assert s['timing']['latency_cycles']['maximum']==417 and hw['logic_cells']==1240
    assert hw['bitstream_sha256']=='b95cec7d826eae2acf6dfda25772f11acb96b78ac0a10ac5276c993cde6a3228'
    vals=[int(r['patrimonio']) for r in rondas]; hold=[int(r['comprar_mantener']) for r in rondas]
    assert (sum(a>b for a,b in zip(vals,hold)),sum(x<10000 for x in vals),sum(x>=23000 for x in vals))==(13,5,2)
    metadata={'Title':'Proyecto 4: Pochoco Trader - Ancla','Author':'Grupo 10 - Arquitectura de Computadores',
              'Subject':'Informe de arquitectura, estrategia y evidencia',
              'CreationDate':datetime(2026,11,27,12,0,tzinfo=timezone.utc)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT,metadata=metadata) as pdf:
        # 1. Portada basada en la estructura académica del Proyecto 3.
        f,a=pagina(1)
        texto(a,W/2,84,'UNIVERSIDAD DE LOS ANDES',14,NAVY,'bold','center')
        texto(a,W/2,111,'Facultad de Ingeniería y Ciencias Aplicadas',10.5,INK,align='center')
        texto(a,W/2,130,'Arquitectura de Computadores 2026-2',10.5,INK,align='center')
        a.plot([120,W-120],[172,172],color=LINE,lw=1)
        texto(a,W/2,224,'Proyecto Nº 4',18,NAVY,'bold','center')
        texto(a,W/2,260,'Pochoco Trader',25,NAVY,'bold','center')
        texto(a,W/2,300,'Diseño e implementación de Ancla',15,TEAL,'bold','center')
        texto(a,W/2,337,'Co-diseño hardware/software sobre Espino Core',10.5,INK,align='center')
        texto(a,W/2,420,'Grupo 10',12,NAVY,'bold','center')
        for i,name in enumerate(('Ignacio Cruzat','Juan Vicente Celedon','Wille Saarempaa')):
            texto(a,W/2,446+19*i,name,10.6,INK,align='center')
        texto(a,W/2,536,'Profesor de cátedra: Jorge Gómez Mir',10.3,INK,align='center')
        texto(a,W/2,568,'Ayudantes',10.2,NAVY,'bold','center')
        for i,name in enumerate(('Fernanda Alejandra Pérez Poblete','Chen Shi Ye','Nicolás Andrés Villegas Castillo')):
            texto(a,W/2,590+17*i,name,9.6,INK,align='center')
        texto(a,W/2,695,'27 de noviembre de 2026',10,MUTED,align='center')
        texto(a,W/2,716,'Informe técnico consolidado',9,MUTED,align='center')
        fin(pdf,f)

        # 2. Índice con páginas del PDF, no los números de anexos históricos.
        f,a=pagina(2);y=titulo(a,'Índice')
        entries=[('1  Introducción y alcance',3),('2  Arquitectura e interfaz de la placa',4),
                 ('3  Protocolo de mercado',5),('4  Estrategia Ancla',6),
                 ('5  Programa assembly y reinicio',7),('6  Síntesis y co-diseño',8),
                 ('7  Verificación de la implementación',9),('8  Resultado en la práctica',10),
                 ('9  Evaluación histórica exploratoria',11),('10  Comparación en 25 ventanas',12),
                 ('11  Detalle por ronda simulada',13),('12  Evidencia física y límites',14),
                 ('13  Conclusiones y trabajo pendiente',15),('Referencias y reproducción',16)]
        for label,num in entries:
            texto(a,M,y,label,10.2,INK);texto(a,W-M,y,str(num),10.2,INK,align='right')
            a.plot([M,W-M],[y+20,y+20],color=LINE,lw=.4);y+=38
        fin(pdf,f,y)

        f,a=pagina(3);y=titulo(a,'1  Introducción y alcance')
        y=subtitulo(a,y,'1.1  Resumen')
        y=parrafo(a,y,'Se implementó un agente de inversión en assembly RV32E sobre el procesador Espino y el SoC Pochoco de la Go Board. El sistema recibe precios por SPI y devuelve una decisión de mantener, comprar o vender. La estrategia de referencia es Ancla, seleccionada en SW1 y predeterminada al iniciar.')
        y=parrafo(a,y,'El agente conserva una copia local de la cartera y una referencia de precio que se actualiza de forma gradual. El objetivo es decidir con información disponible hasta el tick actual. La contabilidad oficial corresponde a la FPGA maestra; la copia local permite calcular la siguiente orden.')
        y=tabla(a,y,[287,204],['Resultado','Evidencia'],[
            ('Patrimonio en práctica de 20.000 precios','11.917 · simulación RTL'),
            ('Órdenes / comisiones','25 / 125 · simulación RTL'),
            ('Latencia máxima observada','417 ciclos · 25 MHz'),
            ('Síntesis de la imagen completa','1.240 / 1.280 celdas')])
        y=subtitulo(a,y,'1.2  Criterios de lectura')
        y=parrafo(a,y,'Se distinguen referencia de software, simulación RTL, síntesis, lectura de la memoria de la placa y observaciones de la maestra. Las cifras históricas usan conversiones de precios hipotéticas y no demuestran la transformación real del laboratorio. Los resultados de este documento no garantizan un patrimonio para series desconocidas.')
        y=parrafo(a,y,'Las fechas de entrega y competencia fueron informadas por el equipo para el 27 de noviembre de 2026. El enunciado original registra una fecha anterior. La lista de integrantes corresponde al informe del Proyecto 3 y a la instrucción del enunciado de mantener los mismos grupos.',size=9.3,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(4);y=titulo(a,'2  Arquitectura e interfaz de la placa')
        y=parrafo(a,y,'La Go Board integra el núcleo Espino, la memoria compartida, los periféricos y un esclavo SPI. El procesador consulta el estado de recepción, lee el precio y escribe la decisión. El diseño conserva a Espino dentro del ciclo de decisión: el circuito no reemplaza al programa de trading.')
        y=subtitulo(a,y,'2.1  Componentes y responsabilidades')
        y=tabla(a,y,[236,255],['Bloque','Función'],[
            ('Espino RV32E','Ejecutar assembly y decidir'),
            ('Memoria de 512 palabras','Instrucciones y datos compartidos'),
            ('Esclavo SPI','Recibir PRICE y transmitir DECISION'),
            ('Periféricos','Pulsadores, LED y displays'),
            ('Power-on reset','Inicializar el diseño al arrancar')])
        y=parrafo(a,y,'El reloj de la implementación es de 25 MHz. Los pines físicos de SPI se fijan en goboard.pcf. La maestra distribuye SCLK, MOSI y CS_n; el grupo devuelve su byte por una línea MISO propia. Los niveles especificados son de 3,3 V con tierra compartida.')
        y=parrafo(a,y,'La imagen verificada corresponde a un selector de cuatro modos. En este informe se documenta exclusivamente Ancla en SW1. La elección se fija cuando llega el primer precio; Ancla es el valor inicial. La confirmación visual de todos los modos permanece pendiente.')
        y=subtitulo(a,y+12,'2.2  Recorrido de la información')
        for x,label in ((M,'Maestra'),(M+160,'Esclavo SPI'),(M+320,'Espino')):
            a.add_patch(Rectangle((x,y),130,48,facecolor=PALE,edgecolor=LINE,lw=.8))
            texto(a,x+65,y+16,label,9.5,NAVY,'bold','center')
        a.annotate('',xy=(M+160,y+24),xytext=(M+130,y+24),arrowprops=dict(arrowstyle='<->',color=TEAL,lw=1.3))
        a.annotate('',xy=(M+320,y+24),xytext=(M+290,y+24),arrowprops=dict(arrowstyle='<->',color=TEAL,lw=1.3))
        y+=60
        y=parrafo(a,y,'Precio por MOSI; decisión por MISO. Espino consulta el periférico SPI, actualiza la cartera interna y publica la siguiente orden.',size=9.2,leading=13.5,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(5);y=titulo(a,'3  Protocolo de mercado')
        y=parrafo(a,y,'Cada transacción SPI modo 0 transporta un precio entero entre 1 y 255, con el bit más significativo primero y SCLK de hasta 1 MHz. En la misma transacción la maestra lee la decisión que estaba disponible al seleccionar el esclavo.')
        y=tabla(a,y,[196,295],['Campo del byte','Interpretación'],[
            ('Bits 7:6 = 00','Mantener'),('Bits 7:6 = 01','Comprar'),
            ('Bits 7:6 = 10','Vender'),('Bits 7:6 = 11','Reservado; mantener'),
            ('Bits 5:0','Cantidad de 0 a 63 acciones')])
        y=subtitulo(a,y,'3.1  Tiempo de ejecución y cartera')
        y=parrafo(a,y,'La orden calculada con el precio del tick n se ejecuta al precio del tick siguiente. Cada ronda simulada comienza con 10.000 de caja y cero acciones; se usan 5 unidades de comisión por orden ejecutada. La compra se limita al efectivo disponible y la venta a las acciones existentes.')
        y=parrafo(a,y,'Patrimonio = caja + acciones × precio actual. La comparación final valoriza las acciones que permanezcan en cartera. No se autoriza deuda ni venta corta. Si la CPU no publica a tiempo, la interfaz puede repetir la decisión anterior; por eso se mide la latencia del recorrido completo.')
        y=parrafo(a,y,'La referencia del banco de práctica compra al primer precio y mantiene hasta el final. Sus supuestos de ejecución deben conservarse al comparar con una estrategia que opera en ticks posteriores.',size=9.4,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(6);y=titulo(a,'4  Estrategia Ancla')
        y=parrafo(a,y,'Ancla guarda el precio de apertura, una referencia lenta y un error acumulado. La referencia comienza con el primer precio. En cada tick se acumula la diferencia entre el precio y la referencia; al alcanzar +128 o -128, la referencia sube o baja una unidad, respectivamente, y se descuenta ese umbral del error.')
        y=subtitulo(a,y,'4.1  Señal ordinaria')
        a.add_patch(Rectangle((M,y),W-2*M,75,color=PALE,lw=0))
        texto(a,M+13,y+10,'ajuste = limitar(ancla - apertura, -24, 24)',10,INK)
        texto(a,M+13,y+29,'d = 2 × (precio - ancla) + ajuste',10,INK)
        texto(a,M+13,y+48,'Compra si d ≤ -4  ·  Venta si d ≥ 32',10,TEAL,'bold')
        y+=91
        y=parrafo(a,y,'La compra ordinaria intenta conservar 3.000 de caja, además de la comisión prevista, y solicita como máximo 63 acciones. La venta ordinaria usa la cantidad disponible hasta el mismo límite. El precio puede cambiar antes de la ejecución.')
        y=parrafo(a,y,'Ejemplo: con apertura y referencia en 100, un precio de 98 produce d = -4 y activa la compra ordinaria. Si la referencia se aleja de la apertura, el ajuste cambia el precio de activación; el umbral no es siempre una distancia fija.')
        y=subtitulo(a,y,'4.2  Acumulación en precios bajos')
        y=parrafo(a,y,'Si el precio es 8 o inferior, la regla especial puede usar la reserva y solicita acumulación si queda efectivo. Una vez activada, espera una recuperación hasta 24 para liquidar la posición en órdenes de hasta 63 acciones. El sistema puede continuar expuesto a pérdidas si el precio no se recupera.')
        fin(pdf,f,y)

        f,a=pagina(7);y=titulo(a,'5  Programa assembly y reinicio')
        y=parrafo(a,y,'El ciclo principal espera NEW_PRICE, lee PRICE, actualiza la cartera interna con la orden pendiente, calcula la siguiente orden, actualiza la referencia y escribe DECISION. El código individual se integra en la imagen combinada con sus datos trasladados a una región reservada.')
        y=tabla(a,y,[175,316],['Registro / dato','Responsabilidad'],[
            ('x1','Base SPI 0x80010000'),('x2 / x3','Caja y acciones internas'),
            ('x13','Orden anterior o próxima decisión'),('x5 / x6','Ancla lenta y apertura'),
            ('x8','Precio actual'),('RAM 1792 / 1816','Error residual y modo de acumulación')])
        y=parrafo(a,y,'El ensamblado usa aritmética entera; las cantidades se acotan con sumas, restas y comparaciones. Para la compra se agrupan hasta ocho acciones por iteración y luego unidades. Las ventas también se calculan por lotes. No se depende de multiplicación o división de hardware.')
        y=subtitulo(a,y,'5.1  Estado entre rondas')
        y=parrafo(a,y,'La inicialización fija caja 10.000, cero acciones y ausencia de orden pendiente. El programa no detecta automáticamente una nueva ronda: reiniciar solo la maestra no restablece su copia local. El SoC usa power-on reset y los pulsadores seleccionan modo; no son un reinicio de cartera.')
        y=parrafo(a,y,'El reinicio físico y su sincronización con la maestra deben acordarse con el profesor. La imagen reside en la flash; la recuperación después de un corte completo de alimentación debe comprobarse en el montaje real.',size=9.3,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(8);y=titulo(a,'6  Síntesis y co-diseño')
        y=parrafo(a,y,'La implementación se sintetizó y enrutó para la Go Board iCE40 HX1K con objetivo de reloj de 25 MHz. Los recursos siguientes corresponden a toda la imagen de cuatro modos, no a una medición aislada de Ancla.')
        y=tabla(a,y,[292,199],['Medición','Imagen completa'],[
            ('Celdas lógicas','1.240 / 1.280'),('LUT4','1.039'),('BRAM','13 / 16'),
            ('Fmax estimada por nextpnr','46,19 MHz'),('Reloj objetivo','25 MHz'),
            ('Tamaño del bitstream','32.220 bytes')])
        y=parrafo(a,y,'La frecuencia máxima es una estimación de implementación, no una medición eléctrica. La utilización de celdas deja poco margen; cualquier cambio en RTL, firmware o parámetros exige volver a sintetizar y revisar capacidad y temporización.')
        y=subtitulo(a,y,'6.1  Alcance de alternativas de hardware')
        y=parrafo(a,y,'Se implementaron y midieron, en una etapa previa, un desplazamiento en la ALU y un periférico de ventana frente a una base de software. Aquellas mediciones corresponden a otro kernel numérico, no a la regla Ancla presentada aquí. Por lo tanto, no demuestran un speedup de Ancla.')
        y=parrafo(a,y,'El enunciado solicita dos alternativas sobre el algoritmo y su comparación mediante Amdahl y roofline. Medir esa comparación para la versión final de Ancla o justificar la diferencia ante el docente sigue siendo un punto pendiente; no se atribuyen resultados históricos a esta imagen.')
        fin(pdf,f,y)

        f,a=pagina(9);y=titulo(a,'7  Verificación de la implementación')
        y=parrafo(a,y,'La referencia de Python y la simulación RTL del selector se compararon tick a tick sobre la práctica multimercado. Se verificaron las decisiones calculadas y ejecutadas y el estado de la cartera. La serie contiene 20.000 precios con un período simulado de 100 µs.')
        y=tabla(a,y,[292,199],['Indicador','SW1 en práctica'],[
            ('Instrucciones activas, promedio / máximo','41,20 / 183'),
            ('Ciclos activos, promedio / máximo','96,70 / 405'),
            ('CPI activo agregado','2,347'),
            ('Latencia de respuesta, promedio / máximo','106,25 / 417 ciclos'),
            ('Latencia máxima observada a 25 MHz','16,68 µs'),
            ('Presupuesto conservador del banco','2.262 ciclos')])
        y=parrafo(a,y,'El máximo es una observación de esta serie, no una cota demostrada para cualquier secuencia. El período nominal de la ronda más rápida es 100 µs; el presupuesto se reduce por la transacción SPI y la sincronización.')
        y=subtitulo(a,y,'7.1  Robustez del protocolo')
        y=parrafo(a,y,'Se probó el esclavo SPI con los precios válidos, diferentes fases de reloj, lecturas simultáneas y tramas incompletas. Se corrigió la detección de un byte espurio después de abortar una trama de siete bits con CS inactivo. La prueba cubrió 271 transferencias completas y casos de frontera.')
        y=parrafo(a,y,'La simulación digital no mide niveles eléctricos, integridad de señal ni comportamiento físico completo con la maestra.',size=9.3,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(10);y=titulo(a,'8  Resultado en la práctica')
        y=parrafo(a,y,'En 20.000 precios, Ancla cerró con patrimonio 11.917, 25 órdenes ejecutadas y comisiones de 125. El descenso máximo desde un máximo fue 8.653 unidades. No operar terminó en 10.000; la referencia del banco de comprar y mantener terminó en 6.497.')
        y=tabla(a,y,[292,199],['Cartera al último precio','Resultado'],[
            ('Caja final','2.999'),('Acciones','91'),('Último precio','98'),
            ('Patrimonio: 2.999 + 91 × 98','11.917')],row_h=23)
        y=parrafo(a,y,'La práctica fue conocida durante el desarrollo y es una comprobación técnica; no estima por sí sola el rendimiento en mercados ocultos.',size=9.5,leading=14,color=MUTED)
        # La gráfica se genera directamente de la traza RTL archivada.
        chart=f.add_axes([.12,.17,.78,.30]); xs=[int(r['tick']) for r in trace]
        equity=[int(r['patrimonio']) for r in trace]; prices=[int(r['precio']) for r in trace]
        chart.plot(xs,equity,color=TEAL,lw=1.1,label='Patrimonio de Ancla')
        chart.axhline(10000,color=MUTED,lw=.8,ls='--',label='Caja inicial')
        chart.set(xlabel='Tick',ylabel='Patrimonio',xlim=(0,19999));chart.grid(alpha=.18)
        chart.tick_params(labelsize=8);chart.xaxis.label.set_size(9);chart.yaxis.label.set_size(9)
        chart.legend(loc='upper right',fontsize=7.5,frameon=False)
        texto(a,M,748,'Fuente: traza RTL de SW1; valores después de comisiones.',8.5,MUTED)
        fin(pdf,f,max(y,765))

        f,a=pagina(11);y=titulo(a,'9  Evaluación histórica exploratoria')
        y=parrafo(a,y,'El estudio anterior reunió 127 ventanas de los cinco mercados. De ellas, 58 comienzan antes de 2022. Al aplicar la fecha mínima solicitada quedan 69 ventanas; su cobertura no es igual por empresa. Se muestra la mediana separada de cada estrategia de referencia, no el número de victorias por ronda.')
        med=[]
        for code,label in markets:
            q=[r for r in hist if r['mercado']==code]
            med.append((label,str(len(q)),fmt(statistics.median(int(r['patrimonio']) for r in q),1 if code=='TSLA' else 0),
                        fmt(statistics.median(int(r['comprar_mantener']) for r in q),1 if code=='TSLA' else 0)))
        y=tabla(a,y,[164,80,123,124],['Empresa','Ventanas','Ancla','Mantener'],med)
        y=parrafo(a,y,'Las cifras utilizan la conversión hipotética banda ±25 %. Las ventanas no tienen la misma cantidad por activo; Tesla aporta cuatro. No se deben interpretar como una medición de la maestra ni como la tanda posterior de cinco ventanas por empresa.')
        y=parrafo(a,y,'El comportamiento depende de la trayectoria y del tiempo que la cartera permanece invertida. Las diferencias entre una simulación y una ronda observada también pueden deberse al minuto de inicio, la escala de precios y la ejecución efectiva; no se dispone de la secuencia completa de la maestra para cerrar esa comparación.')
        fin(pdf,f,y)

        f,a=pagina(12);y=titulo(a,'10  Comparación en 25 ventanas')
        y=parrafo(a,y,'En una tanda posterior se seleccionaron cinco intervalos por empresa, con 52 sesiones y 20.000 precios por intervalo. Se comparan las mismas trayectorias con caja inicial de 10.000 y la escala hipotética banda ±25 %. Los datos son simulaciones de investigación.')
        means=[]
        for code,label in markets:
            q=[r for r in rondas if r['mercado']==code]
            means.append((label,fmt(statistics.mean(int(r['patrimonio']) for r in q),1),
                          fmt(statistics.mean(int(r['comprar_mantener']) for r in q),1)))
        y=tabla(a,y,[205,143,143],['Empresa','Ancla','Mantener'],means)
        y=tabla(a,y,[310,181],['Indicador de las 25 ventanas','Ancla SW1'],[
            ('Patrimonio medio / mediano',fmt(statistics.mean(vals),2)+' / '+fmt(statistics.median(vals))),
            ('Superó a mantener','13 / 25'),('Cerró bajo 10.000','5 / 25'),
            ('Cerró en 23.000 o más','2 / 25')],row_h=24)
        y=parrafo(a,y,'La referencia de mantener promedió '+fmt(statistics.mean(hold),2)+' y tuvo mediana '+fmt(statistics.median(hold))+'. La media es sensible a valores extremos. Esta tanda está documentada en el proyecto; no debe confundirse con los resultados oficiales de la competencia.',size=9.5,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(13);y=titulo(a,'11  Detalle por ronda simulada')
        y=parrafo(a,y,'Patrimonio final de las 25 ventanas de la tanda anterior. Se indica la fecha inicial de cada serie; Ancla y la referencia reciben el mismo recorrido.',size=9.4,leading=14)
        rows=[]
        for code,label in markets:
            for r in [v for v in rondas if v['mercado']==code]:
                rows.append((label+'  '+r['inicio'][:10],fmt(int(r['patrimonio'])),fmt(int(r['comprar_mantener']))))
        y=tabla(a,y,[237,127,127],['Empresa · fecha inicial','Ancla','Mantener'],rows,row_h=19,size=8.2)
        y=parrafo(a,y,'Fechas y valores completos: evidence/competition/escalera/oficial_rondas.csv. La etiqueta del archivo identifica una tanda simulada, no una captura de la maestra.',size=8.5,leading=12.5,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(14);y=titulo(a,'12  Evidencia física y límites')
        y=parrafo(a,y,'El 17 de noviembre se documentó una autoprueba individual de Ancla: Ignacio observó D2 y la lectura de la flash coincidió con la imagen de prueba. Esa imagen de diagnóstico es distinta de la imagen de competencia y no demuestra por sí sola el comportamiento con la maestra.')
        y=parrafo(a,y,'El 25 de noviembre se registró VERIFY OK, CDONE alto y lectura de flash coincidente para el selector. En una captura de terminal aportada por Ignacio el 27 de noviembre, una nueva lectura normal y una lectura lenta coincidieron con la imagen archivada; la lectura final terminó con CDONE alto. Esa verificación no capturó una ronda SPI de la maestra.')
        y=subtitulo(a,y,'12.1  Identificación de la imagen')
        y=parrafo(a,y,'Archivo: evidence/synthesis/selector4_display/candidata/trade.bin',size=9.2,leading=14)
        texto(a,M,y,'SHA-256:',9.2,INK,'bold');y+=16
        texto(a,M,y,'b95cec7d826eae2acf6dfda25772f11',9.2,INK);y+=14
        texto(a,M,y,'acb96b78ac0a10ac5276c993cde6a3228',9.2,INK);y+=23
        y=parrafo(a,y,'La consulta de identificación de flash informó FF; las lecturas de contenido fueron repetibles y coincidieron con la imagen. Queda por diagnosticar la identificación y comprobar el comportamiento del montaje con la maestra.')
        y=parrafo(a,y,'Ignacio informó un bloqueo intermitente al alternar repetidamente los pulsadores. La simulación no reprodujo el bloqueo y su causa física permanece sin identificar. Se recomienda mantener Ancla predeterminada y no alternar durante la ronda.')
        y=parrafo(a,y,'En una prueba de Apple, el equipo informó un cierre de 11.275. No se conservaron las órdenes SPI por tick ni la transformación exacta de la maestra, de modo que esa observación no valida toda la contabilidad de la ronda.',size=9.3,leading=14,color=MUTED)
        fin(pdf,f,y)

        f,a=pagina(15);y=titulo(a,'13  Conclusiones y trabajo pendiente')
        y=parrafo(a,y,'Ancla es una estrategia causal implementada en assembly sobre Espino. Utiliza una referencia lenta, una reserva de efectivo y una regla de acumulación en precios bajos. La decisión se entrega por SPI y se ejecuta al precio siguiente; la cartera oficial permanece en la maestra.')
        y=parrafo(a,y,'En la práctica conocida, la referencia y el RTL coincidieron para los 20.000 precios. La latencia máxima observada quedó bajo el presupuesto conservador del banco. La imagen completa fue sintetizada para 25 MHz y se verificó su lectura en la flash, sin que ello sustituya una prueba completa por SPI con la maestra.')
        y=parrafo(a,y,'Los históricos aportan contexto, pero dependen de la escala, de las fechas y de los mercados seleccionados. En 25 ventanas hipotéticas, Ancla superó a mantener en 13 y cerró bajo el capital inicial en cinco. Estos valores son descriptivos, no una garantía de competencia.')
        y=subtitulo(a,y,'13.1  Pendientes explícitos')
        for item in (
            'Confirmar el procedimiento de reinicio entre rondas y el arranque físico tras cortar completamente la alimentación.',
            'Capturar precios, decisiones y cartera en la interfaz real para comparar cada tick con la referencia.',
            'Diagnosticar el bloqueo comunicado al alternar pulsadores y la identificación de flash FF.',
            'Relacionar o medir las alternativas de co-diseño sobre Ancla y justificar los resultados ante el docente.',
            'Ejecutar las instrucciones de reproducción en Windows y registrar herramientas y resultados.'):
            y=parrafo(a,y,'• '+item,size=9.6,leading=14.5)
        fin(pdf,f,y)

        f,a=pagina(16);y=titulo(a,'Referencias y reproducción')
        y=parrafo(a,y,'Fuentes consolidadas: enunciado del Proyecto 4; informe del Proyecto 3 como referencia de estructura; documentación de defensa, protocolo, síntesis, simulación e históricos del repositorio. El enunciado original se consulta en la documentación del curso.')
        refs=[
            ('Fuente de la estrategia','sw/trade_ancla.s'),
            ('Modelo de referencia','strategy/ancla.py'),
            ('SoC y protocolo SPI','rtl/pochoco_soc.v · rtl/pochoco_spi_slave.v'),
            ('Banco original y práctica','tb/tb_proyecto_4.sv · tb/practica.csv'),
            ('Resumen de simulación SW1','evidence/rtl/selector4_display/sw1_practica/summary.json'),
            ('Síntesis y bitstream','evidence/synthesis/selector4_display/candidata/'),
            ('Regla y defensa','docs/defensa.md · docs/protocolo.md'),
            ('Ventanas históricas','evidence/competition/ancla_maestra/rondas_cinco.csv'),
            ('Tanda de 25 ventanas','evidence/competition/escalera/oficial_rondas.csv')]
        for name,path in refs:
            texto(a,M,y,name,9,TEAL,'bold');y+=14
            y=parrafo(a,y,path,size=8.7,leading=12,color=INK)
        y=parrafo(a,y,'Para reproducir desde la raíz, consultar README.md: versiones de herramientas, ensamblado, pruebas del selector y simulación. Las ejecuciones registradas se realizaron en macOS; Windows permanece pendiente.',size=9.1,leading=13.5,color=MUTED)
        fin(pdf,f,y)
    print('Informe creado:',OUT)
    print('Páginas: 16; Ancla SW1, 69 ventanas y 25 rondas simuladas.')


if __name__=='__main__':main()
