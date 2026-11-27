"""Tablas principales: 40 fechas únicas, separadas de sus conversiones alternativas."""
from collections import Counter, defaultdict
import json
from hashlib import sha256
from statistics import median
from evaluar import OUT, ROOT, leer, guardar, resumir


def main():
    ms=leer(OUT/'sorteo_52.csv')
    assert len(ms)==len({r['clave'] for r in ms})==40
    assert Counter(r['etapa'] for r in ms)=={'A':24,'B':16}
    por_clave={r['clave']:r for r in ms}
    rondas=leer(OUT/'rondas.csv')
    for r in rondas:
        for k in ('cierre','ordenes','comisiones','vetos'):
            r[k]=int(r[k])
        r['caida_pct']=float(r['caida_pct'])
    grupos=[]
    for r in rondas:
        if not r['grupo'].startswith('azar_'):continue
        esc=r['grupo'].split('_')[-1]
        grupos.append(dict(r,grupo='40_'+esc))
        if esc=='movil' and int(por_clave[r['clave']]['ticks_borde_movil'])==0:
            grupos.append(dict(r,grupo='sin_bordes_25'))
    sums,pares=resumir(grupos)
    guardar('azar_resumen.csv',sums);guardar('azar_pareadas.csv',pares)
    direc=defaultdict(lambda:Counter())
    for r in leer(OUT/'direccion_32.csv'):
        if r['grupo'].endswith('_movil'):
            for k in ('sube','igual','baja'):direc[r['condicion']][k]+=int(r[k])
    aperturas=[int(r['primer_byte_movil']) for r in ms]
    info=dict(rondas=40,etapas={'A':24,'B':16},sesiones=52,ticks=20000,
        primer_byte=[min(aperturas),median(aperturas),max(aperturas)],
        tocan_borde=sum(int(r['ticks_borde_movil'])>0 for r in ms),
        pct_ticks_borde=100*sum(int(r['ticks_borde_movil']) for r in ms)/(40*20000),
        diagnostico_horizonte32=direc,principal='40_movil',sensibilidad_mismas_fechas='40_centrada',
        clase='ensayo del proyecto; maestra física pendiente',
        archivos={p:sha256((OUT/p).read_bytes()).hexdigest() for p in
            ('sorteo_52.csv','sorteo_52.npz','rondas.csv','sorteo_calendario.csv','calendario_rondas.csv','exposicion_rondas.csv','hw_ancla.json','hw_selector.json','hw_unidad.json','hw_giro_sw.json')})
    (OUT/'auditoria.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


if __name__=='__main__':main()
