"""Añade al PDF acumulativo los resultados medidos y conserva cada página previa."""
import argparse
import csv
from io import BytesIO
import json
from pathlib import Path
import sys

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from experiments.ancla_cierre.informe import Pagina,M,W,H,WIDTH,TEAL,MUTED
from experiments.alternativas_52.informe_tandas import n

OUT=ROOT/"evidence/competition/cosecha"
BUILD=ROOT/"build/cosecha"
AMP="amplitud_participar_4"
RET="retener_1_16"
OSC="osc_64_8_16_0"
EMPRESAS={"NFLX":"Netflix","AAPL":"Apple","TSLA":"Tesla","AMD":"AMD","META":"Meta"}
NOMBRES={"SW1":"Ancla SW1",RET:"Retención",OSC:"Oscilador",AMP:"Amplitud","rango256_coste":"Rango","reserva_profunda":"Reserva profunda"}
ETAPAS={"validacion_a":"A","validacion_b":"B","contraste_c":"C"}
PAREADAS="validacion_a+validacion_b"


def leer(nombre):
    with (OUT/nombre).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def titulo(pg,seccion,texto,bajada,i):
    pg.titulo(seccion,texto,bajada,i,fecha="25 NOV 2026")
    pg.rect(370,795,190,22,"#FFFFFF")
    pg.texto(W-M,811,"Históricos y firmware  /  "+str(i),8.5,MUTED,align="right")


def cifras(pg,i):
    titulo(pg,"RENDIMIENTO","Ancla por amplitud",
           "La nueva regla participa en recuperaciones y reduce posición al entrar en tendencia bajista. Se mide con el protocolo histórico del equipo. Todos los importes son patrimonios finales después de comisiones.",i)
    rs={(r["muestra"],r["nombre"]):r for r in leer("resumen_pareado.csv") if r["escala"]=="banda25"}
    filas=[]
    for e,letra in ETAPAS.items():
        for estrategia in ("SW1",AMP):
            r=rs[e,estrategia]
            filas.append((letra+" · "+NOMBRES[estrategia],n(r["media"],2),n(r["mediana"],1),r["meta15"],r["meta23"],r["perdida"]))
    pg.subtitulo(174,"Tres sorteos de 25 rondas")
    pg.tabla(189,[126,87,84,76,66,66],["Estrategia","Media","Mediana","15.610+","23.000+","<10.000"],filas,(1,3,5),25)
    pg.subtitulo(405,"Qué cambió en el resultado competitivo")
    pg.p(M,419,"En A y B, que no comparten sesiones, Amplitud superó los 15.610 en 14 de 50 rondas y SW1 en 3. La diferencia de medias fue +679,34 y la mediana subió de 11.434,50 a 12.629. Amplitud ganó 27 emparejamientos y perdió 23. Hubo 18 pérdidas de capital frente a 11 con SW1 y Amplitud perdió el único cierre de SW1 sobre 23.000.")
    pg.p(M,510,"El diseño de Amplitud se formuló después de estudiar A y B con otras reglas. El tercer sorteo se fijó antes de puntuar sus seis configuraciones. En C, Amplitud ganó 15 emparejamientos de 25. La media mejoró en 472 y la mediana en 1.188. Ambas llegaron cuatro veces a 15.610 y una a 23.000.")
    pg.nota(625,"Decisión para la maestra","Probaría Amplitud como opción agresiva junto a SW1. En B ganó frecuencia sobre 15.610 y mediana, pero perdió 650,56 de media y sumó seis cierres adicionales bajo 10.000. En C, aumentó el resultado típico y se mantuvo la frecuencia de los dos objetivos.")
    pg.p(M,743,"Las tasas de A y B describen esas 50 rondas. El tercer sorteo reutiliza parte de sus sesiones y se informa por separado.",size=9.1,leading=12.5,color=MUTED)


