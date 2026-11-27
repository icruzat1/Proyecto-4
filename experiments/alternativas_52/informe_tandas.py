"""Añade las dos tandas de 25 rondas al informe vigente y coteja todas sus páginas anteriores."""
import argparse
import csv
from io import BytesIO
import json
from pathlib import Path
import sys

from pypdf import PdfReader,PdfWriter
from reportlab.pdfgen import canvas

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.ancla_cierre.informe import Pagina,M,W,H,WIDTH,TEAL,NAVY,MUTED

OUT=ROOT/"evidence/competition/alternativas_52"
BUILD=ROOT/"build/alternativas_52"
FECHA="25 NOV 2026"
NOMBRES={"SW1":"Ancla SW1","nucleo":"Ancla con núcleo","reserva_profunda":"Reserva profunda",
         "rango256_coste":"Rango","tabla1024_lenta":"Tabla aprendida","inventario256":"Inventario en octavos",
         "lotes64":"Tres lotes","continuo_apertura":"Inventario continuo","giro8":"Giro porcentual",
         "expertos4096":"Tres carteras virtuales","canal4":"Ruptura del canal","ancla_pct":"Ancla porcentual"}
EMPRESAS={"NFLX":"Netflix","AAPL":"Apple","TSLA":"Tesla","AMD":"AMD","META":"Meta"}
CUATRO=("SW1","reserva_profunda","rango256_coste","nucleo")


def n(x,d=0):
    s=f"{float(x):,.{d}f}".replace(",","_").replace(".",",").replace("_",".")
    return s.rstrip("0").rstrip(",") if d else s


def leer(p):
    with p.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def por_nombre(p,esc="banda25"):
    return {r["nombre"]:r for r in leer(p) if r["escala"]==esc}


def titulo(pg,num,seccion,frase,descripcion):
    pg.titulo(seccion,frase,descripcion,num,fecha=FECHA)


def primarias(pg,num):
    titulo(pg,num,"COMPETENCIA","Dos sorteos de 25 rondas",
        "Cada tanda contiene cinco rondas de Netflix, Apple, Tesla, AMD y Meta. Todas empiezan con 10.000. Se compara la misma secuencia de 20.000 precios para cada estrategia.")
    a=por_nombre(OUT/"cuatro_resumen.csv")
    a["tabla1024_lenta"]=por_nombre(OUT/"resumen_reserva.csv")["tabla1024_lenta"]
    b=por_nombre(OUT/"confirmacion/cuatro_resumen.csv")
    def tabla(y,rs,ns):
        filas=[]
        for nom in ns:
            v=rs[nom]
            filas.append((NOMBRES[nom],n(v["media"],2),n(v["mediana"]),v["meta15"],v["meta23"],v["bajo"]))
        return pg.tabla(y,[137,81,76,70,68,73],["Estrategia","Media","Mediana","15.610+","23.000+","Bajo 10.000"],filas,(0,),21)
    pg.subtitulo(167,"Primeras 25 rondas · banda ±25 %")
    fin=tabla(180,a,(*CUATRO,"tabla1024_lenta"))
    pg.p(M,fin+9,"La tabla aprendida fue la candidata elegida antes del sorteo. Rango y Reserva eran finalistas predefinidas. La variante con núcleo se formuló posteriormente.",size=9.4,leading=13,color=MUTED)
    pg.subtitulo(380,"Otras 25 rondas · mismas reglas y parámetros")
    fin=tabla(392,b,CUATRO)
    pg.p(M,fin+9,"Dentro de cada empresa, las fechas de las dos tandas son disjuntas. En la segunda se evaluaron las tres alternativas de interés contra Ancla original.",size=9.4,leading=13,color=MUTED)
    pg.subtitulo(566,"Qué llevaría a la competencia")
    pg.p(M,580,"Mantendría Ancla SW1 como opción principal. Si la prioridad es superar el cierre observado del ganador de Apple, Rango es la alternativa agresiva. Alcanzó 15.610 en 13 de 50 rondas, frente a 9 de Ancla. También cerró bajo 10.000 en 21, frente a 14. En Rango subió la frecuencia de los dos extremos.")
    pg.nota(682,"Cuándo preferir Reserva profunda",
            "Para proteger el capital inicial, Reserva tuvo 9 pérdidas en 50 rondas, frente a 14 de Ancla. Ambas llegaron 9 veces a 15.610 y 4 veces a 23.000. La selección depende del objetivo de la competencia.")


