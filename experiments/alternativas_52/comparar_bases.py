"""Contrasta el mismo firmware en la base del curso y en el proyecto con SPI normal."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

from modelos import ROOT, fabricar
from evaluacion import conocidas
sys.path.insert(0, str(ROOT / 'tools'))
from assemble import assemble
from project import cells_model, suite_root, tool

BUILD = ROOT / "build/alternativas_52/bases"
OUT = ROOT / "evidence/competition/alternativas_52"
REV = "33e8b5ae78faad7a9a36431d5ee8cf145e8573ec"
SHA_ZIP = "b56e4e48237727ea688874e2940e50f2be7a388b834b6b818804e734edde6694"
SHA_TB = "f83486755fe2b3de385a2bdc39c2f275b9dd690342fb4fc0391401706876f8f3"
CPU = ("alu", "controller", "core", "decoder", "id_stage", "if_stage", "load_store_unit", "register_file")
HDL = {"rtl/espino_core/espino_" + n + ".v" for n in CPU} | {
    "rtl/pochoco_" + n + ".v" for n in ("periph", "ram", "soc", "spi_slave")}
ENTRADAS = HDL | {".gitignore", "Makefile", "README.md", "goboard.pcf", "pochoco_soc.svg",
                 "sw/Makefile"} | {"sw/" + n + s for n in ("7seg","blink","buttons_leds") for s in (".hex",".s")}


def ejecutar(args, lugar, log):
    env = os.environ.copy()
    if suite_root():
        env["PATH"] = str(suite_root() / "bin") + os.pathsep + env.get("PATH", "")
    with log.open("w",encoding="utf-8") as f:
        proc = subprocess.run([str(arg) for arg in args],cwd=lugar,env=env,stdout=f,stderr=subprocess.STDOUT)
    salida=log.read_text(errors="replace")
    if proc.returncode:
        raise RuntimeError(salida[-2400:])
    return salida


def sha(data):
    return hashlib.sha256(data).hexdigest()


def revisar(archivo, extraer):
    if sha(archivo.read_bytes()) != SHA_ZIP:
        raise ValueError("El ZIP difiere de la copia revisada de la revisión indicada.")
    firmas = {}
    with zipfile.ZipFile(archivo) as z:
        if z.comment != REV.encode() or sum(i.file_size for i in z.infolist()) > 100000:
            raise ValueError("Metadatos inesperados.")
        prefijo = "pochoco_soc-" + REV + "/"
        nombres = set()
        for i in z.infolist():
            ruta = PurePosixPath(i.filename)
            if (ruta.is_absolute() or ".." in ruta.parts or not i.filename.startswith(prefijo)
                    or "\\" in i.filename or stat.S_ISLNK(i.external_attr >> 16) or i.flag_bits & 1
                    or i.filename in nombres):
                raise ValueError("Entrada no admisible en el ZIP.")
            nombres.add(i.filename)
            if i.is_dir():
                continue
            rel = i.filename[len(prefijo):]
            if rel not in ENTRADAS:
                raise ValueError("Archivo inesperado: " + rel)
            data = z.read(i)
            contenido = data.decode("utf-8")
            if "\x00" in contenido:
                raise ValueError("Contenido binario inesperado.")
            firmas[rel] = sha(data)
            if rel in HDL:
                directivas = set(re.findall(r"[`$][A-Za-z_][\w$]*", contenido))
                permitidas = {"$clog2","$readmemh"} if rel == "rtl/pochoco_ram.v" else set()
                if directivas != permitidas:
                    raise ValueError("Construcciones externas inesperadas en HDL.")
                path = extraer / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            if rel.endswith(".svg") and re.search(r"<(?:script|iframe|foreignObject)\b|\son\w+\s*=|\bhref\s*=",contenido,re.I):
                raise ValueError("Contenido activo en SVG.")
        if set(firmas) != ENTRADAS or z.testzip() is not None:
            raise ValueError("Inventario o CRC incorrectos.")
    return dict(revision=REV, sha256=SHA_ZIP, bytes=archivo.stat().st_size, entradas=len(nombres),
                origen="https://github.com/nic0villegasc/pochoco_soc/tree/"+REV,
                nombres_y_crc_validos=True, solo_doce_hdl_importados=True, huellas=firmas)


def ejecutar_banco(base, fuentes, banco, series, programas):
    resultados = []
    with tempfile.TemporaryDirectory(prefix="pochoco_bases_") as obj:
        ejecutar([tool("verilator"),"--binary","--timing","-Wno-fatal","--top-module","tb_proyecto_4",
                  "--Mdir",obj,cells_model(),*(p.relative_to(ROOT) for p in fuentes),banco.relative_to(ROOT)],
                 ROOT, BUILD / ("compilar_"+base+".log"))
        binario = Path(obj) / ("Vtb_proyecto_4.exe" if os.name=="nt" else "Vtb_proyecto_4")
        for nombre, precios in series.items():
            for modelo, programa in programas.items():
                lugar = BUILD/base/nombre/modelo
                lugar.mkdir(parents=True,exist_ok=True)
                (lugar/"trade.hex").write_text(programa,encoding="ascii")
                with (lugar/"serie.csv").open("w",newline="") as f:
                    w=csv.writer(f,lineterminator="\n")
                    w.writerow(("tick","price"))
                    w.writerows(enumerate(precios))
                log = ejecutar([binario],lugar,lugar/"sim.log")
                if "Testbenchs aprobados: 4/4" not in log or "FAIL" in log:
                    raise RuntimeError(log)
                trace=lugar/"decisiones.csv"
                bot=fabricar(modelo)
                with trace.open(newline="") as f:
                    filas=csv.DictReader(f)
                    for t,p in enumerate(precios):
                        dato=next(filas)
                        previa=bot.pending
                        bot.receive(p)
                        a=bot.account
                        arr=(int(dato["tick"]),int(dato["precio"]),int(dato["decision"],16),
                             int(dato["caja"]),int(dato["acciones"]),int(dato["patrimonio"]))
                        if arr != (t,p,previa,a.cash,a.shares,a.cash+p*a.shares):
                            raise AssertionError((base,nombre,modelo,t,arr))
                    assert next(filas,None) is None
                lat,plazo=map(int,re.search(r"Peor caso precio->decision:\s*(\d+) ciclos \(disponibles: (\d+)\)",log).groups())
                sal=dict(base=base,serie=nombre,modelo=modelo,ticks=len(precios),patrimonio=arr[-1],ordenes=a.orders,
                         ciclos=lat,plazo=plazo,sha_precios=sha(precios),sha_traza=sha(trace.read_bytes()),
                         sha_hex=sha(programa.encode()),banco="4/4")
                resultados.append(sal)
                print(base,nombre,modelo,arr[-1],lat,flush=True)
    return resultados


def main(zip_path, p2, nuevo):
    BUILD.mkdir(parents=True,exist_ok=True)
    origen=BUILD/"curso"
    integridad=revisar(zip_path,origen)
    if p2:
        integridad["p2_distintos"]=[r for r in sorted(HDL) if sha((p2/r).read_bytes())!=integridad["huellas"][r]]
    integridad["actual_distintos"]=[r for r in sorted(HDL) if sha((ROOT/r).read_bytes())!=integridad["huellas"][r]]
    original=(ROOT/"tb/original/tb_proyecto_4.sv").read_bytes()
    if sha(original)!=SHA_TB:
        raise ValueError("El testbench difiere del entregado por el curso.")
    banco=BUILD/"tb_proyecto_4.sv"
    copia=original.decode()
    for antes,despues in (('"sw/trade.hex"','"trade.hex"'),('"tb/practica.csv"','"serie.csv"'),
                          ("NTICKS     = 2000;","NTICKS     = 20000;")):
        assert copia.count(antes)==1
        copia=copia.replace(antes,despues)
    banco.write_text(copia,encoding="utf-8")
    with (ROOT/"tb/practica.csv").open(newline="") as f:
        series={"practica":bytes(int(v["price"]) for v in csv.DictReader(f))}
    assert sha(series["practica"])=="1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113"
    for _,m,px in conocidas():
        if m["escala"]=="banda25" and m["clave"].startswith("AAPL_20220712_"):
            series[m["clave"]]=px
    assert len(series)==2 and all(len(x)==20000 for x in series.values())
    programas={"SW1":ROOT/"sw/trade_ancla.s"}
    if nuevo:
        nombre, archivo=nuevo
        programas[nombre]=Path(archivo)
    imagenes={}
    for n,p in programas.items():
        words=assemble(p.read_text())
        assert len(words)<=256
        imagenes[n]="\n".join(words+["00000000"]*(512-len(words)))+"\n"
    ensayos=[]
    for base,raiz in (("curso",origen),("actual",ROOT)):
        ensayos.extend(ejecutar_banco(base,[raiz / r for r in sorted(HDL)],banco,series,imagenes))
    for serie in series:
        for n in programas:
            pareja=[e for e in ensayos if e["serie"]==serie and e["modelo"]==n]
            assert len(pareja)==2 and len({e["sha_traza"] for e in pareja})==1
    salida=dict(banco_original_sha256=SHA_TB,zip_curso=integridad,simulaciones=ensayos)
    destino=OUT/("bases_con_candidata.json" if nuevo else "bases.json")
    destino.write_text(json.dumps(salida,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip",type=Path)
    parser.add_argument("--p2",type=Path)
    parser.add_argument("--candidata",nargs=2,metavar=("MODELO","ASM"))
    args=parser.parse_args()
    main(args.zip,args.p2,args.candidata)
