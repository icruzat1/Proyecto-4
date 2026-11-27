"""Documento independiente de encargo técnico para tres revisores."""
from pathlib import Path
import sys
from reportlab.pdfgen import canvas
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.ancla_cierre.informe import Pagina,M,W,H,WIDTH,TEAL,MUTED,NAVY,LINE,INK,PALE,LIGHT,tinta

def titulo(pg,i,s,t,b):
    pg.rect(0,0,W,6,TEAL);pg.texto(M,43,'POCH0CO TRADER  /  CONSULTA TÉCNICA'.replace('0','O'),9,TEAL,True)
    pg.texto(W-M,43,f'26 NOV 2026  /  {s}',8.8,MUTED,True,'right')
    pg.texto(M,91,t,25,NAVY,True);pg.p(M,106,b,size=11.1,leading=15.7,color=MUTED)
    pg.rect(M,791,WIDTH,.8,LINE);pg.texto(M,812,'Proyecto 4  /  Arquitectura de Computadores  /  UAndes',8.5,MUTED)
    pg.texto(W-M,812,f'Revisión independiente  /  {i} de 5',8.5,MUTED,align='right')
def b(pg,y,h,s):pg.subtitulo(y,h);return pg.p(M,y+13,s,size=10.7,leading=15.3)
def caption(pg,y,s):pg.p(M,y,s,size=9.2,leading=13.3,color=MUTED)
def p1(pg):
    titulo(pg,1,'EL ENCARGO','¿Cómo harían competitivo al equipo?',
           'Para Grok, Gemini y Claude. Lean el mismo caso de forma independiente. Necesitamos una política de compra y venta que pueda decidir en una FPGA pequeña con solo el precio recibido.')
    pg.nota(173,'Entrega solicitada a cada IA','Entreguen su respuesta como un documento independiente, en el formato que prefieran: PDF, DOCX, Markdown u otro documento que podamos compartir. Incluyan nombre de la IA, fecha y una recomendación principal. Queremos poder comparar sus propuestas y reproducirlas.')
    b(pg,293,'La decisión que tenemos delante','Si entregáramos hoy, Ancla SW1 sería nuestra referencia. Queremos salir de los últimos puestos y mejorar el puntaje acumulado. Puede ser una mejora de Ancla o una estrategia completamente nueva. No nos interesa subir unos pesos sacrificando la ronda difícil.')
    b(pg,393,'Cómo se obtiene la nota','Los 19 equipos juegan las mismas tres series, con intervalos entre precios de 10 ms, 1 ms y 100 µs. Cada serie comienza con 10.000 y cero acciones. Se registran y suman los tres patrimonios finales. El primer lugar obtiene dos puntos, el último cero y los puestos intermedios se reparten linealmente. Los mejores cinco pasan a una final con otras series.')
    b(pg,509,'Qué ocurrió en el laboratorio','En Apple, julio de 2022, nuestra Fila 5 marcaba 9.772 en el día 50 y estaba última; terminó en 11.275. El ganador de esa ronda terminó en 15.610. En las pantallas de Tesla y Meta fuimos observadores. Otros resultados de 18–26 mil son referencias del equipo, no objetivos garantizados ni saldos propios verificados.')
    pg.tabla(623,[137,86,74,105,103],['Captura','Día','Precio','Mantener','Líder visible'],
        [('Apple · jul 2022','50','115','10.262','16.178'),('Tesla · ene 2022','48','172','8.115','16.581'),('Meta · feb 2022','52','181','10.955','23.215')],(),23)
    caption(pg,726,'«Líder visible» corresponde al instante fotografiado, no necesariamente al cierre. No tenemos las órdenes ni el inventario de los rivales. No necesitamos ni tenemos acceso al equipo maestro.')