def empresas(pg,num):
    titulo(pg,num,"PROMEDIOS","Media por empresa","Cada celda es el promedio aritmético del patrimonio final de cinco rondas. La última fila da el mismo peso a cada empresa. Importes después de comisiones.")
    for j,(dir_,label,y) in enumerate([(OUT,"Primer sorteo",171),(OUT/"confirmacion","Segundo sorteo",419)]):
        empresas={(x["mercado"],x["nombre"]):x for x in leer(dir_/"cuatro_empresas.csv") if x["escala"]=="banda25"}
        todos=por_nombre(dir_/"cuatro_resumen.csv")
        claves=CUATRO
        anchos=[87,109,107,96,106]
        encabezado=["Mercado","Ancla SW1","Reserva","Rango","Ancla núcleo"]
        if j==0:
            principal="tabla1024_lenta"
            claves=(*CUATRO,principal)
            empresas.update({(v["mercado"],principal):v for v in leer(OUT/"empresas_reserva.csv")
                             if v["nombre"]==principal and v["escala"]=="banda25"})
            todos[principal]=por_nombre(OUT/"resumen_reserva.csv")[principal]
            anchos=[69,92,85,83,85,91]
            encabezado=["Mercado","SW1","Reserva","Rango","Núcleo","Tabla"]
        filas=[(nombre,*(n(empresas[emp,k]["media"],1) for k in claves)) for emp,nombre in EMPRESAS.items()]
        filas.append(("25 rondas",*(n(todos[k]["media"],2) for k in claves)))
        pg.subtitulo(y,label)
        end=pg.tabla(y+13,anchos,encabezado,filas,(5,),22)
        if not j:
            pg.p(M,end+10,"AMD y Meta aportan dos cierres excepcionales de SW1, 784.659 y 624.626. Juntos representan el 84,0 % de la suma de los patrimonios del primer sorteo.",size=9.6,leading=14,color=MUTED)
    pg.nota(646,"Qué esperar de los importes altos",
            "En el segundo sorteo, Reserva cerró una ronda de Tesla en 1.177.888. Las medias conservan todos los resultados. Como referencia adicional, las medianas del segundo sorteo fueron 11.150 con Ancla, 11.752 con Reserva y 10.682 con Rango.")


def apple(pg,num):
    titulo(pg,num,"MAESTRA Y SIMULACIÓN","Cuándo quedó en caja Ancla",
           "Reconstrucción de Apple desde el 12 de julio de 2022. Las franjas verdes muestran los ticks en que Ancla tuvo acciones. El gráfico inferior compara su patrimonio con comprar al inicio y mantener.")
    pg.c.drawImage(str(BUILD/"apple_julio.png"),M,H-447,width=WIDTH,height=276,mask="auto")
    pg.subtitulo(474,"Vendió a 156 y llegó al máximo sin acciones")
    pg.p(M,489,"Ancla cerró su primera posición en el tick 2.353. El precio alcanzó 238 en el tick 10.388 y la siguiente compra llegó en el 13.207. En total pasó 15.804 de los 20.000 ticks sin acciones. Conservar un núcleo de 18 acciones en el máximo redujo el tiempo en caja a 3.858 ticks, pero el cierre solo subió de 11.383 a 11.402.")
    pg.subtitulo(590,"La comisión explica 56 puntos en esta reconstrucción")
    pg.p(M,605,"Con tarifa de 5, Ancla pagó 55 en 11 órdenes. Al repetir desde cero con tarifa cero hizo 9 órdenes y cerró en 11.439. En las primeras 25 rondas la comisión mediana fue 40 y el cambio mediano del patrimonio al eliminar la tarifa fue +46.")
    pg.nota(686,"Cómo leer la comparación física",
            "La fila del equipo marcaba 9.772 el día 50 y cerró en 11.275, frente a 15.610 del ganador. El punto de inicio SPI deducible de la foto es 112 y el de la reconstrucción es 134. La diferencia de cierre de 108 no valida toda la trayectoria.")


