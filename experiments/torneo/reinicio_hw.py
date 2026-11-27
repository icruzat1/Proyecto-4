"""Ensambla Ancla con frontera a 20.000 precios y verifica 3 series sin reinicio eléctrico."""
import csv
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from muestras import ROOT, OUT, BUILD, series, fabrica
sys.path.insert(0,str(ROOT/'experiments/ancla_cierre'))
from verificar_hw import ejecutar, tool, cells_model, assemble, Machine, digest, cargar

D=BUILD/'reinicio20k'; E=OUT/'reinicio20k'
def generar():
    s=(ROOT/'sw/trade_ancla.s').read_text()
    assert 'x15' not in s and s.count('_start:\n')==1 and s.count('    sw x13, 8(x1)\n')==1
    s=s.replace('_start:\n','_start:\n    lui x15, 5\n    addi x15, x15, -480\n')
    # Conservamos el registro del store oficial para la instrumentación de retiro.
    return s.replace('    sw x13, 8(x1)\n', '''    addi x15, x15, -1
    bne x15, x0, publicar_normal
    addi x13, x0, 0
    sw x13, 8(x1)
    jal x0, _start
publicar_normal:
    sw x13, 8(x1)
''')


def procesos():
    D.mkdir(exist_ok=True,parents=True); E.mkdir(exist_ok=True,parents=True)
    source=generar(); words=assemble(source); assert len(words)*4<=1024
    (E/'ancla_rondas.s').write_text(source); (D/'trade.hex').write_text('\n'.join(words+['00000000']*(512-len(words)))+'\n')
    rel=D.relative_to(ROOT).as_posix(); rtl=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').rglob('*.v'))
    ejecutar([tool('yosys'),'-p',f'read_verilog -D P4_MEMFILE="{rel}/trade.hex" '+' '.join(rtl)+f'; synth_ice40 -top trade_top -json {rel}/net.json; stat'],ROOT,D/'sintesis.log')
    route=ejecutar([tool('nextpnr-ice40'),'--hx1k','--package','vq100','--freq','25','--seed','1','--json',rel+'/net.json','--pcf','goboard.pcf','--asc',rel+'/trade.asc'],ROOT,D/'ruteo.log')
    freq=float(re.findall(r'Max frequency for clock .*?: ([\d.]+) MHz',route)[-1]); lc=int(re.search(r'ICESTORM_LC:\s+(\d+)',route)[1])
    assert freq>=25
    ejecutar([tool('icepack'),D/'trade.asc',D/'trade.bin'],D,D/'empaquetado.log')
    print('Ruteo:',freq,lc,flush=True)
    bench=(ROOT/'tb/tb_proyecto_4.sv').read_text()
    for old,new in [('int precio [20000]','int precio [60000]'),('NTICKS > 20000','NTICKS > 60000'),
                    ('      spi(precio[n], decision);','      if (n == 20000 || n == 40000) begin caja=CAJA0; acciones=0; w=CAJA0; peak=CAJA0; max_dd=0; ordenes=0; end\n      spi(precio[n], decision);')]:
        assert bench.count(old)==1; bench=bench.replace(old,new)
    (D/'tb_continuo.sv').write_text(bench)
    with tempfile.TemporaryDirectory(prefix='p4_rondas_') as tmp:
        ejecutar([tool('verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_proyecto_4','--Mdir',tmp,
           '-GNTICKS=60000','-GPERIODO_NS=100000','-GPROGRAMA="trade.hex"','-GSERIE="serie.csv"','-GOUTDIR="."',
           cells_model(),*rtl,rel+'/tb_continuo.sv'],ROOT,D/'compilar.log')
        ins=[('practica',cargar()['practica'])]
        for e,em in [('G','TSLA'),('H','META')]:
            m,p=next((m,p) for m,p in series(e) if m['mercado']==em and m['escala']=='banda25');ins.append((m['clave'],p.tobytes()))
        with (D/'serie.csv').open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['tick','price']);w.writerows(enumerate(b''.join(s for _,s in ins)))
        bin=Path(tmp)/('Vtb_proyecto_4.exe' if os.name=='nt' else 'Vtb_proyecto_4')
        log=ejecutar([bin],D,D/'continuo.log'); assert 'Testbenchs aprobados: 5/5' in log and 'FAIL' not in log
    print('RTL terminado',flush=True)
    with (D/'decisiones.csv').open() as fd,(D/'computed.csv').open() as fc,(D/'timing.csv').open() as ft:
        dec,comp,ti=map(csv.DictReader,(fd,fc,ft)); qm=Machine(words,'baseline'); resultados=[]
        for j,(nom,precios) in enumerate(ins):
            sw=fabrica('SW1'); tape=bytearray(); ciclos=0
            for t,p in enumerate(precios):
                b=sw.pending; next_order=sw.receive(p); ac=sw.account; proxima=0 if t==19999 else next_order
                act=next(dec); cpu=next(comp); lat=next(ti)
                esperado=(j*20000+t,p,b,ac.cash,ac.shares,ac.cash+p*ac.shares,proxima)
                real=(int(act['tick']),int(act['precio']),int(act['decision'],16),int(act['caja']),int(act['acciones']),
                      int(act['patrimonio']),int(cpu['next_decision'],16))
                assert int(cpu['tick'])==int(lat['tick'])==j*20000+t and real==esperado,(t,real,esperado)
                asm,_=qm.receive(p); assert (asm,qm.reg[2],qm.reg[3])==(proxima,ac.cash,ac.shares)
                tape.append(proxima); ciclos=max(ciclos,int(lat['latency_cycles']))
            resultados.append(dict(serie=nom,ticks=len(precios),patrimonio=real[5],ordenes=ac.orders,ciclos_max=ciclos,
                                  sha_precios=digest(precios),sha_respuestas=digest(tape)))
        assert list(dec)==list(comp)==list(ti)==[]
    assert all(v['ciclos_max']<2262 for v in resultados)
    shutil.copyfile(D/'trade.bin',E/'ancla_rondas_20k.bin');shutil.copyfile(D/'continuo.log',E/'continuo.log')
    a=dict(solo_si_20000=True,programacion_fisica=False,verificado='ISA, RTL, 60000 ticks continuos a 100 us, tres cuentas externas reiniciadas',
           instrucciones=len(words),celdas=lc,fmax_mhz=freq,plazo_ciclos=2262,sha_bin=digest((D/'trade.bin').read_bytes()),
           sha_asm=digest(source.encode()),sha_banco_original=digest((ROOT/'tb/tb_proyecto_4.sv').read_bytes()),series=resultados)
    (E/'hardware.json').write_text(json.dumps(a,indent=2)+'\n');print(a,flush=True)
if __name__=='__main__': procesos()
