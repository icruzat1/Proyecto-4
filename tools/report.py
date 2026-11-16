#!/usr/bin/env python3
"""Generate the pre-FPGA PDF from verified evidence. Requires matplotlib."""
from pathlib import Path
import csv
import json
import textwrap
import datetime
import os
os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[1] / 'build/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/pdf'; PREVIEW=ROOT/'build/report-preview'
BLUE='#173D59'; TEAL='#087E8B'; ORANGE='#B96B29'; GRAY='#52616B'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.labelcolor':GRAY,'text.color':BLUE,
                     'xtick.color':GRAY,'ytick.color':GRAY,'pdf.fonttype':42})

class Page:
    def __init__(self, pdf, number, title, subtitle=''):
        self.pdf=pdf; self.number=number
        self.fig=plt.figure(figsize=(8.27,11.69),facecolor='white')
        self.y=10.05
        self.fig.text(.085,.955,'POCH OCO TRADER'.replace('POCH OCO','POCHOCO'),fontsize=10,color=TEAL,weight='bold')
        self.fig.text(.085,.908,title,fontsize=22,weight='bold')
        if subtitle:self.fig.text(.085,.878,subtitle,fontsize=10,color=GRAY)
        self.fig.text(.085,.035,'UAndes · Arquitectura de Computadores · 16 noviembre 2026',fontsize=8,color=GRAY)
        self.fig.text(.915,.035,str(number),fontsize=9,ha='right',color=GRAY)
    def para(self,text,size=10,space=.16,bold=False,width=94):
        lines=[]
        for part in text.split('\n'):
            lines+=textwrap.wrap(part,width=width,break_long_words=False,break_on_hyphens=False) or ['']
        for line in lines:
            self.fig.text(.085,self.y/11.69,line,fontsize=size,weight='bold' if bold else 'normal',va='top')
            self.y-=size/72*1.43
        self.y-=space
    def heading(self,text):
        self.para(text,12,.10,True,80)
    def table(self,headers,rows,widths=None,fontsize=9,height=None):
        if height is None:height=.34*(len(rows)+1)
        ax=self.fig.add_axes([.085,(self.y-height)/11.69,.83,height/11.69]);ax.axis('off')
        t=ax.table(cellText=rows,colLabels=headers,cellLoc='left',loc='upper left',
                   colWidths=widths,bbox=[0,0,1,1])
        t.auto_set_font_size(False);t.set_fontsize(fontsize)
        for (r,c),cell in t.get_celld().items():
            cell.set_edgecolor('#DDE6EB');cell.set_linewidth(.5)
            if r==0:cell.set_facecolor(BLUE);cell.get_text().set_color('white');cell.get_text().set_weight('bold')
            elif r%2==0:cell.set_facecolor('#F0F5F7')
        self.y-=height+.23
    def chart(self,height=2.8):
        ax=self.fig.add_axes([.12,(self.y-height)/11.69,.77,height/11.69])
        self.y-=height+.62
        return ax
    def finish(self):
        if self.y<.55:raise RuntimeError(f'Page {self.number} content overflow: y={self.y}')
        self.pdf.savefig(self.fig)
        self.fig.savefig(PREVIEW/f'page_{self.number:02d}.png',dpi=115)
        plt.close(self.fig)

def read_csv(name):
    with (ROOT/name).open(newline='') as file:return list(csv.DictReader(file))