def familias(pg,num):
    titulo(pg,num,"DISEÑO Y VALIDACIÓN","Qué se probó antes del sorteo",
           "Se contrastaron 35 configuraciones de nueve familias nuevas y dos controles. La tabla resume los nueve finalistas y Ancla original sobre las mismas primeras 25 rondas.")
    tabla=por_nombre(OUT/"resumen_reserva.csv")
    nombres=["SW1","tabla1024_lenta","reserva_profunda","rango256_coste","giro8","expertos4096","canal4",
             "continuo_apertura","inventario256","lotes64"]
    filas=[]
    for k in nombres:
        v=tabla[k]
        filas.append((NOMBRES[k],n(v["mediana"]),v["meta15"],v["meta23"],v["bajo"],n(v["comision_mediana"])))
    end=pg.tabla(163,[154,76,62,64,74,75],["Estrategia","Mediana","15.610+","23.000+","Pérdidas","Tarifa med."],filas,(1,),20)
    pg.p(M,end+9,"El otro control, Ancla porcentual, cerró con mediana 11.725. Alcanzó 15.610 en cinco rondas y terminó bajo 10.000 en siete. La tarifa mediana es el total pagado por ronda.",size=9.2,leading=13.4,color=MUTED)
    pg.subtitulo(466,"Cómo se eligieron los parámetros")
    pg.p(M,481,"Las 34 ventanas de desarrollo empezaron en 2022 o 2023 y terminaron antes de 2024. La puntuación sumó las frecuencias de alcanzar 15.610 y 23.000 y restó la de perder capital. Empresas y escalas causales pesaron por igual. En la tabla aprendida se excluyó del ajuste la empresa puntuada durante el desarrollo.")
    pg.subtitulo(586,"Por qué la tabla aprendida quedó fuera de la recomendación")
    pg.p(M,601,"La regla solo tomó posición en tres de las primeras 25 rondas. Evitar pérdidas la favoreció en la selección. Su mediana fue 10.000 y en la banda ±50 % las 25 rondas cerraron en caja. Tres carteras virtuales con selección por rentabilidad reciente tampoco mejoraron la mediana de SW1.")
    pg.p(M,704,"El inventario adapta el rebalanceo de Perold y Sharpe (1988). Se ensayaron tanto ruptura de un canal de máximos y mínimos previos como reversión dentro de él. Giro usa cambios direccionales medidos desde un extremo anterior. Las fuentes figuran en la página de metodología.",size=9.5,leading=13.6,color=MUTED)


