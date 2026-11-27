"""Anexa los sorteos D, E y F al informe de competencia, preservando las páginas previas."""
import argparse
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from experiments.ancla_cierre.informe import Pagina, M, W, H, WIDTH, TEAL, MUTED, NAVY, LINE, tinta
from experiments.alternativas_52.informe_tandas import n

OUT = ROOT/"evidence/competition/escalera"
MERCADOS = {"NFLX":"Netflix", "AAPL":"Apple", "TSLA":"Tesla", "AMD":"AMD", "META":"Meta"}
TANDAS = ("D", "E", "F")
SW, AMP, TOTAL, CAJA, REC, RSW = ("SW1", "amplitud", "cierre_16000_amplitud", "caja_protegida", "recarga", "reservasw")
LABEL = {SW:"Ancla SW1", AMP:"Amplitud", TOTAL:"Cierre total", CAJA:"Caja protegida", REC:"Recarga", RSW:"SW1 con reserva"}


def leer(archivo):
    with (OUT/archivo).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def banda(archivo, escala="banda25"):
    return [r for r in leer(archivo) if r["escala"] == escala]


def tit(pg, seccion, s, bajada, i):
    pg.titulo(seccion, s, bajada, i, fecha="26 NOV 2026")
    pg.rect(358, 795, 199, 24, "#FFFFFF")
    pg.texto(W-M, 811, f"Históricos y firmware  /  {i}", 8.5, MUTED, align="right")


def indicadores(pg, i):
    tit(pg,"SELECCIÓN","Guardar parte de la ganancia",
        "La referencia de la maestra es el cierre ganador de 15.610 en Apple. La nueva regla alcanza esa cifra con mayor frecuencia en los históricos y conserva una parte de la posición para seguir operando.",i)
    pg.subtitulo(170,"Diez sorteos con 25 rondas cada uno")
    por = {r["nombre"]:r for r in banda("caja_diez_medias.csv")}
    filas = []
    for nombre in (SW, AMP, TOTAL, CAJA, RSW, REC):
        r = por[nombre]
        filas.append((LABEL[nombre],n(r["media"],2),n(r["mediana"],1),
                      n(r["meta15"],1),n(r["meta23"],1),n(r["bajo"],1)))
    pg.tabla(185, [112,91,85,72,72,73],["Estrategia","Media","Mediana¹","15.610+","23.000+","<10.000"],filas,(3,),25)
    pg.p(M,372,"¹ Promedio de las diez medianas. Las tres últimas columnas dan el número medio de cierres por tanda que cumplieron cada condición. Las ventanas de distintos sorteos pueden compartir sesiones.",size=9.3,leading=13.4,color=MUTED)
    pg.subtitulo(440,"Cuándo conviene cada versión")
    pg.p(M,455,"Para intentar alcanzar 15.610 elegiría Caja protegida. En nueve sorteos consiguió más cierres sobre la referencia que Amplitud y en uno empataron. Con la regla anterior se promediaron 5,2 aciertos de 25 y con la nueva, 7,6. Frente a SW1 también subió el promedio de cierres bajo 10.000, de 5 a 7,7.")
    pg.p(M,533,"Para buscar 23.000, la modificación que conserva la operativa de SW1 y reserva efectivo durante caídas profundas consiguió 1,9 cierres por tanda frente a 1,6 de SW1, con 5 pérdidas en ambas. Recarga encabezó la media de esta tabla, pero solo alcanzó los 23.000 en 1,6 rondas y fue la versión con más pérdidas.")
    pg.nota(651,"Qué puede defenderse ante la maestra","Los 15.610 corresponden a una ronda real concreta. En los históricos contamos los cierres que alcanzaron esa referencia. El ranking frente a los demás grupos depende del mercado y de lo que ellos consigan en esa misma ronda.")


