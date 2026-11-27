"""Verifica P32 y prueba el SoC con Ancla / el selector, exclusivamente en build/.
Desde la raíz: python experiments/senales/hardware.py
Requiere OSS CAD Suite. No abre ningún programador ni dispositivo.
"""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
import tempfile
from observador import Filtro, Giro32, Observador, ROOT
sys.path.insert(0,str(ROOT/'tools'))
from assemble import assemble
from ancla import AnclaTrader
from comparar_practicas import leer_practica
from generar_selector3 import generar as selector
from project import cells_model, suite_root, tool

EXP=Path(__file__).resolve().parent
BUILD=ROOT/'build/senales_paralelas'
OUT=ROOT/'evidence/competition/senales_paralelas'


def run(args, log, strict=True):
    env=os.environ.copy()
    if suite_root():
        env['PATH']=str(suite_root()/'bin')+os.pathsep+env.get('PATH','')
    p=subprocess.run([str(v) for v in args],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,env=env)
    log.write_text(p.stdout,encoding='utf-8')
    if strict and p.returncode:
        raise RuntimeError(str(log)+'\n'+p.stdout[-1800:])
    return p.returncode,p.stdout


def unit():
    r=random.Random(5026)
    series=[leer_practica(),[1,255]*90,[255]*64+[1]*64,
        [128-(i%32) for i in range(160)]+[80+i%32 for i in range(160)],
        [r.randint(1,255) for _ in range(5000)]]
    path=BUILD/'vectors.txt';ct=0; ciclos=0
    with path.open('w') as f:
        for s in series:
            obs=Observador()
            f.write('0 0 0\n');ciclos+=1
            for i,p in enumerate(s):
                flags=obs.recibir(p)
                f.write(f'2 {p} {flags}\n');ct+=1;ciclos+=1
                if i%3==0:
                    f.write(f'1 {256-p} {flags}\n');ciclos+=1
    run([tool('iverilog'),'-g2012','-s','tb_p32','-o',BUILD/'unit.vvp',EXP/'p32.v',EXP/'tb_p32.sv'],BUILD/'unit_compile.log')
    _,log=run([tool('vvp'),BUILD/'unit.vvp','+VECTOR='+str(path.relative_to(ROOT))],OUT/'unit_p32.log')
    assert f'PASS {ciclos} ciclos comparados' in log
    return dict(precios=ct,ciclos=ciclos,reinicios=len(series))


def setup(modo):
    b=BUILD/modo;b.mkdir(exist_ok=True)
    if modo=='giro_sw':
        asm=(EXP/'giro32.s').read_text()
        words=assemble(asm)
        assert len(words)*4<=1024
        (b/'trade.hex').write_text('\n'.join(words+['00000000']*(512-len(words)))+'\n')
        return b,len(words)
    orig=(ROOT/'rtl/pochoco_spi_slave.v').read_text()
    marcador='  // PRICE latch'
    assert orig.count(marcador)==1
    orig=orig.replace(marcador,"""  wire [4:0] p32_flags;
  p32 observador(clk_i,rst_ni,byte_done,{rx_shift[6:0],mosi},p32_flags);
  // Solo exporta el veto. La lógica de señales que no lo afectan se puede eliminar.
  wire p32_veto = p32_flags[1] && !p32_flags[3];
"""+marcador)
    marcador='        REG_STATUS:'
    assert orig.count(marcador)==1
    orig=orig.replace(marcador,"        6'd3: rdata_o <= {31'b0,p32_veto};\n"+marcador)
    (b/'pochoco_spi_slave.v').write_text(orig)
    ancla=(ROOT/'sw/trade_ancla.s').read_text()
    asm=ancla if modo=='ancla' else selector(ancla,(ROOT/'sw/trade_swing30_v2.s').read_text(),(ROOT/'sw/trade_swing30_v3.s').read_text())
    # x9 es temporal en Ancla; en Swing x4 es temporal de magnitud, y x14 es temporal
    # pero x9 se conserva para algunos bucles. Guardar/restaurar x9 en ambos modos.
    # Solo se toca x13 si la estrategia intenta una compra vetada.
    pos=0
    def publicar(match):
        nonlocal pos
        pos+=1
        return f'''    sw x9, 1900(x0)
    andi x9, x13, 64
    beq x9, x0, p32_listo_{pos}
    lw x9, 12(x1)
    beq x9, x0, p32_listo_{pos}
    addi x13, x0, 0
p32_listo_{pos}:
    lw x9, 1900(x0)
    sw x13, 8(x1)'''
    asm=re.sub(r'^\s*sw\s+x13,\s*8\(x1\)[^\n]*$',publicar,asm,flags=re.M)
    assert pos==(1 if modo=='ancla' else 2),pos
    (b/'trader.s').write_text(asm)
    words=assemble(asm)
    assert len(words)*4 <= (1024 if modo=='ancla' else 1792)
    (b/'trade.hex').write_text('\n'.join(words+['00000000']*(512-len(words)))+'\n')
    return b,len(words)


def fuentes(b):
    if b.name=='giro_sw':
        return [p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'rtl').rglob('*.v'))]
    return [p.relative_to(ROOT).as_posix() for p in sorted((ROOT/'rtl').rglob('*.v')) if p.name!='pochoco_spi_slave.v']+[
        (b/'pochoco_spi_slave.v').relative_to(ROOT).as_posix(),(EXP/'p32.v').relative_to(ROOT).as_posix()]


def macros(modo):
    return ['P4_WINDOW','P4_SELECTOR3','P4_SELECTOR3_DISPLAY'] if modo=='selector' else []


