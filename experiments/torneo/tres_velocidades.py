"""Mismo binario, 60.000 transacciones consecutivas a las tres cadencias anunciadas."""
import csv
import json
import os
from pathlib import Path
import shutil
import tempfile
from reinicio_hw import ROOT,D,E,digest,ejecutar,tool,cells_model
def medir():
    inicial=json.loads((E/'hardware.json').read_text())
    assert digest((D/'trade.bin').read_bytes())==inicial['sha_bin']
    folder=D/'tres_velocidades';folder.mkdir(exist_ok=True)
    for name in ('serie.csv','trade.hex'):shutil.copyfile(D/name,folder/name)
    original=(D/'tb_continuo.sv').read_text()
    old='#(PERIODO_NS - SPI_NS);';assert original.count(old)==1
    nuevo=original.replace(old,'if (n < 20000) #(10000000 - SPI_NS); else if (n < 40000) #(1000000 - SPI_NS); else #(100000 - SPI_NS);')
    tb=folder/'tb_velocidades.sv';tb.write_text(nuevo)
    rtl=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/'rtl').rglob('*.v'))
    with tempfile.TemporaryDirectory(prefix='p4_tres_') as tmp:
        ejecutar([tool('verilator'),'--binary','--timing','-Wno-fatal','--top-module','tb_proyecto_4','--Mdir',tmp,
           '-GNTICKS=60000','-GPERIODO_NS=100000','-GPROGRAMA="trade.hex"','-GSERIE="serie.csv"','-GOUTDIR="."',
           cells_model(),*rtl,tb.relative_to(ROOT).as_posix()],ROOT,folder/'compilar.log')
        print('En curso: 10 ms, 1 ms, 100 us.',flush=True)
        log=ejecutar([Path(tmp)/('Vtb_proyecto_4.exe' if os.name=='nt' else 'Vtb_proyecto_4')],folder,folder/'sim.log')
    assert 'Testbenchs aprobados: 5/5' in log and 'FAIL' not in log
    for k in ('decisiones.csv','computed.csv'):
        assert digest((D/k).read_bytes())==digest((folder/k).read_bytes()),k
    with (folder/'timing.csv').open() as f: t=list(csv.DictReader(f))
    assert len(t)==60000
    cadencias=[]
    for j,ns in enumerate((10000000,1000000,100000)):
        ciclos=max(int(r['latency_cycles']) for r in t[j*20000:j*20000+20000])
        plazo=(ns-9500)//40;assert ciclos<plazo
        cadencias.append(dict(periodo_us=ns//1000,ciclos_max=ciclos,plazo=plazo,**{k:inicial['series'][j][k] for k in ('serie','patrimonio','ticks')}))
    a=dict(sha_bin=inicial['sha_bin'],precios_totales=60000,sin_reiniciar_placa=True,programacion_fisica=False,
           carteras_y_decisiones_iguales=True,cadencias=cadencias,total=sum(r['patrimonio'] for r in cadencias))
    (E/'tres_velocidades.json').write_text(json.dumps(a,indent=2)+'\n');shutil.copyfile(folder/'sim.log',E/'tres_velocidades.log');print(a)
if __name__=='__main__':medir()