def empresas(pg,i):
    tit(pg,"CINCO MERCADOS","Patrimonio medio por empresa",
        "Cada celda por empresa es la media aritmética de cinco intervalos sorteados. La última fila utiliza las 25 rondas. Todos los importes incluyen las comisiones y la valoración final de las acciones.",i)
    for j,t in enumerate(TANDAS):
        y = 166+j*195
        empresas={(r["mercado"],r["nombre"]):r for r in banda(f"caja_{t}_empresas.csv")}
        tot={r["nombre"]:r for r in banda(f"caja_{t}_resumen.csv")}
        filas=[]
        for m,et in (*MERCADOS.items(),("todos","25 rondas")):
            vals=[tot[k]["media"] if m=="todos" else empresas[m,k]["media"] for k in (SW,AMP,TOTAL,CAJA,REC)]
            filas.append((et,*[n(v,2) for v in vals]))
        pg.subtitulo(y, "Tanda "+t+("  ·  último sorteo" if t=="F" else ""))
        pg.tabla(y+12,[90,82,82,83,86,82],["Mercado","SW1","Amplitud","Cierre total","Caja prot.","Recarga"],filas,(5,),20)
    pg.p(M,742,"Una ronda de Apple en F elevó la media de las cinco ventanas a 352.507,60 con SW1 y a 28.501,80 con Caja protegida. En la página siguiente se muestran los cierres medianos y los aciertos.",size=9.3,leading=13,color=MUTED)


def comportamiento(pg,i):
    tit(pg,"METAS POR RONDA","Con qué frecuencia se llega",
        "Cada punto cuenta rondas que terminaron con 15.610 o más, después de ejecutar las órdenes y cobrar las comisiones. Se comparan exactamente los mismos precios dentro de cada sorteo.",i)
    xs = banda("caja_replicas_resumen.csv")
    ts = sorted(set(r["tanda"] for r in xs))
    mapa = {(r["tanda"],r["nombre"]):int(r["meta15"]) for r in xs}
    x0,x1,t0,t1 = M+25,W-M-12,196,343
    pg.texto(M,170,"Cierres sobre la referencia, de un máximo de 25",12,NAVY,True)
    def y(m): return H - (t1-(m-2)*(t1-t0)/10)
    def x(j): return x0 + j*(x1-x0)/9
    c=pg.c
    for k in (2,4,6,8,10,12):
        c.setStrokeColor(tinta(LINE)); c.setLineWidth(0.45); c.line(x0,y(k),x1,y(k))
        pg.texto(M+13,H-y(k)+3,str(k),8,MUTED,align="right")
    for nom,color in ((AMP,"#818A94"),(CAJA,TEAL)):
        pairs=[(x(j),y(mapa[t,nom])) for j,t in enumerate(ts)]
        c.setStrokeColor(tinta(color)); c.setLineWidth(1.8)
        for a,b in zip(pairs,pairs[1:]): c.line(*a,*b)
        c.setFillColor(tinta(color))
        for a,b in pairs: c.circle(a,b,3.15,fill=1,stroke=0)
    for j in range(10): pg.texto(x(j)+3,359,str(j+1),8.5,MUTED,align="right")
    pg.texto(M,380,"Amplitud",9.4,"#68727D",True)
    pg.texto(M+78,380,"Caja protegida",9.4,TEAL,True)
    pg.texto(W-M,380,"Sorteos en orden de semilla",8.6,MUTED,align="right")
    pg.subtitulo(423,"Tres tandas históricas")
    filas=[]
    for t in TANDAS:
        tabla={r["nombre"]:r for r in banda(f"caja_{t}_resumen.csv")}
        for nom in (SW,AMP,CAJA):
            v=tabla[nom]
            filas.append((f"{t}  ·  {LABEL[nom]}",n(v["mediana"]),v["meta15"],v["meta23"],v["bajo"]))
    pg.tabla(437,[158,100,83,83,81],["Tanda y estrategia","Mediana","15.610+","23.000+","<10.000"],filas,(2,5,8),22)
    pg.p(M,688,"D y E sirvieron para estudiar el cierre total. El diseño de Caja protegida y la semilla de F se fijaron antes de puntuar F. En F alcanzó siete veces la primera meta y una la segunda. Repitió la mediana de Amplitud y las siete pérdidas de capital.",size=10,leading=14.5)


