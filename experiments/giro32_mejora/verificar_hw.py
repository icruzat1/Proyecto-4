"""Simulación y ruteo macOS/Windows, sin abrir programador. Requiere OSS CAD Suite."""
from giro32r import ROOT,Giro32R
import hardware as hw
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import shutil,json,csv,sys
OUT=ROOT/'evidence/competition/giro32_mejora'
def vector_con_variacion(b,stage):
    # Primer sorteo con menos del 5% de ticks en un extremo; solo criterio de
    # cobertura para ejercitar las unidades, nunca para elegir parámetros.
    with (OUT/'reserva_fechas.csv').open() as f:
        filas=list(csv.DictReader(f))
    elegida=next(r for r in filas if int(r['ticks_borde'])*20<int(r['ticks']))
    mixto=stage/'vector_con_variacion';mixto.mkdir(exist_ok=True)
    with (mixto/'sorteo_52.csv').open('w',newline='') as fd:
        w=csv.DictWriter(fd,list(elegida),lineterminator='\n');w.writeheader();w.writerow(elegida)
    shutil.copyfile(OUT/'reserva_nueva.npz',mixto/'sorteo_52.npz');hw.OUT=mixto
    r=hw.simulacion(b,'giro_sw',0,Giro32R,True)
    assert r['peor_ciclos']<r['plazo_ciclos'] and r['ordenes']>0
    shutil.copyfile(mixto/'simulacion_giro_sw_0_azar.log',OUT/'simulacion_giro_sw_0_azar_variable.log')
    return r
def verificar(completar=False):
    d=ROOT/'build/giro32_mejora/hardware'; b=d/'giro_sw';b.mkdir(parents=True,exist_ok=True)
    stage=d/'informes';stage.mkdir(exist_ok=True);hw.OUT=stage
    if completar:
        res=json.loads((OUT/'hardware.json').read_text())
        assert len(res['simulaciones'])==2 and res['bitstream_sha256']==sha256((OUT/'giro32r_experimental.bin').read_bytes()).hexdigest()
        res['simulaciones'].append(vector_con_variacion(b,stage))
        (OUT/'hardware.json').write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
        print(res['simulaciones'][-1]);return
    for origen,nuevo in [('reserva_fechas.csv','sorteo_52.csv'),('reserva_nueva.npz','sorteo_52.npz')]:
        shutil.copyfile(OUT/origen,stage/nuevo)
    src=(ROOT/'experiments/giro32_mejora/giro32r.s').read_text()
    words=hw.assemble(src);assert len(words)*4<=1024
    (b/'trade.hex').write_text('\n'.join(words+['00000000']*(512-len(words)))+'\n')
    with ThreadPoolExecutor(max_workers=3) as ex:
        f1=ex.submit(hw.sintesis,b,'giro_sw')
        f2=ex.submit(hw.simulacion,b,'giro_sw',0,Giro32R)
        f3=ex.submit(hw.simulacion,b,'giro_sw',0,Giro32R,True)
        route=f1.result(); sims=[f2.result(),f3.result()]
    assert route['ruta_completa'] and route['fmax_mhz']>=25
    assert all(s['peor_ciclos']<s['plazo_ciclos'] for s in sims)
    program=OUT/'giro32r_experimental.bin'
    hw.run([hw.tool('icepack'),b/'red.asc',program],b/'empaquetado.log')
    for f in stage.glob('*.log'):shutil.copyfile(f,OUT/f.name)
    for f in stage.glob('ruteo_*.txt'):shutil.copyfile(f,OUT/f.name)
    sims.append(vector_con_variacion(b,stage))
    result=dict(instrucciones=len(words),sintesis=route,simulaciones=sims,bitstream_sha256=sha256(program.read_bytes()).hexdigest(),placa_fisica=False)
    (OUT/'hardware.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
if __name__=='__main__':verificar('--completar' in sys.argv)