def empresas(pg,i):
    titulo(pg,"CINCO MERCADOS","Medias por empresa",
           "Cada cifra por empresa promedia cinco intervalos sorteados de 52 sesiones con 20.000 cierres reales. La última fila de cada tabla da igual peso a los cinco mercados. Banda principal de ±25 %.",i)
    rs={(r["muestra"],r["mercado"],r["nombre"]):float(r["media"]) for r in leer("medias_mercado.csv") if r["escala"]=="banda25"}
    total={(r["muestra"],r["nombre"]):float(r["media"]) for r in leer("resumen_pareado.csv") if r["escala"]=="banda25"}
    for j,(e,letra) in enumerate(ETAPAS.items()):
        y=170+j*196
        pg.subtitulo(y,"Tanda "+letra)
        lineas=[]
        for m,label in (*EMPRESAS.items(),("TOTAL","25 rondas")):
            a,b=(total[e,k] if m=="TOTAL" else rs[e,m,k] for k in ("SW1",AMP))
            lineas.append((label,n(a,2),n(b,2),("+" if b>a else "")+n(b-a,2)))
        pg.tabla(y+13,[111,123,147,124],["Mercado","Ancla SW1","Ancla por amplitud","Diferencia"],lineas,(5,),20)
    pg.p(M,739,"En C, la ronda de Meta con mayor cierre llegó a 69.049 con Amplitud y a 63.286 con SW1. Si se excluye ese mismo par, la mejora media de las otras 24 rondas fue 251,54.",size=9.6,leading=13.6,color=MUTED)


def apple(pg,i):
    titulo(pg,"APPLE · JULIO DE 2022","Cuándo convino tener acciones",
           "Reconstrucción histórica con apertura SPI 134. La emparejamos con SW1 en los mismos 20.000 ticks para aislar el efecto de las órdenes.",i)
    pg.c.drawImage(str(BUILD/"apple_amplitud.png"),M,H-410,width=WIDTH,height=258,mask="auto")
    pg.subtitulo(444,"Ambas compraron 52 acciones a 133")
    pg.p(M,457,"SW1 vendió las 52 a 156 en el tick 2.353. Amplitud las conservó durante el máximo de 238 en el tick 10.388, acumuló un patrimonio máximo de 15.455 y vendió la mitad a 175 y la otra mitad a 180. Durante la ronda pasó 4.606 ticks sin acciones, frente a 15.804 con SW1.")
    diag=json.loads((OUT/"diagnostico.json").read_text())["apple"]
    filas=[]
    for k in ("SW1",RET,OSC,AMP):
        x=diag[k]
        filas.append((NOMBRES[k],n(x["cierre"]),x["ordenes"],n(x["comision"]),n(x["sin_tarifa"])))
    pg.tabla(533,[117,92,83,89,124],["Estrategia","Cierre","Órdenes","Comisión","Cierre sin tarifa"],filas,(3,),22)
    pg.nota(670,"Qué explica los 2.127 adicionales","La diferencia entre estrategias siguió siendo 2.096 al repetir ambas con tarifa cero. En placa, el equipo comunicó un cierre de 11.275 y el ganador 15.610. El arranque estimado en la foto es 112. Los 13.510 de Amplitud corresponden a la reconstrucción.")


def comparaciones(pg,i):
    titulo(pg,"SELECCIÓN Y ROBUSTEZ","Cuánto cambia con la muestra",
           "La primera fase comparó 38 configuraciones de cuatro familias. La segunda eligió entre seis variantes de Amplitud. Ambas seleccionaron los parámetros en desarrollo.",i)
    pg.subtitulo(165,"A y B, con banda de ±25 %")
    rs={r["nombre"]:r for r in leer("resumen_pareado.csv") if r["muestra"]==PAREADAS and r["escala"]=="banda25"}
    filas=[]
    for k in ("SW1","rango256_coste","reserva_profunda",RET,OSC,AMP):
        v=rs[k]
        filas.append((NOMBRES[k],n(v["media"],2),n(v["mediana"],1),v["meta15"],v["meta23"],v["perdida"]))
    pg.tabla(180,[124,91,85,72,67,66],["Modelo","Media","Mediana","15.610+","23.000+","<10.000"],filas,(5,),21)
    pg.p(M,347,"El Oscilador fue la selección principal de la primera fase. Sumó 9 cierres sobre 15.610 y 19 pérdidas, con media inferior a SW1. Retención ofreció un cambio menor, con 5 cierres sobre 15.610 y 10 pérdidas. Los cierres de caja fija y la reserva creciente también se conservaron en los CSV.")
    pg.subtitulo(424,"Sensibilidad al convertir dólares a precios SPI")
    pg.p(M,439,"Con banda de ±50 % en A y B, Amplitud subió la media de 10.777,28 a 11.488,86 y pasó de cero a siete cierres sobre 15.610. La mediana bajó de 11.286 a 10.833,50 y hubo 20 pérdidas frente a 11. En C la media subió de 10.432,56 a 10.828,76, la mediana bajó de 11.166 a 10.929 y las pérdidas subieron de ocho a once.")
    pg.subtitulo(535,"Repetición de las 50 rondas del informe anterior")
    pa={r["nombre"]:r for r in leer("anteriores_resumen.csv") if r["escala"]=="banda25"}
    filas=[]
    for k in ("SW1",RET,OSC,AMP):
        x=pa[k]
        filas.append((NOMBRES[k],n(x["media"],2),n(x["mediana"],1),x["meta15"],x["meta23"],x["bajo"]))
    pg.tabla(551,[124,91,85,72,67,66],["Modelo","Media","Mediana","15.610+","23.000+","<10.000"],filas,(3,),20)
    pg.p(M,680,"Sobre esas mismas fechas, Amplitud y SW1 empataron en ambos objetivos y Amplitud tuvo cuatro pérdidas adicionales. Algunos cierres excepcionales dominan esas medias cuando el byte llega a 1. Las muestras se mantienen separadas para que los intervalos repetidos no inflen el número de pruebas.",size=10.2,leading=15)