def p2(pg):
    titulo(pg,2,'MODELO EJECUTABLE','Lo que ve y hace la placa',
           'Un único programa para todas las series. Al recibir el precio entero entre 1 y 255, el procesador actualiza su estado y deja preparada la orden para el siguiente precio.')
    b(pg,175,'El orden de los acontecimientos importa','En el tick t se ejecuta la orden emitida en t−1 al precio p[t]. Luego se valora el patrimonio: efectivo + acciones × p[t]. Por último, el programa emite una orden para t+1. La primera orden entrante es mantener; la que se emite después del último precio no se ejecuta dentro de esa ronda.')
    pg.tabla(261,[118,387],['Acción','Contabilidad del banco de pruebas del curso'],
      [('Comprar q','q ≤ 63 y q ≤ máximo entero que permiten (caja − 5) / p.'),
       ('Vender q','q ≤ 63 y q ≤ inventario. La caja debe poder cubrir la comisión.'),
       ('Comisión','5 por orden ejecutada, tanto al comprar como al vender.'),
       ('Restricciones','Sin deuda ni cortos. Se pueden acumular varios lotes de 63.')],(),24)
    caption(pg,391,'Ejemplo reproducible: emitir compra de 10 en el primer tick a 100; se ejecuta en el segundo a 100. Emitir venta de 10 en ese segundo tick; se ejecuta en el tercero a 110. Resultado: 10.090, tras dos comisiones. «Mantener» del tablero usa una compra de referencia al primer precio; es un benchmark distinto de una orden real.')
    b(pg,495,'Ancla SW1, la regla que hay que superar','Al arrancar, apertura = ancla = primer precio; residuo = 0. En cada tick se contabiliza primero la orden previa. Con el ancla todavía sin actualizar se calcula <b>d = 2 × (p − ancla) + limitar(ancla − apertura, −24, 24)</b>. Si d ≤ −4, compra hasta 63 acciones dejando unos 3.000 de efectivo, incluida la comisión. Si d ≥ 32, vende hasta 63; en otro caso mantiene.')
    pg.p(M,600,'Tras decidir, acumula residuo += p − ancla. Si llega a +128, sube el ancla una unidad y resta 128 al residuo; si llega a −128, hace lo inverso. Como máximo un paso por tick. Regla excepcional: a p ≤ 8 acumula sin esa reserva; después espera a p ≥ 24 y liquida en lotes. Una idea que dependa de precios próximos a 1 debe identificarse como tal.',size=10.3,leading=14.5)
    pg.nota(683,'Presupuesto de cómputo','Espino RV32E, 25 MHz, 16 registros y 2 KiB de memoria del SoC de referencia. La decisión final debe tomarla el core. En la cadencia rápida quedan 2.262 ciclos después de la transacción SPI. No hay ticker, fecha, hora, volumen ni precios futuros en la entrada.')
def p3(pg):
    titulo(pg,3,'EVIDENCIA','Qué se midió y qué fracasó',
      'G y H son dos tandas históricas de 25 ventanas cada una. En cada tanda: cinco ventanas aleatorias disjuntas por mercado, 52 sesiones bursátiles y exactamente 20.000 cierres de minuto observados, sin rellenar.')
    pg.tabla(164,[97,106,100,102,100],['Mercado','Ancla G','Árbol G','Ancla H','Árbol H'],
      [('Netflix','11.060','10.627','11.624','12.089'),('Apple','11.139','11.067','12.127','9.376'),
       ('Tesla','14.633','15.589','19.163','12.685'),('AMD','11.163','13.712','12.834','8.311'),('Meta','13.301','10.532','12.448','8.140'),
       ('25 rondas','12.259','12.306','13.639','10.120')],(5,),23)
    caption(pg,342,'Medias de patrimonio final redondeadas. Los 13.639 son un promedio de Ancla en la tanda H, no una mejora de firmware respecto de los 11.275 físicos de Apple. Las medianas por ronda fueron 11.363 y 12.371 con Ancla.')
    b(pg,402,'La comparación que manda: las mismas tres series','Se enumeraron las 2.300 ternas de cada tanda. Ancla obtuvo un total medio de 36.777 en G y 40.918 en H. El árbol, elegido antes de abrir ambas, perdió por una diferencia mediana emparejada de 276 y 9.312,5 respectivamente. Amplitud logró +6.302 en G y −3.890 en H; Caja protegida, +3.266 y −4.907. No conocemos el puntaje de los otros equipos en esos históricos.')
    b(pg,522,'Ideas que ya ensayamos','Swing v2/v3 quedó último en la prueba física según el equipo. También probamos canales, reversión, percentiles, osciladores, entradas escalonadas, ventas parciales, stops, efectivo protegido, árboles de corto horizonte, aprendizaje en la ronda y selección entre carteras virtuales. Ninguna familia reciente logró una mejora amplia en ambos paneles. Si recuperan una idea similar, señalen qué cambia de manera medible.')
    pg.nota(649,'Criterio de avance','La candidata debe superar a SW1 por ≥3.000 de diferencia mediana en la suma de tres rondas, ganar ≥60 % de las ternas y mantener o mejorar el cuartil inferior en ambas tandas principales. Revisar el signo en una escala alternativa y sin la mejor ventana. Estas ternas comparten rondas y no son ensayos independientes.')