def hardware(pg,num):
    titulo(pg,num,"PROCESADOR Y PROTOCOLO","La base del curso y Proyecto 4",
           "Se compiló el mismo firmware en las dos bases y se usó el testbench entregado, con 20.000 precios y el período más exigente de 100 microsegundos.")
    datos=json.loads((OUT/"bases_con_candidata.json").read_text())
    filas=[]
    for s,label in (("practica","Práctica"),("AAPL_20220712_1024","Apple, julio 2022")):
        for n_ in ("SW1","rango256_coste"):
            par=[e for e in datos["simulaciones"] if e["serie"]==s and e["modelo"]==n_]
            assert len(par)==2 and par[0]["sha_traza"]==par[1]["sha_traza"]
            filas.append((label,NOMBRES[n_],n(par[0]["patrimonio"]),n(par[1]["patrimonio"]),str(par[0]["ciclos"])+" / "+str(par[1]["ciclos"])))
    pg.tabla(165,[111,99,88,89,118],["Serie","Programa","Curso","Proyecto","Ciclos curso / P4"],filas,paso=25)
    pg.p(M,304,"Las dos bases entregaron los mismos bytes, caja, acciones y patrimonio en cada tick de las cuatro parejas. Todos los ensayos aprobaron 4/4 verificaciones del banco original. La capacidad disponible es 2.262 ciclos por decisión.",size=9.8,leading=14.5,color=MUTED)
    pg.subtitulo(390,"Rango en el Espino actual")
    hw=json.loads((OUT/"firmware_rango/hardware.json").read_text())
    pg.p(M,405,f"El firmware de Rango usa {hw['instrucciones']} instrucciones y ocupa {n(hw['celdas'])} de {n(hw['capacidad'])} celdas lógicas. El ruteo estimó {n(hw['fmax_mhz'],2)} MHz frente a un objetivo de 25 MHz. En la práctica y cinco históricos, el ensamblador emulado, el RTL y la referencia Python coincidieron durante 120.000 ticks. El peor tiempo fue de 511 ciclos.")
    pg.subtitulo(507,"Protección anterior de Ancla")
    pg.p(M,522,"La variante de seis señales con salida al retroceder 1/16 desde el máximo también se verificó en 140.000 ticks, con 210 instrucciones y un máximo de 483 ciclos. En su panel auxiliar de 35 rondas igualó las siete llegadas de SW1 a 15.610 y pasó de siete a diez pérdidas. Se conserva como antecedente técnico.")
    pg.nota(637,"Decisión de arquitectura",
            "Mantendría la base actual. Bajo el protocolo normal, cambiar a la original produjo las mismas decisiones y los mismos ciclos en los casos ensayados. Un procesador ya cumple el plazo con margen. Estas pruebas son de simulación y ruteo. El selector instalado sigue con su imagen anterior.")


def metodo(pg,num):
    titulo(pg,num,"MÉTODO Y FUENTES","Cómo interpretar los históricos",
           "Las prácticas entregadas verifican el firmware y el protocolo. Los indicadores de rendimiento de estas páginas usan únicamente los cinco mercados del proyecto.")
    pg.subtitulo(165,"Sorteo y límite de 20.000 ticks")
    pg.p(M,181,"Se eligieron al azar cinco intervalos sin superposición por empresa. Cada uno contiene 20.000 cierres de un minuto con volumen positivo, dentro del horario regular y repartidos entre 52 sesiones bursátiles consecutivas. Se sortearon fechas y hora de inicio antes de evaluar. No se repiten precios para completar ventanas.")
    pg.p(M,263,"La primera tanda usa la semilla 2026112501 y empieza desde 2024, después del desarrollo. La segunda usa 2026112502, admite inicios desde 2022 y excluye cada sesión de la primera para esa empresa y la reconstrucción usada en Apple. En 22 y 21 ventanas, respectivamente, hay días presentes en investigaciones auxiliares anteriores.")
    pg.subtitulo(354,"Sensibilidad a la escala del precio")
    p1=por_nombre(OUT/"cuatro_resumen.csv","banda50")
    p2=por_nombre(OUT/"confirmacion/cuatro_resumen.csv","banda50")
    filas=[(NOMBRES[k],n(p1[k]["media"],2),n(p2[k]["media"],2),
            p1[k]["meta15"]+" / "+p2[k]["meta15"],p1[k]["meta23"]+" / "+p2[k]["meta23"]) for k in CUATRO]
    fin=pg.tabla(369,[137,94,95,89,90],["Banda ±50 %","Media 1","Media 2","15.610+  1/2","23.000+  1/2"],filas,paso=21)
    pg.p(M,fin+10,"En cada banda se toma como referencia el último cierre de la sesión anterior. La cotización se convierte en un byte de 1 a 255. En la banda ±25 %, AMD y Meta pasaron 523 y 6.986 ticks en 1 en las dos rondas extremas del primer sorteo. Excluyendo solo esas dos para medir sensibilidad, la media de Ancla fue 11.659,83 en las otras 23. La escala real exacta de la maestra sigue abierta.",size=9.9,leading=14.5)
    pg.subtitulo(595,"Origen de los datos y comprobaciones")
    pg.p(M,610,"Apple y Netflix proceden del panel público de SabineRiffel/Project-Trading. Para Tesla, AMD y Meta se usaron tablas Parquet de syncster-data/historical-market-data. Se cotejaron las huellas, el formato y los campos esperados antes de leer precios. Para el ZIP público de nic0villegasc/pochoco_soc se revisaron las 28 entradas y sus CRC, y se utilizaron solo los doce archivos HDL. Se emplearon herramientas instaladas. Es una revisión de integridad y contenido.")
    pg.p(M,704,'Referencias de diseño · <link href="https://rpc.cfainstitute.org/research/financial-analysts-journal/1988/dynamic-strategies-for-asset-allocation" color="#126E67">Perold y Sharpe, Dynamic Strategies for Asset Allocation</link> · <link href="https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/price-channels" color="#126E67">StockCharts, Price Channels</link> · <link href="https://doi.org/10.5018/economics-ejournal.ja.2012-36" color="#126E67">Aloud y colaboradores, A Directional-Change Event Approach</link>. Los umbrales se formularon para el simulador del curso.',size=9.5,leading=13.7,color=MUTED)