def metodo(pg,i):
    titulo(pg,"DATOS Y MÉTODO","Qué se sorteó y cómo se decidió",
           "Los archivos guardan inicio y fin al minuto con zona de Nueva York, cierre de referencia, semilla y huellas de los precios. Se reutilizaron las fuentes locales verificadas.",i)
    filas=[]
    for etiqueta,nombre in (("Desarrollo","desarrollo"),("A","validacion_a"),("B","validacion_b"),("C","contraste_c")):
        rs=leer(nombre+"/sorteo25.csv")
        filas.append((etiqueta,min(r["inicio"][:10] for r in rs),max(r["fin"][:10] for r in rs),rs[0]["semilla"]))
    pg.tabla(166,[111,129,125,140],["Muestra","Primera sesión","Última sesión","Semilla"],filas,(3,),24)
    pg.p(M,306,"Se elige uniformemente un conjunto de cinco ventanas admisibles disjuntas por empresa y luego un minuto inicial al azar dentro de cada ventana. Se verifican 52 sesiones y 20.000 cierres con volumen positivo, sin añadir ni repetir ticks. El primer tramo de desarrollo se acotó por cobertura de Netflix antes de evaluar candidatas. No hay sesiones compartidas entre desarrollo, A y B.")
    pg.p(M,391,"C tampoco comparte sesiones con desarrollo. Coincide con A o B en 888 de 1.300 sesiones-empresa. Por empresa son 253 en Netflix, 199 en Apple, 144 en Tesla, 156 en AMD y 136 en Meta. Ninguna de las 25 ventanas de C repite exactamente la clave de A o B.")
    pg.subtitulo(478,"Modelo de ejecución y selección")
    pg.p(M,492,"El esclavo parte con 10.000 en caja, cero acciones e historial vacío. Una orden se ejecuta al precio del tick siguiente, hasta 63 acciones, con comisión fija de 5 por orden efectivamente ejecutada. El patrimonio final incorpora las acciones al último precio. Para la banda de ±25 % se calcula 128 + 508 × (precio/cierre previo − 1), se redondea y se limita a 1…255. La banda de ±50 % usa 254 como multiplicador. La conversión exacta de la maestra sigue abierta.")
    pg.p(M,595,"En desarrollo se limita la diferencia de saldo con SW1 a ±5.000 y se suman 1.500 por cada meta adicional de 15.610 o 23.000, restando 1.500 por una pérdida adicional. Las dos bandas causales tienen el mismo peso. En el primer ensayo el Oscilador obtuvo 375,34 puntos. En el segundo, Amplitud obtuvo 1.228,32. La selección quedó registrada antes de puntuar la tanda correspondiente.")
    pg.p(M,693,"Los cierres a un minuto proceden del panel de SabineRiffel/Project-Trading para Apple y Netflix y de syncster-data/historical-market-data para Tesla, AMD y Meta. Se verificaron formato, esquema y SHA-256 de los cuatro archivos antes de leer columnas de datos.",size=9.6,leading=14,color=MUTED)


