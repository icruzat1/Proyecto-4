"""Contraste con las dos tandas publicadas en las páginas anteriores del informe."""
from concurrent.futures import ProcessPoolExecutor
from medir_amplitud import BASES, OUT, leer, escribir_csv, medir, reserva, agrupar, CAUSALES


def main():
    elegido=leer(OUT/"seleccion_amplitud.csv")[0]["nombre"]
    directorio=OUT.parent/"alternativas_52"
    nombres=BASES+(elegido,)
    tareas=[(etapa,m,raw) for etapa,p in (("primera",directorio),("segunda",directorio/"confirmacion"))
            for m,raw in reserva(p) if m["escala"] in CAUSALES]
    antiguas={}
    for etapa,p in (("primera",directorio),("segunda",directorio/"confirmacion")):
        for r in leer(p/"comparacion_cuatro.csv"):
            antiguas[etapa,r["clave"],r["escala"],r["nombre"]]=int(r["patrimonio"])
    with ProcessPoolExecutor(max_workers=3) as pool:
        bloques=pool.map(medir,((m,raw,nombres) for _,m,raw in tareas))
        filas=[dict(tanda=etapa,**r) for (etapa,m,raw),bloque in zip(tareas,bloques) for r in bloque]
    for r in filas:
        if r["nombre"] in ("SW1","reserva_profunda","rango256_coste"):
            assert int(r["patrimonio"])==antiguas[r["tanda"],r["clave"],r["escala"],r["nombre"]]
    emp,res=agrupar(filas)
    for n,datos in (("rondas",filas),("empresas",emp),("resumen",res)):
        escribir_csv(OUT/("anteriores_"+n+".csv"),datos)
    for r in res:
        if r["escala"]=="banda25":
            print(r["nombre"],r["media"],r["mediana"],r["meta15"],r["meta23"],r["bajo"])


if __name__=="__main__":
    main()