def diagnostico(pg,i):
    tit(pg,"ATRIBUCIÓN","Qué explica la diferencia",
        "La media responde con fuerza a una sola trayectoria de precios. Las comparaciones emparejadas ayudan a separar ese efecto, el momento de la salida y el gasto en comisiones.",i)
    au=json.loads((OUT/"caja_auditoria.json").read_text())
    rs = {(r["clave"],r["nombre"]):r for r in banda("caja_F_rondas.csv")}
    clave=au["maximo_f"]
    tabla=[]
    for nom in (SW,AMP,TOTAL,CAJA,REC):
        tabla.append((LABEL[nom],n(rs[clave,nom]["patrimonio"]),n(au["f_sin_un_par"][nom],2),n(au["sin_uno"][nom]["meta15"])))
    pg.subtitulo(166,"El caso de Apple del 5 de marzo de 2025")
    pg.tabla(180,[128,109,141,127],["Estrategia","Ronda de Apple","Media F sin el par","15.610+ sin 1¹"],tabla,(3,),22)
    pg.p(M,330,"¹ La última columna cuenta los cierres sobre la referencia en las 228 observaciones de los diez sorteos cuyo precio SPI siempre fue superior a 1. Las rondas pueden repetirse parcialmente entre sorteos. Dentro de este subconjunto, Amplitud y Caja protegida promediaron 11.907,79 y 11.805,95.",size=9.6,leading=14,color=MUTED)
    pg.subtitulo(416,"La subida que SW1 dejó pasar en Apple de 2022")
    pg.p(M,430,"En la reconstrucción de julio de 2022, SW1 vendió sus primeras 52 acciones a 156. Amplitud conservó las 52 durante el máximo de 238. SW1 terminó en 11.383, mientras Amplitud y Caja protegida cerraron en 13.510. En la maestra, la fila del equipo terminó en 11.275 con SW1 y el grupo ganador en 15.610.")
    fees = leer("caja_comisiones.csv")
    grupos = []
    for t in TANDAS:
        el=[r for r in fees if r["tanda"]==t and r["nombre"]==CAJA]
        grupos.append(n(median(int(r["efecto"]) for r in el)))
    pg.p(M,507,"Al repetir la reconstrucción con comisión cero, SW1 mejoró en 56 y Caja protegida en 25. En D, E y F la mejora mediana de Caja protegida al eliminar la tarifa fue de "+", ".join(grupos[:-1])+" y "+grupos[-1]+". Las operaciones individuales pueden cambiar al variar la tarifa.")
    tech=[r for r in leer("techos_amplitud.csv") if r["tanda"] not in TANDAS]
    toc=sum(int(r["maximo"])>=23000 for r in tech); fin=sum(int(r["cierre"])>=23000 for r in tech)
    pg.nota(617,"El límite de cambiar solo la salida",f"En los diez sorteos Amplitud llegó a valer 23.000 en {toc} de {len(tech)} observaciones, y terminó por encima del umbral en {fin}. Para acercarse a 23.000 con frecuencia hace falta que las posiciones alcancen antes ese patrimonio. En E ninguna de sus 25 rondas tocó el objetivo.")