def p4(pg):
    titulo(pg,4,'DIAGNÓSTICO','Dónde está la oportunidad',
      'Estas observaciones acotan el trabajo. Las cifras retrospectivas sirven para entender el margen disponible y nunca se entregan como información a la política operativa.')
    b(pg,172,'1 · Un mejor cierre no alcanza','En 41 de 50 ventanas Ancla nunca llegó a 15.610. De las nueve en que lo tocó, seis terminaron por encima. Al reproducir desde cero la misma estrategia sin comisiones, la mejora mediana por ronda fue de solo 31 en G y 50 en H; la comisión pagada de mediana fue 30 y 55. Al árbol sí le costó más operar.')
    b(pg,277,'2 · Anticipar el momento no predijo la dirección','De los veinte mayores cambios absolutos de cada ventana, 841 de 1.000 coincidieron con la apertura bursátil. Un detector que solo leyó precios cubrió 2.138 de 2.550 aperturas con un 4,74 % de los ticks. Añadir exposición antes del salto cambió la terna mediana en +874,5 y −1.146,5. Esperar ocho ticks y seguir el movimiento dio −1.284 y +531. Ninguna de esas entradas fue estable.')
    b(pg,392,'3 · Había movimientos amplios, pero son fáciles de perder','Conociendo el futuro, el mejor par compra–venta de un lote de hasta 63 habría cerrado en 17.487 y 17.172 de mediana. Con tres pares, 22.633 y 21.625. Retrasar la compra y adelantar la venta 390 ticks redujo la primera referencia a 13.329 y 13.392. No prometemos rendimientos próximos al óptimo; buscamos una regla que pueda capturar parte de más de un tramo.')
    b(pg,507,'4 · La escala y los reinicios importan','La conversión primaria de dólares a bytes es limitar(redondear(128 + 508 × (precio / cierre previo − 1)), 1, 255); la sensibilidad usa 254 en vez de 508. No conocemos la fórmula universal de las series ocultas. Las fotos son compatibles con inicios 112, 212 y 165. Reescalar con el mínimo y máximo de toda la ventana es solo una sensibilidad del generador; usar ese futuro para decidir invalidaría el experimento.')
    pg.nota(650,'Qué sabemos sobre el hardware','Una versión de Ancla reinició su cuenta cada 20.000 precios y coincidió en las 60.000 respuestas de tres rondas a las tres velocidades. Peor caso rápido: 445 de 2.262 ciclos. El contador solo corresponde si la longitud se confirma. Más unidades de cálculo pueden ayudar a un algoritmo exigente; por sí solas no crean rentabilidad.')
def p5(pg):
    titulo(pg,5,'PREGUNTAS','Qué necesitamos de cada revisión',
        'Los tres: ¿qué cambiarían para mejorar Ancla? ¿Proponen una estrategia enteramente distinta que prefieran? Elijan una apuesta principal, compárenla con su alternativa y expliquen qué evidencia los haría descartarla.')
    b(pg,183,'Grok · ¿Cuándo comprometer más capital?','Propón una regla concreta de tamaño que aumente exposición ante un movimiento amplio sin agotar la caja en el primer rebote falso. Especifica cómo recupera efectivo y qué hace si la caída continúa. Diseña dos trayectorias numéricas: una donde supera a SW1 y otra donde pierde. Distingue una captura causal de una que solo se ve al conocer el máximo.')
    b(pg,303,'Gemini · ¿Cómo separar una señal de un artefacto?','Diseña una comparación emparejada entre SW1 y una política nueva que controle cambios de escala, saturación, tres series, ventanas solapadas y selección repetida. De las fotos, ¿qué hecho aritmético sí se puede verificar y qué otra explicación normal admite lo que parece extraño? Propón un control comprobable con nuestros propios datos o testbench; no se dispone de la maestra.')
    b(pg,420,'Claude · ¿Qué diseño cabe y cómo se verifica?','Propón una implementación en enteros para la estrategia que consideres más prometedora. Incluye estado inicial, transición por tick, memoria, peor caso estimado y dos invariantes de caja/acciones. Evalúa si conviene un único core, varios cálculos en paralelo o un periférico sencillo, indicando qué medición justificaría el costo. Mantén la decisión en el core.')
    pg.subtitulo(540,'Contenido mínimo del documento de respuesta')
    pg.p(M,554,'<b>1.</b> Hipótesis y por qué cambia el resultado. <b>2.</b> Pseudocódigo de entrada, tamaño, salida, comisiones y reinicio; explicitar qué se conoce en cada tick. <b>3.</b> Hasta tres parámetros iniciales con unidad y criterio para fijarlos antes de evaluar. <b>4.</b> Una prueba decisiva, un control sencillo y un contraejemplo. <b>5.</b> Recursos necesarios y principal motivo de fracaso. Separar los resultados realmente medidos de las predicciones; no inventar backtests.',size=10.5,leading=15.2)
    pg.nota(678,'Formato libre, entrega en documento','Cada IA debe responder con un documento en el formato que quiera. Basta este encargo para empezar; no necesita acceder a la placa, a datos privados ni a las otras respuestas. Si necesita un dato adicional, que diga exactamente cuál y qué decisión cambiaría.')
def crear(dest):
    dest.parent.mkdir(exist_ok=True,parents=True);c=canvas.Canvas(str(dest),pagesize=(W,H),pageCompression=1)
    c.setTitle('Pochoco Trader | Consulta técnica para Grok, Gemini y Claude');c.setAuthor('Equipo Proyecto 4')
    p=Pagina(c)
    for f in (p1,p2,p3,p4,p5):f(p);c.showPage()
    c.save()
if __name__=='__main__':crear(ROOT/'build/movimientos/Consulta_Pochoco_Trader_Grok_Gemini_Claude.pdf')
