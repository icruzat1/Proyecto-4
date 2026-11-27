"""Empaqueta únicamente los prototipos que rutearon y pasaron el banco completo."""
from hashlib import sha256
import json
from hardware import BUILD, OUT, ROOT, EXP, run, tool


def main():
    datos={}
    for modo,nombre in (('ancla','ancla_p32_experimental.bin'),('giro_sw','giro32_experimental.bin')):
        d=json.loads((OUT/('hw_'+modo+'.json')).read_text())
        assert d['sintesis']['ruta_completa'] and d['simulaciones']
        assert all(r['controles']=='5/5' and r['peor_ciclos']<r['plazo_ciclos'] for r in d['simulaciones'])
        b=BUILD/modo
        run([tool('icepack'),b/'red.asc',OUT/nombre],b/'icepack.log')
        img=(OUT/nombre).read_bytes()
        assert len(img)==32220
        datos[modo]=dict(archivo=nombre,bytes=len(img),sha256=sha256(img).hexdigest(),
                sha256_hex=sha256((b/'trade.hex').read_bytes()).hexdigest(),
                ruta_sintesis='Yosys + nextpnr-ice40, HX1K vq100, 25 MHz, semilla de ruteo 1',
                grabado_en_placa=False)
    fuentes=list(EXP.glob('*.py'))+list(EXP.glob('*.v'))+list(EXP.glob('*.sv'))+list(EXP.glob('*.s'))
    fuentes+=list((ROOT/'rtl').rglob('*.v'))+[ROOT/'sw/trade_ancla.s',ROOT/'sw/trade_swing30_v2.s',
        ROOT/'sw/trade_swing30_v3.s',ROOT/'goboard.pcf',ROOT/'tb/tb_proyecto_4.sv',ROOT/'tb/practica.csv']
    datos['fuentes']=dict((p.relative_to(ROOT).as_posix(),sha256(p.read_bytes()).hexdigest()) for p in sorted(fuentes))
    (OUT/'imagenes.json').write_text(json.dumps(datos,indent=2,ensure_ascii=False)+'\n')
    print({k:v['sha256'] for k,v in datos.items() if k!='fuentes'})


if __name__=='__main__':main()