def metodo(pg,i):
    tit(pg,"PROTOCOLO","Fechas, precios y selección",
        "Desarrollo desde 2022 y comprobación en períodos posteriores. En cada ronda la FPGA recibe únicamente el byte de precio disponible en ese tick.",i)
    dirs=("reserva","confirmacion","confirmacion_f")
    filas=[]
    for t,d in zip(TANDAS,dirs):
        v=leer(d+"/sorteo25.csv")
        filas.append((t,v[0]["semilla"],min(r["inicio"][:10] for r in v),max(r["fin"][:10] for r in v)))
    pg.tabla(157,[88,134,142,141],["Sorteo","Semilla","Inicio más temprano","Fin más tardío"],filas,(2,),23)
    pg.p(M,273,"Cada mercado aporta cinco intervalos disjuntos de 52 sesiones, con exactamente 20.000 cierres de un minuto y volumen positivo. La caja empieza en 10.000 sin posiciones. Se ejecuta la orden al siguiente precio, con un máximo de 63 acciones y tarifa fija de 5 por cada compra o venta ejecutada.")
    pg.p(M,342,"La selección inicial comparó 90 configuraciones de compras por tramos, percentiles y cambios de dirección, y después 26 variantes de Amplitud en dos períodos hasta el 1 de febrero de 2024. También se comprobó un filtro que seguía una cartera virtual. El filtro y la recarga agresiva aportaron poca regularidad. Los parámetros de la regla con efectivo reservado se fijaron después de D y E.")
    ov=json.loads((OUT/"caja_auditoria.json").read_text())["solape"]
    pg.p(M,431,f"Las tandas D, E y F empiezan después del desarrollo. De 1.300 sesiones-empresa por tanda, D comparte {sum(ov['DE'].values())} con E y {sum(ov['DF'].values())} con F. E y F comparten {sum(ov['EF'].values())}. Las diez semillas adicionales van de 2026112602 a 2026112611. Se usaron cuatro archivos locales con revisiones fijas, formato Parquet, esquema y huellas SHA-256 comprobados.")
    pg.subtitulo(527,"Sensibilidad a la conversión de dólares a SPI")
    filas=[]
    for esc,lab in (("banda25","±25 %"),("banda50","±50 %")):
        tabla={r["nombre"]:r for r in banda("caja_diez_medias.csv",esc)}
        for nom in (AMP,CAJA):
            v=tabla[nom];filas.append((lab+"  ·  "+LABEL[nom],n(v["media"],2),n(v["meta15"],1),n(v["meta23"],1),n(v["bajo"],1)))
    pg.tabla(542,[177,90,84,81,73],["Banda y versión","Media","15.610+","23.000+","<10.000"],filas,(1,3),22)
    pg.p(M,674,"Ambas bandas usan el cierre anterior a la ventana como referencia conocida. Se redondea 128 + k × (precio/cierre previo − 1) y se limita a 1…255. El multiplicador k vale 508 o 254. La escala exacta de la maestra queda pendiente de una captura física. Las prácticas sirven exclusivamente para comprobar el funcionamiento.",size=9.7,leading=14)

    pg.p(M,744,'La familia de pivotes probada se inspira en la detección de giros desde el último extremo. <link href="https://www.olsendata.com/data_products/client_papers/papers/201206-DupuisOlsen-HFFinScaLawTraMod.pdf" color="#126E67">Dupuis y Olsen, Handbook of Exchange Rates (2012), cap. 20.</link>',size=9,leading=12.5,color=MUTED)


