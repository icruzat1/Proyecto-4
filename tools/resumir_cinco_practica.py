"""Compara cinco versiones y tres ensayos en cortes iguales de la práctica."""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
sys.path.insert(0, str(ROOT / 'tools'))
from ancla import AnclaTrader
from ancla_r2000_exp import AnclaR2000Experimental
from ancla_p160 import AnclaP160Trader
from comparar_practicas import leer_practica, medir
from reference import simulate_trader
from swing30_v2 import Swing30V2Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v2_1_t384 import Swing30V21T384
from swing30_v3 import Swing30V3Trader
from swing30_v3_1 import Swing30V31Trader
from swing30_v3_1_t384 import Swing30V31T384

OUT = ROOT / 'evidence/competition/mejoras_cinco'
MODELS = [('Ancla', AnclaTrader, 'placa_actual'),
          ('Swing v2', Swing30V2Trader, 'placa_actual'),
          ('Swing v2.1', Swing30V21Trader, 'experimental'),
          ('Swing v3', Swing30V3Trader, 'placa_actual'),
          ('Swing v3.1', Swing30V31Trader, 'experimental'),
          ('Ancla reserva 2000', AnclaR2000Experimental, 'ensayo_adicional'),
          ('Ancla periodo 160', AnclaP160Trader, 'ensayo_adicional'),
          ('Swing v2.1 espera 384', Swing30V21T384, 'ensayo_adicional'),
          ('Swing v3.1 espera 384', Swing30V31T384, 'ensayo_adicional')]


def baseline(prices, buy):
    shares = (10000 - 5) // prices[0] if buy else 0
    cash = 10000 - 5 - shares * prices[0] if buy else 10000
    peak, max_dd, max_pct = 10000, 0, 0.0
    for price in prices:
        equity = cash + shares * price
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
        max_pct = max(max_pct, 100 * (peak - equity) / peak)
    result = cash + shares * prices[-1]
    return dict(patrimonio_inicial=10000, patrimonio=result, cambio=result-10000,
                caja=cash, acciones=shares, ordenes=int(buy), comisiones=5*int(buy),
                caida_max_unidades=max_dd, caida_max_pct=round(max_pct,4))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prices = leer_practica()
    intervals = [('completa_continua',0,20000), ('primera_mitad_reinicio',0,10000),
                 ('segunda_mitad_reinicio',10000,20000)]
    intervals += [(f'tramo_{i+1}_reinicio',i*5000,(i+1)*5000) for i in range(4)]
    results = []
    for name, cls, status in MODELS:
        for tag,start,end in intervals:
            summary, rows = simulate_trader(prices[start:end], cls(), trace=True)
            m = medir(rows)
            if summary['equity'] != m['patrimonio'] or summary['orders'] != m['ordenes']:
                raise RuntimeError(f'Contabilidad diferente: {name} {tag}')
            results.append(dict(estrategia=name,estado=status,prueba=tag,inicio=start,fin=end-1,**m))
    for name, buy in [('No operar',False),('Comprar y mantener del banco',True)]:
        for tag,start,end in intervals:
            results.append(dict(estrategia=name,estado='referencia',prueba=tag,inicio=start,fin=end-1,
                                **baseline(prices[start:end],buy)))
    with (OUT / 'comparacion_cinco.csv').open('w', newline='', encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(results[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(results)
    source_hash=hashlib.sha256((ROOT/'tb/practica.csv').read_bytes()).hexdigest()
    physical=json.loads((ROOT/'evidence/competition/selector3_display/carga_fisica.json').read_text())
    summary=dict(serie='tb/practica.csv',sha256=source_hash,ticks=len(prices),
                 aviso='Serie ya conocida; los cortes son cronológicos, no mercados etiquetados ni datos inéditos.',
                 reglas='Capital inicial 10000, órdenes al siguiente precio, comisión 5 por ejecución.',
                 imagen_actual_sha256=physical['imagen_sha256'],
                 imagen_actual='SW1 Ancla, SW2 v2, SW3 v3; versiones .1 y otros ensayos no cargados.',
                 completa=[r for r in results if r['prueba']=='completa_continua'],
                 segunda_mitad=[r for r in results if r['prueba']=='segunda_mitad_reinicio'])
    (OUT/'comparacion_cinco.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    for row in summary['completa']:
        print(f"{row['estrategia']:24} {row['patrimonio']:6} DD {row['caida_max_pct']:7.4f}% {row['ordenes']:3} órdenes")


if __name__ == '__main__':
    main()