def firmware(pg,i):
    titulo(pg,"IMPLEMENTACIÓN","Una CPU alcanza el plazo",
           "Ancla por amplitud se ejecuta en el Espino RV32E del proyecto. Usa el mismo circuito de la placa y una imagen independiente del selector.",i)
    pg.subtitulo(165,"Qué calcula el programa")
    pg.p(M,179,"Cada bloque de 256 ticks actualiza el recorrido observado, contando el cierre anterior, y dos medias de cierres. Su diferencia permite detectar una subida o una caída. Con una subida confirmada puede volver a comprar y conservar la posición. Al entrar en caída intenta vender la mitad. Durante la caída, las nuevas compras usan el saldo por encima de 7.000. El SPI entrega únicamente precios.")
    pg.p(M,260,'La medida se inspira en el rango verdadero de Wilder. El período, las entradas y las salidas se probaron en este proyecto. <link href="https://www.fidelity.com/learning-center/trading-investing/technical-analysis/technical-indicator-guide/atr" color="#126E67">Fidelity, Average True Range.</link>',size=9.6,leading=14,color=MUTED)
    fuentes={k:json.loads((OUT/k/"hardware.json").read_text()) for k in (RET,OSC,AMP)}
    assert len(fuentes[AMP]["simulaciones"])==8
    filas=[]
    for k,hw in fuentes.items():
        vals=hw["simulaciones"]
        filas.append((NOMBRES[k],hw["instrucciones"],n(sum(int(x["ticks"]) for x in vals)),
                      n(max(x["ciclos_max"] for x in vals)),n(hw["fmax_mhz"],2)))
    pg.tabla(313,[121,92,119,97,76],["Modelo","Instr.","Ticks cotejados","Ciclos máx.","MHz"],filas,(2,),25)
    hw=fuentes[AMP]
    mayor=max(hw["simulaciones"],key=lambda x:x["ciclos_max"])
    pg.p(M,434,f"Amplitud usó {n(hw['celdas'])} de {n(hw['capacidad'])} celdas y alcanzó {n(hw['fmax_mhz'],2)} MHz para un reloj objetivo de 25 MHz. El peor caso observado fue {n(mayor['ciclos_max'])} frente a un plazo de 2.262 ciclos. El programa ocupa {n(hw['instrucciones']*4)} bytes. La memoria de datos comienza en el byte 1.792. La misma CPU procesa señal, cartera y orden.")
    pg.p(M,522,"Se cotejaron las órdenes, la caja y las acciones en cada tick con Python, el emulador de instrucciones y el RTL. Para Amplitud se usaron la práctica original, un intervalo de cada mercado, la reconstrucción de Apple y la ventana de C con más ticks en el mínimo. En la práctica técnica terminó en 8.921. La prueba física de esta imagen está pendiente.")
    pg.subtitulo(622,"Repetir desde la terminal de VS Code")
    pg.p(M,638,"Desde la raíz de proyecto-4 y con el entorno del proyecto activo, estos comandos reproducen la tanda C y la verificación sin conectar la placa.")
    pg.texto(M,697,"python experiments/cosecha/medir_amplitud.py contraste_c",9.8,TEAL,True)
    pg.texto(M,719,"python experiments/cosecha/verificar.py amplitud_participar_4",9.8,TEAL,True)
    pg.p(M,743,"Ejecutado en macOS. El simulador RTL y la síntesis utilizan la cadena iCE40 del proyecto.",size=9.2,leading=13,color=MUTED)


def construir(base,destino):
    ant=PdfReader(str(base),strict=True)
    if any("Cuándo convino tener acciones" in (x.extract_text() or "") for x in ant.pages):
        raise ValueError("Este anexo ya forma parte del informe.")
    anexo=BytesIO()
    c=canvas.Canvas(anexo,pagesize=(W,H),pageCompression=1)
    pg=Pagina(c)
    funciones=(cifras,empresas,apple,comparaciones,metodo,firmware)
    for i,f in enumerate(funciones,1):
        f(pg,len(ant.pages)+i)
        c.showPage()
    c.save()
    anexo.seek(0)
    w=PdfWriter(clone_from=ant)
    w.append(PdfReader(anexo),import_outline=False)
    temporal=destino.with_suffix(".tmp")
    with temporal.open("wb") as out:
        w.write(out)
    nuevo=PdfReader(str(temporal),strict=True)
    assert len(nuevo.pages)==len(ant.pages)+len(funciones)
    for a,b in zip(ant.pages,nuevo.pages):
        assert a.get_contents().get_data()==b.get_contents().get_data() and a.extract_text()==b.extract_text()
    for pg in list(nuevo.pages)[-len(funciones):]:
        assert "UAndes" in pg.extract_text()
    temporal.replace(destino)
    print(len(ant.pages),"páginas previas conservadas;",len(nuevo.pages),"páginas en total")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("salida",type=Path)
    args=p.parse_args()
    construir(args.base,args.salida)