def detalle(pg,num,segunda):
    d=OUT/"confirmacion" if segunda else OUT
    nom="segundo" if segunda else "primer"
    c=json.loads((OUT/"comparacion_tandas.json").read_text())["segunda" if segunda else "primera"]
    titulo(pg,num,"DETALLE POR RONDA","Las 25 rondas del "+nom+" sorteo",
           "Patrimonio final neto en banda ±25 %. Las fechas indican primera y última sesión, inclusive. Cada fila tiene 20.000 observaciones y arranque en frío.")
    rs={(r["clave"],r["nombre"]):r for r in leer(d/"comparacion_cuatro.csv") if r["escala"]=="banda25"}
    fechas=sorted(leer(d/"sorteo25.csv"),key=lambda r:(list(EMPRESAS).index(r["mercado"]),r["inicio"]))
    filas=[]
    for r in fechas:
        intervalo=r["inicio"][:10][2:]+" / "+r["fin"][:10][2:]
        filas.append((r["mercado"],intervalo,*(n(rs[r["clave"],k]["patrimonio"]) for k in CUATRO)))
    end=pg.tabla(161,[65,129,78,78,74,81],["Empresa","Inicio / fin (AA-MM-DD)","SW1","Reserva","Rango","Núcleo"],filas,paso=19)
    pg.p(M,end+13,"Semilla "+c["semilla"]+". Cada estrategia recibió 500.000 observaciones en esta tanda. Para reproducir el orden exacto, los manifiestos sorteo25.csv conservan la hora en Nueva York y la huella de cada serie.",size=9.8,leading=14,color=MUTED)


def construir(base,destino):
    anterior=PdfReader(str(base),strict=True)
    if any("Las 25 rondas del segundo sorteo" in p.extract_text() for p in anterior.pages):
        raise ValueError("Este anexo ya está incluido.")
    b=BytesIO()
    dibujo=canvas.Canvas(b,pagesize=(W,H),pageCompression=1)
    p=Pagina(dibujo)
    paginas=(primarias,empresas,apple,familias,hardware,metodo,
             lambda pg,num:detalle(pg,num,False),lambda pg,num:detalle(pg,num,True))
    for i,func in enumerate(paginas,1):
        func(p,len(anterior.pages)+i)
        dibujo.showPage()
    dibujo.save()
    b.seek(0)
    writer=PdfWriter(clone_from=anterior)
    writer.append(PdfReader(b),import_outline=False)
    temp=destino.with_suffix(".tmp")
    with temp.open("wb") as f:
        writer.write(f)
    terminado=PdfReader(str(temp),strict=True)
    assert len(terminado.pages)==len(anterior.pages)+len(paginas)
    for a,c in zip(anterior.pages,terminado.pages):
        assert a.get_contents().get_data()==c.get_contents().get_data() and a.extract_text()==c.extract_text()
    for page in list(terminado.pages)[-8:]:
        assert "UAndes" in page.extract_text()
    temp.replace(destino)
    print(f"{len(anterior.pages)} páginas conservadas, {len(terminado.pages)} finales")

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base",type=Path)
    cli.add_argument("salida",type=Path)
    a=cli.parse_args()
    construir(a.base,a.salida)
