"""Ensambla, coteja el SoC, sintetiza y rutea la candidata sin acceder a la placa."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from candidato import AnclaCierre, ROOT
from firmware import generar
sys.path.insert(0, str(ROOT / 'tools'))
from assemble import assemble
from emulate import Machine
from project import cells_model, suite_root, tool

BUILD = ROOT / 'build/ancla_cierre'
OUT = ROOT / 'evidence/competition/ancla_cierre'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def ejecutar(args, cwd, log):
    env = os.environ.copy()
    if suite_root():
        env['PATH'] = str(suite_root() / 'bin') + os.pathsep + env.get('PATH', '')
    with log.open('w', encoding='utf-8') as fd:
        done = subprocess.run([str(s) for s in args], cwd=cwd, env=env,
                              stdout=fd, stderr=subprocess.STDOUT)
    if done.returncode:
        raise RuntimeError(log.read_text(errors='replace')[-2200:])
    return log.read_text(errors='replace')


def cargar():
    def leer(path, col):
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        assert [int(r['tick']) for r in rows] == list(range(20000))
        return bytes(int(r[col]) for r in rows)
    oficial = leer(ROOT / 'tb/practica.csv', 'price')
    assert digest(oficial) == '1f0e504e7e88e77180a625146a14e5e15f114193eb63840219ecca6226573113'
    amd = leer(OUT.parent / 'amd_2022_enero/precios_AMD_3ene2022_20000_ticks.csv', 'inicio128_banda25')
    return {'practica': oficial, 'amd_25': amd}


def verificar_serie(folder, binario, nombre, precios, words, fabrica=AnclaCierre, destino=OUT,
                    registrar_cierres=True):
    sub = folder / nombre
    sub.mkdir(exist_ok=True)
    shutil.copyfile(folder / 'trade.hex', sub / 'trade.hex')
    with (sub / 'serie.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(('tick','price'))
        writer.writerows(enumerate(precios))
    salida = ejecutar([binario], sub, sub / 'sim.log')
    if 'Testbenchs aprobados: 5/5' not in salida or 'FAIL' in salida:
        raise RuntimeError(salida)
    def filas(archivo):
        with (sub / archivo).open(newline='') as f:
            return list(csv.DictReader(f))
    dec, comp, tiempos = (filas(f) for f in ('decisiones.csv','computed.csv','timing.csv'))
    assert len(dec) == len(comp) == len(tiempos) == len(precios)
    trader, machine = fabrica(), Machine(words, 'baseline')
    tape = bytearray()
    eventos = []
    for i, p in enumerate(precios):
        previa = trader.pending
        if registrar_cierres:
            old = trader.intentos, trader.fallidos, trader.terminado
        nueva = trader.receive(p)
        a = trader.account
        instruccion, _ = machine.receive(p)
        d, c = dec[i], comp[i]
        want = (i, p, previa, a.cash, a.shares, a.cash+p*a.shares, i, nueva)
        got = (int(d['tick']),int(d['precio']),int(d['decision'],16),int(d['caja']),
               int(d['acciones']),int(d['patrimonio']),int(c['tick']),int(c['next_decision'],16))
        if got != want or (instruccion,machine.reg[2],machine.reg[3]) != (nueva,a.cash,a.shares):
            raise RuntimeError(f'{nombre} tick {i}: {got} / {want} / RV32E {instruccion}')
        if registrar_cierres and old != (trader.intentos,trader.fallidos,trader.terminado):
            eventos.append(dict(tick=i,precio=p,caja=a.cash,acciones=a.shares,
                                intentos=trader.intentos,fallidos=trader.fallidos,confirmado=trader.terminado))
        tape.append(nueva)
    pico = max(int(t['latency_cycles']) for t in tiempos)
    assert pico < 2262
    shutil.copyfile(sub / 'sim.log', destino / ('rtl_' + nombre + '.log'))
    return dict(serie=nombre,ticks=len(tape),patrimonio=got[5],ordenes=a.orders,
                ciclos_max=pico,plazo_ciclos=2262,verificacion='5/5, bytes y carteras por tick',
                sha_precios=digest(precios),sha_ordenes=digest(tape),eventos=eventos)


def verificar_programa(generador, compilacion, evidencia, fabrica, series, esperados, archivo_binario,
                       *, registrar_cierres=True, inicio_datos=1024):
    compilacion.mkdir(parents=True, exist_ok=True)
    evidencia.mkdir(parents=True, exist_ok=True)
    source = generador()
    words = assemble(source)
    assert 4 * len(words) <= inicio_datos <= 2048 and inicio_datos % 4 == 0
    (compilacion / 'trader.s').write_text(source,encoding='utf-8')
    (compilacion / 'trade.hex').write_text('\n'.join(words+['00000000']*(512-len(words)))+'\n',encoding='ascii')
    rel = compilacion.relative_to(ROOT).as_posix()
    sources = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').rglob('*.v'))
    rtl_hash = {f:digest((ROOT/f).read_bytes()) for f in sources + ['tb/tb_proyecto_4.sv','goboard.pcf']}
    synthesis = f'read_verilog -D P4_MEMFILE="{rel}/trade.hex" ' + ' '.join(sources)
    synthesis += f'; synth_ice40 -top trade_top -json {rel}/net.json; stat'
    ejecutar([tool('yosys'),'-p',synthesis],ROOT,compilacion/'sintesis.log')
    route = ejecutar([tool('nextpnr-ice40'),'--hx1k','--package','vq100','--freq','25','--seed','1',
                      '--json',rel+'/net.json','--pcf','goboard.pcf','--asc',rel+'/trade.asc'],ROOT,compilacion/'ruteo.log')
    lc = re.search(r'ICESTORM_LC:\s+(\d+)/\s*(\d+)', route)
    fmax = float(re.findall(r'Max frequency for clock .*?: ([\d.]+) MHz',route)[-1])
    assert fmax >= 25 and lc
    ejecutar([tool('icepack'),compilacion/'trade.asc',compilacion/'trade.bin'],ROOT,compilacion/'empaquetado.log')
    result = dict(instrucciones=len(words),celdas=int(lc[1]),capacidad=int(lc[2]),fmax_mhz=fmax,
                  objetivo_mhz=25,bitstream_sha256=digest((compilacion/'trade.bin').read_bytes()),
                  assembly_sha256=digest(source.encode()),rtl_sha256=rtl_hash,simulaciones=[],placa_fisica=False)
    print('Ruteo',result['celdas'],fmax,flush=True)
    with tempfile.TemporaryDirectory(prefix='trader_cierre_rtl_') as obj:
        ejecutar([tool('verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_proyecto_4',
                  '--Mdir',obj,'-GNTICKS=20000','-GPERIODO_NS=100000','-GPROGRAMA="trade.hex"',
                  '-GSERIE="serie.csv"','-GOUTDIR="."',cells_model(),*sources,'tb/tb_proyecto_4.sv'],
                 ROOT,compilacion/'compilacion.log')
        binary = Path(obj) / ('Vtb_proyecto_4.exe' if os.name == 'nt' else 'Vtb_proyecto_4')
        for nombre,precios in series.items():
            data = verificar_serie(compilacion,binary,nombre,precios,words,fabrica,evidencia,
                                   registrar_cierres)
            result['simulaciones'].append(data)
            print(nombre,data['patrimonio'],data['ciclos_max'],data['eventos'],flush=True)
    assert {x['serie']: x['patrimonio'] for x in result['simulaciones']} == esperados
    assert all(digest((ROOT/k).read_bytes()) == h for k,h in rtl_hash.items()) and generador()==source
    shutil.copyfile(compilacion/'trade.bin',evidencia/archivo_binario)
    (evidencia/'hardware.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result


def main():
    verificar_programa(generar, BUILD, OUT, AnclaCierre, cargar(), {'practica':11917, 'amd_25':27330},
                      'ancla_cierre_experimental.bin')


if __name__ == '__main__':
    main()