def sintesis(b,modo):
    rel=b.relative_to(ROOT).as_posix()
    opts=' '.join('-D '+x for x in macros(modo))
    script=(f'read_verilog {opts} -D P4_MEMFILE="{rel}/trade.hex" '+' '.join(fuentes(b))
            +f'; synth_ice40 -top trade_top -json {rel}/red.json; stat')
    run([tool('yosys'),'-p',script],b/'sintesis.log')
    net=json.loads((b/'red.json').read_text())
    types=[c['type'] for c in net['modules']['trade_top']['cells'].values()]
    rc,log=run([tool('nextpnr-ice40'),'--hx1k','--package','vq100','--freq','25','--seed','1',
                '--json',rel+'/red.json','--pcf','goboard.pcf','--asc',rel+'/red.asc'],b/'ruteo.log',False)
    if rc and not re.search(r'(unable to place|not enough|failed to expand|too many|no place found)',log,re.I):
        raise RuntimeError(log[-1600:])
    util=re.search(r'ICESTORM_LC:\s+(\d+)/\s*(\d+)',log)
    freq=re.findall(r'Max frequency for clock .*?: ([\d.]+) MHz',log)
    sel=[s for s in log.splitlines() if any(k in s for k in ('ICESTORM_LC:', 'ICESTORM_RAM:', 'Max frequency','ERROR:'))]
    (OUT/('ruteo_'+modo+'.txt')).write_text('\n'.join(sel)+'\n')
    return dict(ruta_completa=not rc,celdas=int(util[1]) if util else None,
        capacidad=int(util[2]) if util else 1280,lut4=types.count('SB_LUT4'),bram=types.count('SB_RAM40_4K'),
        fmax_mhz=float(freq[-1]) if not rc and freq else None)


def simulacion(b,modo,sw,cls,azar=False):
    sufijo=str(sw)+('_azar' if azar else '')
    rel=b.relative_to(ROOT).as_posix(); dest=b/('sim_'+sufijo);dest.mkdir(exist_ok=True)
    relout=dest.relative_to(ROOT).as_posix()
    serie='tb/practica.csv'; clave='practica'; precios=leer_practica()
    if azar:
        import numpy as np
        with (OUT/'sorteo_52.csv').open() as f: clave=next(csv.DictReader(f))['clave']
        with np.load(OUT/'sorteo_52.npz',allow_pickle=False) as a:precios=a[clave][0].tolist()
        serie=relout+'/historico.csv'
        with (ROOT/serie).open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n');writer.writerow(('tick','price'));writer.writerows(enumerate(precios))
    with tempfile.TemporaryDirectory(prefix='p32_sim_') as temp:
        run([tool('verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_proyecto_4','--Mdir',temp,
             '-GNTICKS=20000','-GPERIODO_NS=100000',f'-GSWITCHES_INICIALES={sw}',
             f'-GPROGRAMA="{rel}/trade.hex"',f'-GSERIE="{serie}"',f'-GOUTDIR="{relout}"',
             *['-D'+x for x in macros(modo)],cells_model(),*fuentes(b),'tb/tb_proyecto_4.sv'],dest/'compile.log')
        binary='Vtb_proyecto_4.exe' if os.name=='nt' else 'Vtb_proyecto_4'
        _,log=run([Path(temp)/binary],dest/'sim.log')
    assert 'Testbenchs aprobados: 5/5' in log and 'FAIL' not in log
    def tabla(n):
        with (dest/n).open() as f:return list(csv.DictReader(f))
    dec,comp,tiempos=map(tabla,('decisiones.csv','computed.csv','timing.csv'))
    obs=Observador();trader=cls() if modo=='giro_sw' else Filtro(cls());tape=bytearray()
    assert len(dec)==len(comp)==len(tiempos)==len(precios)
    for i,(p,d,c) in enumerate(zip(precios,dec,comp)):
        previa=trader.pending; actual=trader.decidir(p, obs.recibir(p)); cuenta=trader.account
        wanted=(i,p,previa,cuenta.cash,cuenta.shares,cuenta.cash+p*cuenta.shares,actual)
        got=(int(d['tick']),int(d['precio']),int(d['decision'],16),int(d['caja']),int(d['acciones']),int(d['patrimonio']),int(c['next_decision'],16))
        assert wanted==got,(i,wanted,got)
        tape.append(actual)
    shutil.copyfile(dest/'sim.log', OUT/f'simulacion_{modo}_{sufijo}.log')
    return dict(estrategia=cls.__name__,serie=clave,ticks=len(tape),controles='5/5',cierre=got[-2],ordenes=cuenta.orders,
                peor_ciclos=max(int(r['latency_cycles']) for r in tiempos),plazo_ciclos=2262,sha_ordenes=sha256(tape).hexdigest())


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--modo',choices=('ancla','selector','unidad','giro_sw'),required=True)
    modo=ap.parse_args().modo
    BUILD.mkdir(exist_ok=True,parents=True);OUT.mkdir(exist_ok=True,parents=True)
    if modo=='unidad': info=unit()
    else:
        b,words=setup(modo)
        info=dict(instrucciones=words,sintesis=sintesis(b,modo),simulaciones=[])
        if modo=='giro_sw':
            assert info['sintesis']['ruta_completa']
            info['simulaciones']=[simulacion(b,modo,0,Giro32,azar) for azar in (False,True)]
        elif modo=='ancla' or info['sintesis']['ruta_completa']:
            from swing30_v2 import Swing30V2Trader
            from swing30_v3 import Swing30V3Trader
            for sw,cls in ([(0,AnclaTrader)] if modo=='ancla' else [(1,AnclaTrader),(2,Swing30V2Trader),(4,Swing30V3Trader)]):
                info['simulaciones'].append(simulacion(b,modo,sw,cls))
    (OUT/('hw_'+modo+'.json')).write_text(json.dumps(info,indent=2)+'\n')
    print(modo,info,flush=True)


if __name__=='__main__':main()