def firmware(pg,i):
    tit(pg,"FPGA ESCLAVA","Imagen y verificación",
        "Se compiló Caja protegida como imagen individual para la Go Board. El circuito conserva el procesador Espino RV32E, la interfaz SPI y la temporización del proyecto.",i)
    pg.subtitulo(168,"Del patrimonio observado al efectivo")
    pg.p(M,182,"Cuando caja más acciones por precio alcanza 16.000, la estrategia pide vender lo necesario para reunir 15.650 en efectivo. Confirma el dinero al ejecutarse la orden. Si el patrimonio llega a 23.500 intenta reservar 23.050. Puede operar con el excedente y mantiene el saldo confirmado incluso si la orden siguiente se ejecuta en el extremo del rango de precios.")
    nombres=[(TOTAL,"cierre_16000_amplitud"),(CAJA,"caja_protegida"),(REC,"ar_base_ruptura_reservar"),(RSW,"reservasw")]
    tabla=[]
    for k,dir_ in nombres:
        h=json.loads((OUT/"firmware"/dir_/"hardware.json").read_text())
        s=h["simulaciones"]
        tabla.append((LABEL[k],n(h["instrucciones"]),n(sum(x["ticks"] for x in s)),n(max(x["ciclos_max"] for x in s)),n(h["fmax_mhz"],2)))
    pg.tabla(277,[143,65,122,98,77],["Versión","Instr.","Ticks cotejados","Ciclos máx.","MHz"],tabla,(1,),24)
    hw=json.loads((OUT/"firmware/caja_protegida/hardware.json").read_text())
    pg.p(M,422,f"Caja protegida ocupa {hw['instrucciones']*4} bytes de programa y usa {n(hw['celdas'])} de {n(hw['capacidad'])} celdas. El reloj objetivo es de 25 MHz y el plazo de la prueba es de 2.262 ciclos por orden. En los diez vectores coincidieron el byte de orden, la caja y las acciones entre el modelo Python, el emulador y el testbench RTL.")
    pg.p(M,495,"La prueba incluye la práctica original, los cinco mercados, Apple de julio de 2022 y una ronda para cada reserva de efectivo. Caja protegida cerró la práctica técnica en 8.921. La imagen todavía requiere prueba física con la maestra.")
    pg.subtitulo(574,"Repetir desde la terminal de VS Code")
    pg.p(M,588,"Abrir la carpeta proyecto-4 y activar el entorno del proyecto. El primer comando reproduce F. El segundo recompila y verifica la imagen, sin programar la placa.")
    pg.texto(M,645,"python experiments/escalera/probar_caja.py F",10,TEAL,True)
    pg.texto(M,669,"python experiments/escalera/comprobar_fpga.py caja_protegida",10,TEAL,True)
    pg.p(M,694,"La imagen, el assembly y los registros están en evidence/competition/escalera/firmware/caja_protegida/. La ejecución se verificó en macOS. Los archivos de resultados incluyen el patrimonio, las comisiones, las operaciones, la caída desde el máximo y comprar y mantener para cada ronda.",size=9.7,leading=14,color=MUTED)


def construir(base, salida):
    if sha256(base.read_bytes()).hexdigest()!="5e6db767fb3c70eec003b1858cf1207aff35d7b5c0bb4c787f19264ebb160f3f":
        raise ValueError("La base debe ser la revisión de 48 páginas previa a este anexo.")
    ant=PdfReader(str(base),strict=True)
    buf=BytesIO()
    c=canvas.Canvas(buf,pagesize=(W,H),pageCompression=1)
    pg=Pagina(c)
    fun=(indicadores,empresas,comportamiento,diagnostico,metodo,firmware)
    for i,f in enumerate(fun,len(ant.pages)+1):
        f(pg,i); c.showPage()
    c.save()
    buf.seek(0)
    w=PdfWriter(clone_from=ant)
    w.append(PdfReader(buf),import_outline=False)
    salida.parent.mkdir(exist_ok=True,parents=True)
    temp=salida.with_suffix(".tmp")
    w.write(temp)
    doc=PdfReader(temp,strict=True)
    assert len(ant.pages)==48 and len(doc.pages)==54
    for a,b in zip(ant.pages,doc.pages):
        assert a.extract_text()==b.extract_text() and a.get_contents().get_data()==b.get_contents().get_data()
    assert all("UAndes" in p.extract_text() for p in doc.pages[48:])
    temp.replace(salida)
    print("54 páginas. Las 48 anteriores preservan el texto y el contenido gráfico.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("salida",type=Path)
    a=p.parse_args()
    construir(a.base,a.salida)
