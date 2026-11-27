"""Contrasta caja y órdenes por tick con la tarea SystemVerilog original del curso."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from evaluar_feedback23 import quote
from giros_meta23 import LOCK, account_path, directions
from identificar_practica_meta import OUT, write_csv
from reference import Account
from swing_continuidad import BASE, simulate
from validate_swing import ROOT, load_practices


def compile_task(folder):
    source = (ROOT/'tb/original/tb_proyecto_4.sv').read_text()
    start = source.index('  // Contabilidad oficial')
    end = source.index('  endtask', start) + len('  endtask')
    bench = '''module auditoria;
localparam int CAJA0=10000, COMISION=5;
''' + source[start:end] + '''
int fd, p, byte_orden, c, s, patrimonio, n, esperados, t=0;
initial begin
    if (!$value$plusargs("ticks=%d",esperados)) $fatal(1);
    fd=$fopen("entrada.txt","r");
    if (fd==0) $fatal(1);
    while ($fscanf(fd,"%d %h %d %d %d %d",p,byte_orden,c,s,patrimonio,n)==6) begin
        ejecutar(byte_orden[7:0],p);
        if (caja!=c || acciones!=s || w!=patrimonio || ordenes!=n)
            $fatal(1,"Diferencia en tick %0d",t);
        t++;
    end
    $fclose(fd);
    if (t!=esperados) $fatal(1,"Ronda incompleta");
    $display("PASS %0d %0d %0d",t,w,ordenes);
end
endmodule
'''
    (folder/'auditar.sv').write_text(bench)
    subprocess.run(['iverilog','-g2012','-s','auditoria','-o','auditar.vvp','auditar.sv'],cwd=folder,check=True)


def cases():
    fam = json.loads((OUT/'seleccion.json').read_text())['modelo']
    side = -1 if fam.startswith('revertir') else 1
    y = int(fam.split('_Y')[1])
    for name, x in load_practices().items():
        p = np.asarray(x)
        base_tape = simulate(p,*BASE,True)[1]
        for model, signals, how, lock in [('Swing30',base_tape,0,0), ('Swing30_cierre',base_tape,0,LOCK),
                                          (fam,directions(p,y),side,LOCK)]:
            yield name, model, p, account_path(p,signals,how,lock,True)
    results = pd.read_csv(OUT/'reserva_rondas.csv')
    sample = results.loc[(results.escala=='central') & (results.modelo==fam)
                         & (results.tick_cierre>=0) & (results.saldo<23000)]
    with np.load(OUT/'reserva_precios.npz',allow_pickle=False) as charts:
        for row in sample.itertuples():
            key = row.mercado+'_'+row.inicio
            p = quote(charts[key])
            yield key, fam, p, account_path(p,directions(p,y),side,LOCK,True)


def controls(folder):
    # Fixed expected outcomes specified independently of both ledgers.
    buyer = [(100,0,10000,0,0), (100,65,9895,1,1)]
    buyer.extend([(100,0,9895,1,1)] * 99)
    buyer.append((120,129,10010,0,2))
    cases = {
        'mantener': [(v,0,10000,0,0) for v in (100,200,90)],
        'comprar_1_vender_100_ticks_despues': buyer,
        'excesos_y_orden_sin_ejecucion': [(250,0,10000,0,0), (250,127,245,39,1),
                                          (250,127,245,39,1), (200,191,8040,0,2), (110,191,8040,0,2)],
    }
    records = []
    for label, rows in cases.items():
        with (folder/'entrada.txt').open('w') as f:
            for i,(p,received,cash,shares,n) in enumerate(rows):
                wealth = cash+shares*p
                f.write(f'{p} {received:02x} {cash} {shares} {wealth} {n}\n')
                next_byte = rows[i+1][1] if i+1 < len(rows) else 0
                records.append(dict(control=label,tick=i,precio=p,orden_emitida=f'{next_byte:02X}',
                                    orden_ejecutada=f'{received:02X}',caja=cash,acciones=shares,
                                    patrimonio=wealth,ejecuciones=n))
        result = subprocess.run(['vvp','auditar.vvp',f'+ticks={len(rows)}'],cwd=folder,
                                capture_output=True,text=True,check=True)
        assert result.stdout.split() == ['PASS',str(len(rows)),str(wealth),str(n)]
    write_csv(OUT/'controles_maestra.csv',records)


def run():
    if not shutil.which('iverilog') or not shutil.which('vvp'):
        raise RuntimeError('Esta comprobación requiere Icarus Verilog y vvp')
    summaries = []
    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp)
        compile_task(job)
        controls(job)
        for name, model, p, (wealth, dd, fees, trigger, end_cash, end_shares, tape) in cases():
            a = Account()
            jump = int(np.argmax(abs(np.diff(p)))) + 1
            row = dict(serie=name,modelo=model,ticks=len(p),saldo=wealth,comisiones=fees,tick_mayor_salto=jump)
            row.update(tick_inicio_cierre=trigger,acciones_a_liquidar='',patrimonio_disparo='',tick_en_caja='')
            pending = 0
            with (job/'entrada.txt').open('w') as f:
                for i, v in enumerate(p):
                    price = int(v)
                    before = a.shares
                    a.execute(pending,price)
                    balance = a.cash+a.shares*price
                    f.write(f'{price} {pending:02x} {a.cash} {a.shares} {balance} {a.orders}\n')
                    if i == jump:
                        change = price-int(p[i-1])
                        row.update(precio_anterior=int(p[i-1]),precio_nuevo=price,acciones_antes_salto=before,
                                   efecto_bruto_salto=before*change)
                    if i == trigger:
                        row.update(acciones_a_liquidar=a.shares,patrimonio_disparo=balance)
                    if trigger >= 0 and i >= trigger and not a.shares and row['tick_en_caja']=='':
                        row['tick_en_caja'] = i
                    pending = int(tape[i])
            assert (a.cash,a.shares,5*a.orders)==(end_cash,end_shares,fees)
            result = subprocess.run(['vvp','auditar.vvp',f'+ticks={len(p)}'],cwd=job,capture_output=True,text=True,check=True)
            assert result.stdout.split() == ['PASS',str(len(p)),str(wealth),str(a.orders)], result.stdout
            row['icarus'] = 'PASS'
            summaries.append(row)
    write_csv(OUT/'auditoria.csv',summaries)
    print(f'{len(summaries)} rondas y {sum(r["ticks"] for r in summaries)} ticks verificados, sin discrepancias.')


if __name__ == '__main__':
    run()