def main():
    data=json.loads((ROOT/'evidence/comparison.json').read_text())
    variants=data['variants']; final=next(x for x in variants if x['variant']=='window')
    OUT.mkdir(parents=True,exist_ok=True);PREVIEW.mkdir(parents=True,exist_ok=True)
    output=OUT/'Proyecto4_Informe_PreFPGA.pdf'
    with PdfPages(output,metadata={'Title':'Pochoco Trader: informe previo a FPGA',
                'Author':'Proyecto 4 Arquitectura, UAndes','CreationDate':datetime.datetime(2026,11,16),
                'Subject':'Software, RTL, síntesis y evidencias; validación física pendiente'}) as pdf:
        p=Page(pdf,1,'Informe previo a FPGA','Estrategia, assembly y dos alternativas de co-diseño')
        p.heading('Resultado de la preparación')
        p.para('Se implementó un agente de reversión a la media sobre Espino RV32E. Las tres versiones '
               'reproducen exactamente las órdenes y carteras de Python en los 20.000 ticks de práctica. '
               'El procesador lee cada precio y escribe cada decisión; el hardware solo acelera cálculos.')
        p.table(['Resultado comprobado','Valor'],[
            ['Patrimonio final de práctica','11.003, desde una caja inicial de 10.000'],
            ['Órdenes / comisiones / caída máxima','33 / 165 / 1.744'],
            ['Alternativas','Software, shifter SLL, ventana MMIO'],
            ['Reloj de operación','25 MHz, sin PLL'],
            ['Candidata para probar en placa','window; baseline queda como respaldo'],
            ['Validación física y Windows','Pendiente; no se ha programado ninguna placa']],widths=[.43,.57],fontsize=9)
        p.heading('Elección técnica')
        p.para(f'Window necesita {final["cycles_mean"]:.2f} ciclos activos medios por precio y '
               f'{final["latency_max"]} ciclos en su peor latencia medida. Ocupa {final["logic_cells"]}/1280 '
               f'celdas y 13/16 BRAM; el ruteo estima {final["fmax_mhz"]:.2f} MHz, por encima de 25 MHz. '
               'La aceleración preserva las decisiones; no mejora por sí sola el resultado financiero '
               'cuando todas las variantes cumplen el plazo.')
        p.heading('Límites que acompañan el resultado')
        p.para('La selección de estrategia es exploratoria: pierde 8,19% en la segunda mitad con estado '
               'reiniciado y termina con patrimonio 64 en una alternancia extrema. No demuestra '
               'rentabilidad en las series ocultas. El Fmax es estático; simulación y ruteo no sustituyen '
               'la prueba eléctrica ni la competencia.')
        p.para('Entrega confirmada: 27/11/2026 a las 10:00; competencia y defensa a las 10:30, Santiago. '
               'La prueba de conexión con la maestra figura para el 19/11. Este documento registra '
               'lo verificable sin la placa; los resultados físicos permanecen pendientes.',size=9)
        p.finish()

        p=Page(pdf,2,'Algoritmo y evaluación','Reversión de 64 precios, umbral 8, posición objetivo 16')
        p.para('Antes de decidir se ejecuta en la cartera propia la orden anterior al precio recién recibido. '
               'Con 64 precios previos disponibles se calcula d = 64·precio - suma. Si d <= -512, se compra '
               'hasta completar 16 acciones; si d >= 512, se vende la posición. En otro caso se mantiene. '
               'Los primeros 64 precios solo completan la ventana. No se divide ni se consulta el futuro.')
        p.table(['Prueba','Patrimonio','Órdenes','Comisión','Caída máx.'],[
            ['Primera mitad','11.822','26','130','698'],['Segunda mitad, reinicio','9.181','7','35','1.744'],
            ['Práctica completa','11.003','33','165','1.744'],['No operar','10.000','0','0','0'],
            ['Comprar y mantener oficial','6.497','1','5','7.788']],widths=[.40,.16,.13,.14,.17],fontsize=8.5)
        ref=read_csv('evidence/strategy/reference.csv');price=np.array([int(r['price']) for r in ref]);eq=[int(r['equity']) for r in ref]
        q=(10000-5)//int(price[0]);hold=10000-5-q*price[0]+q*price
        ax=p.chart(2.25);ax.plot(eq,label='Reversión',color=TEAL,lw=1.2);ax.plot(hold,label='Comprar y mantener',color=ORANGE,lw=.9)
        ax.axhline(10000,color=GRAY,ls='--',lw=.8,label='No operar');ax.set(xlabel='Tick',ylabel='Patrimonio')
        ax.legend(fontsize=8,loc='lower left',ncol=3,frameon=False);ax.grid(alpha=.15)
        p.para('Se evaluaron 32 combinaciones de momentum/reversión, ventanas 8/16/32/64 y umbrales '
               '2/4/8/12. Se ordenaron en los primeros 10.000 ticks por patrimonio menos media caída '
               'máxima. La serie completa ya había sido observada: la segunda mitad no es un conjunto '
               'de prueba independiente. El tamaño 16 es una elección de exposición acotada, no un óptimo demostrado.',size=9)
        p.para('La referencia oficial compra al primer precio y puede superar 63 acciones. Se conserva '
               'tal como la define el curso y se distingue del benchmark causal SPI, que compra 63 '
               'acciones al segundo precio (patrimonio final 6.845).',size=9)
        p.finish()

        p=Page(pdf,3,'Implementación RV32E','Estado persistente, aritmética entera y protocolo causal')
        p.heading('Ciclo principal')
        p.para('Esperar STATUS -> leer PRICE -> ejecutar contablemente la orden pendiente -> calcular '
               'señal con la ventana anterior -> decidir cantidad -> actualizar ventana -> escribir DECISION. '
               'En window se actualiza primero el periférico, que devuelve la diferencia respecto de la suma '
               'anterior. Espino conserva las comparaciones y la elección de acción/cantidad.')
        p.table(['Registros','Responsabilidad'],[
            ['x1','Base SPI 0x80010000'],['x2 / x3','Caja / acciones'],['x4','Orden pendiente'],
            ['x5 / x6','Puntero / suma (software y shift)'],['x7 / x8','Calentamiento / precio actual'],
            ['x9-x12, x14','Temporales'],['x13','Decisión calculada'],['x15','Base 0x80020000 en window']],widths=[.26,.74])
        p.table(['Variante','Código','Datos de ventana'],[
            ['baseline','79 instrucciones / 316 B','256 B en RAM del SoC'],
            ['shift','74 instrucciones / 296 B','256 B en RAM del SoC'],
            ['window','68 instrucciones / 272 B','64 B en BRAM adicional']],widths=[.22,.38,.40])
        p.para('La RAM del SoC tiene 512 palabras (2.048 B). El código queda bajo 0x400; el anillo software '
               'ocupa 0x400-0x4FF. La suma máxima es 16.320; la diferencia de una ventana llena de precios '
               'válidos cabe en 15 bits signed. El software opera en 32 bits, sin punto fraccionario.',size=9)
        p.para('Baseline multiplica por 64 con seis ADD. La compra resta precios hasta agotar la cantidad '
               'o el efectivo después de reservar comisión; solo carga comisión si compra algo. La venta '
               'acumula el ingreso y comprueba que cubra la comisión. Los bucles se acotan a 16 acciones. '
               'No hay multiplicador, divisor ni dependencia de shifts deshabilitados.',size=9)
        p.finish()

        p=Page(pdf,4,'Verificación y mediciones','La evidencia distingue modelo ISA, RTL y hardware físico')
        p.table(['Nivel','Cobertura'],[
            ['Pruebas Python','20 tests Python: causalidad, rangos, clipping y fronteras'],
            ['Intérprete RV32E','3 variantes × 20.000 ticks + 14 series artificiales cada una'],
            ['RTL de aplicación','3 × 20.000 ticks; decisiones emitidas/ejecutadas y cartera'],
            ['RTL adicional','1.024 ticks extremos y muestras de períodos 1 ms / 10 ms'],
            ['RTL de aceleradores','8.197 + 8.455 vectores ALU, 1.837 lecturas ventana y bus'],
            ['SPI dirigido','271 transferencias; 1 MHz, 100 kHz, abortos y reset']],widths=[.29,.71],fontsize=8.7)
        p.para('Ciclos activos: desde el primer ciclo válido de LW PRICE hasta el retiro de SW DECISION. '
               'IC cuenta instrucciones retiradas en ese intervalo completo. CPI agregado = suma de ciclos / '
               'suma de IC. La latencia se mide por separado desde byte_done hasta la escritura de DECISION '
               'e incluye el sondeo restante. No se instrumenta el firmware con instrucciones adicionales.',size=9)
        p.table(['Variante','IC medio / máx.','Ciclos medio / máx.','CPI','µs medio'],[
            [x['variant'],f"{x['ic_mean']:.2f} / {x['ic_max']}",f"{x['cycles_mean']:.2f} / {x['cycles_max']}",
             f"{x['cpi']:.3f}",f"{x['us_mean']:.3f}"] for x in variants],widths=[.17,.24,.26,.13,.20],fontsize=8.7)
        p.table(['Variante','Latencia máx.','Tiempo','Margen a 100 µs'],[
            [x['variant'],f"{x['latency_max']} ciclos",f"{x['latency_max']/25:.2f} µs",f"{x['fast_deadline_margin_cycles']} ciclos"]
            for x in variants],widths=[.22,.25,.22,.31])
        p.para('Los presupuestos conservadores, descontando los 9,5 µs del SPI del testbench, son '
               '249.762, 24.762 y 2.262 ciclos en las tres rondas. Los CSV guardan IC, ciclos, CPI y µs de '
               'cada tick, además de las dos clases de orden y la cartera. El último cálculo también se '
               'compara aunque su orden no llegue a ejecutarse.',size=9)
        p.para('Las pruebas dirigidas detectaron un fallo heredado: tras abortar siete bits, SCLK con CS '
               'inactivo podía generar PRICE. Se añadió cs_active & ~cs_assert al pulso byte_done. La '
               'misma prueba falla antes y pasa después; no se modifica la secuencia normal del curso.',size=9)
        p.finish()

        p=Page(pdf,5,'Alternativas de hardware','Recursos postruteo; todas operan a 25 MHz')
        p.table(['Variante','LUT4','BRAM /16','LC /1280','Fmax'],[
            [x['variant'],str(x['lut4']),str(x['bram']),str(x['logic_cells']),f"{x['fmax_mhz']:.2f} MHz"] for x in variants],
            widths=[.23,.17,.20,.20,.20])
        p.heading('A. Desplazador izquierdo')
        p.para('P4_SHIFT habilita SLL de 32 bits, cantidades 0-31, en la ALU existente. SLLI reemplaza '
               'seis duplicaciones por una instrucción. El decodificador ya tenía la selección; el nuevo '
               'hardware es combinacional. SRL/SRA siguen deshabilitados. La ISA base no se presupone '
               'completa: el ensamblador restringe las instrucciones utilizadas.')
        p.heading('B. Ventana numérica por MMIO')
        p.para('P4_WINDOW agrega un anillo 64×8, suma de 14 bits y resultado de 15 bits signed. SW+0 '
               'acepta el precio; el siguiente ciclo actualiza suma y diferencia previa. El firmware '
               'sondea BUSY en +8 y lee el resultado en +4. La RAM no se resetea; el calentamiento impide '
               'consumir datos antiguos. No tiene reglas de trading ni acceso directo a DECISION.')
        ax=p.chart(2.05);cols=[TEAL,ORANGE,BLUE]
        ax.bar([x['variant'] for x in variants],[x['logic_cells'] for x in variants],color=cols,width=.5)
        ax.axhline(1280,color='#B34A4A',ls='--',lw=1,label='Capacidad HX1K');ax.set(ylabel='Celdas lógicas',ylim=(0,1400))
        for i,x in enumerate(variants):ax.text(i,x['logic_cells']+25,str(x['logic_cells']),ha='center',fontsize=9)
        ax.legend(frameon=False,fontsize=8);ax.grid(axis='y',alpha=.15)
        p.para('El contador de ciclos heredado hacía que shift ocupara 1.336 LC y window 1.324, sobre '
               'el límite de 1.280. Se desactivó en las tres variantes porque el firmware no lo usa; '
               'permanece opcional bajo P4_CYCLE_COUNTER. Las mediciones provienen del testbench. Se '
               'conservan las evidencias de esos intentos y se mantienen LEDs, switches y displays.',size=9)
        p.para('Fmax es una estimación estática de nextpnr, no frecuencia medida en una placa. Se '
               'generaron los tres bitstreams de 32.220 bytes y sus hashes. El margen de área de las '
               'alternativas sigue siendo reducido; cualquier modificación requiere repetir el ruteo.',size=9)
        p.finish()

        p=Page(pdf,6,'Amdahl: predicción y medición','Modelo calculado desde la base y el coste de instrucciones')
        am=data['amdahl']
        p.para(f'El escalado consume {am["scale_fraction"]:.2%} del tiempo activo base. El kernel de '
               f'ventana completo consume {am["window_fraction"]:.2%}. Los bucles de contabilidad '
               'dominan algunos ticks aislados, pero las operaciones son poco frecuentes en práctica. '
               'Por eso se prioriza el coste repetido de la ventana.')
        p.heading('Desplazador')
        p.para('N = 20.000; U = min(N,64); M = N-U; W = floor(N/64).\n'
               'Escalado base: 12M ciclos. Escalado acelerado: 2M.\n'
               'C_shift = C_0 - 10M.\n'
               'S = 1 / (1 - f + f/6), con f = 12M/C_0.',size=10)
        p.heading('Ventana MMIO, con sobrecoste explícito')
        p.para('K_0 = 31M + 12U + 2W.\n'
               'Bloque MMIO = SW(2) + LW(3) + ANDI(2) + BNE(2) + LW(3) = 12 ciclos.\n'
               'C_window = C_0 - K_0 + 13N + W = C_0 - 18M + U - W.\n'
               'S = 1 / (1 - f + f/s + h), con f = K_0/C_0, s = K_0/(12N), h = (N+W)/C_0.',size=9,width=95)
        p.para('Los términos adicionales incluyen el salto/calentamiento que queda en CPU y la '
               'eliminación de burbujas del puntero circular. BUSY está libre en la primera lectura '
               'por la separación de instrucciones de Espino. No se define la predicción usando el '
               'speedup medido de la variante.',size=9)
        p.table(['Variante','Predicción','Medición','Error ciclos total'],[
            [x['variant'],f"{x['amdahl_prediction']:.6f}×",f"{x['speedup']:.6f}×",str(x['prediction_error_cycles'])]
            for x in variants],widths=[.23,.24,.24,.29])
        p.para('La concordancia valida el modelo para este núcleo, firmware y serie. No demuestra que '
               'todos los algoritmos tengan el mismo CPI ni que una aceleración ideal elimine polling, '
               'MMIO o cambios de control. El resultado económico permanece idéntico en las tres '
               'versiones cuando no se pierde ningún deadline.',size=10)
        p.finish()

        p=Page(pdf,7,'Roofline y límites del sistema','Separar el kernel numérico de una decisión completa')
        p.para('Kernel: 1 Op = actualizar la suma/anillo y calcular 64·precio - suma previa. Baseline '
               'necesita al menos 9 operaciones ALU de 2 ciclos; shift necesita 4; window acepta una '
               'actualización cada 2 ciclos. Los techos de cálculo son 25M/18, 25M/8 y 25M/2 Op/s.',size=9)
        ax=p.chart(2.4);intens=np.logspace(-3,1,200)
        for k,color in zip(data['roofline'],[TEAL,ORANGE,BLUE]):
            roof=np.minimum(k['theoretical_compute_ops_s'],intens*k['theoretical_port_bytes_s'])
            ax.loglog(intens,roof/1e6,color=color,lw=1.3,label=k['variant']+' techo')
            ax.scatter([k['intensity']],[k['measured_kernel_ops_s']/1e6],color=color,s=34,marker='o')
        ax.set(xlabel='Intensidad aritmética (Op/byte)',ylabel='Kernel (MOp/s)',ylim=(.04,25),xlim=(.001,10))
        ax.grid(which='both',alpha=.12);ax.legend(loc='lower right',fontsize=7,frameon=False)
        p.para('Los círculos son capacidad por perfil RTL tras los primeros 64 precios de calentamiento. Software '
               'lee/escribe una palabra: 8 B/Op, intensidad 0,125. La ventana RTL lee/escribe un byte: '
               '2 B/Op, intensidad 0,5. Cotas de puerto: 100 MB/s para el puerto de datos de 32 bits; '
               '50 MB/s agregados para lectura/escritura concurrentes de 8 bits en el acelerador. Son '
               'límites teóricos, no ancho de banda medido. Excluyen fetch y MMIO. El punto medido '
               'incluye control y accesos, y queda bajo el techo.',size=9)
        p.heading('Aplicación y SPI')
        p.table(['Variante','Decisiones/s activas','Ronda rápida'],[
            [x['variant'],f"{x['ops_s']:,.0f}".replace(',', '.'),'10.000 ticks/s'] for x in variants],widths=[.27,.40,.33])
        p.para('En la aplicación, 1 Op es procesar un precio y publicar una decisión. La capacidad activa '
               'es 25 MHz / ciclos medios. SPI a 1 MHz transmite simultáneamente precio y decisión: '
               '2 bytes agregados por tick, 250 kB/s full-duplex, 0,5 Op/B y 125.000 ticks/s teóricos. '
               'El intercambio del TB dura 9,5 µs: 105.263 ticks/s. Los períodos de ronda reducen esa '
               'tasa a 100, 1.000 o 10.000 ticks/s; aquí limita la llegada de precios.',size=9)
        p.finish()

        p=Page(pdf,8,'Entrega y prueba de placa','Lo que queda por verificar exige hardware o participación humana')
        p.table(['Requisito','Evidencia / pendiente'],[
            ['Referencia y comparaciones','strategy/, evidence/strategy/'],
            ['Assembly exacto, 20.000 ticks','sw/, evidence/isa/, evidence/rtl/'],
            ['Dos alternativas + tests','rtl/, tb/, evidence/hardware/'],
            ['LUT, BRAM, Fmax y bitstreams','evidence/synthesis/*/full/'],
            ['IC, ciclos, CPI, tiempo, Amdahl','timing.csv y evidence/comparison.json'],
            ['Roofline y selección','Este informe, docs/resultados.md'],
            ['Conexión con maestra / tres rondas','Pendiente con Go Board'],
            ['Windows / defensa del grupo','Pendiente de ejecutar / practicar']],widths=[.43,.57],fontsize=9)
        p.heading('Secuencia al disponer de la Go Board')
        p.para('1. Confirmar con el curso las posiciones del conector y la asignación PMOD; los números '
               'del PCF son pines de FPGA, no posiciones del conector.\n'
               '2. Verificar niveles lógicos de 3,3 V y tierra compartida; confirmar alimentación y conexiones con el curso. Programar '
               'window y registrar el SHA256 de la imagen.\n'
               '3. Probar arranque, modo SPI0/MSB primero y órdenes con la maestra, a las tres tasas.\n'
               '4. Validar reinicio entre rondas: el diseño usa power-on reset, no reset por switch. '
               'Confirmar arranque limpio al reprogramar o reiniciar alimentación.\n'
               '5. Registrar trazas, patrimonio y desviaciones. Si falla, probar baseline y documentar '
               'la causa antes de modificar el firmware.',size=9)
        p.heading('Reproducción y defensa')
        p.para('README.md contiene los comandos macOS/Windows. tools/check_all.py --full reproduce '
               'las pruebas y compilaciones; tools/analyze.py verifica hashes y deriva resultados. '
               'tools/report.py genera este PDF con matplotlib. Cada integrante debe explicar '
               'el desfase de un tick, el criterio 64/8/16, clipping/comisiones, registros, RAM, '
               'MMIO, límites de Amdahl y la diferencia entre simulación y placa.',size=9)
        p.heading('Fuentes y trazabilidad')
        p.para('Enunciado Proyecto_4_arq.pdf, 5 páginas, curso 2026-2; testbench y practica.csv '
               'suministrados. Espino/Pochoco: nic0villegasc/pochoco_soc, commit '
               '33e8b5ae78faad7a9a36431d5ee8cf145e8573ec. Evidencia generada con Icarus14devel, '
               'Yosys0.68+130 y nextpnr0.11.1-13. Consultar logs, versiones y hashes del repositorio '
               'privado icruzat1/Proyecto-4. No se atribuyen resultados a hardware físico.',size=8.5)
        p.finish()
        competition=json.loads((ROOT/'evidence/competition/summary.json').read_text())
        p=Page(pdf,9,'Evaluación competitiva ampliada','120 configuraciones, dos referencias y 72 series sintéticas')
        p.para('Se compararon reversión y momentum, ventanas 16/32/64, umbrales 2/4/8/12 y '
               'posiciones objetivo 8/16/32/48/63. Se añadieron mantener y comprar/mantener causal. '
               'Cada simulación respeta comisión, restricciones de caja y ejecución al precio siguiente.')
        p.para('Se utilizaron seis familias de precios y seis semillas por familia para desarrollo, '
               'y otras seis semillas para validación. Las familias cubren tendencias ascendentes y '
               'descendentes, reversión, caminatas aleatorias, saltos y cambios de comportamiento. '
               'También se evaluaron ocho tramos de práctica. Todas las series artificiales tienen 2.048 ticks.')
        p.heading('Selección y comprobación')
        p.para('El criterio declarado elige por rango relativo medio en desarrollo. Para sustituir '
               'la versión existente exige mejorar ese rango en validación y conservar o mejorar el '
               'patrimonio en práctica completa y segunda mitad reiniciada. Estos criterios son una '
               'decisión de desarrollo, basada en comparaciones entre candidatos simulados.')
        p.table(['Medición','Actual 64/8/16','Candidata 32/12/48'],[
            ['Rango medio en validación','0,5667','0,5297'],
            ['Patrimonio medio de validación','9.890,58','9.901,89'],
            ['Menor patrimonio en validación','7.790','3.437'],
            ['Patrimonio práctica completa','11.003','9.485'],
            ['Segunda mitad reiniciada','9.181','6.923']],widths=[.44,.28,.28],fontsize=9)
        p.para('La candidata lideró el desarrollo, pero falló las tres condiciones de sustitución. '
               'Se conserva reversión 64/8/16 para la primera prueba en placa. La pequeña diferencia '
               'en patrimonio medio sintético no compensa la peor posición relativa y los resultados '
               'inferiores en las comprobaciones fijadas.')
        p.heading('Alcance de esta decisión')
        p.para('Los grupos rivales y las series de competencia son desconocidos. El enunciado no '
               'precisa cómo agrega las tres rondas. El rango simulado no representa una predicción '
               'de la clasificación real. Las familias sintéticas tienen igual peso por decisión '
               'experimental. La media de validación de ambas candidatas está bajo 10.000, por lo '
               'que el estudio tampoco demuestra rentabilidad general.')
        p.para('Reproducir con python3 strategy/competition.py. Resultados completos, semillas, '
               'hashes y criterios en evidence/competition/ y docs/competencia.md. Las verificaciones '
               'del firmware y los bitstreams de las páginas anteriores corresponden a la estrategia conservada.',size=9)
        p.finish()
    print(output)

if __name__=='__main__':main()
