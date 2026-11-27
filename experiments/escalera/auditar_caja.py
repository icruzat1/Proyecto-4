"""Contrasta controles ya medidos, solape, sensibilidad al precio mínimo y a la tarifa."""
import json
from statistics import mean

from evaluar_tramos import ETAPAS, OUT, leer, simular, reserva, escribir_csv
from resultados_finales import cobertura
from probar_caja import FUENTES, NOMBRES, EMPRESAS, fabrica
from evaluacion import conocidas


def cargar(tanda, detalle):
    return leer(OUT/f"caja_{tanda}_{detalle}.csv")


def main():
    base = [cobertura(ETAPAS[k]) for k in ("formacion", "seleccion")]
    ventanas = {k: cobertura(d) for k, d in FUENTES.items()}
    for c in ventanas.values():
        assert all(not (g[m] & c[m]) for m in EMPRESAS for g in base)
    overlaps = {i + j: {m: len(ventanas[i][m] & ventanas[j][m]) for m in EMPRESAS}
                for i, j in (("D", "E"), ("D", "F"), ("E", "F"))}
    controles = {("D", "SW1"): "filtro_oficial_d_rondas.csv",
                 ("E", "SW1"): "filtro_reserva_e_rondas.csv",
                 ("D", "amplitud"): "oficial_rondas.csv",
                 ("E", "amplitud"): "filtro_reserva_e_rondas.csv",
                 ("D", "cierre_16000_amplitud"): "oficial_rondas.csv",
                 ("E", "cierre_16000_amplitud"): "metas_repetidas_rondas.csv"}
    for (tanda, nombre), archivo in controles.items():
        a = {(r["clave"], r["escala"]): r["patrimonio"] for r in cargar(tanda, "rondas") if r["nombre"] == nombre}
        b = {(r["clave"], r["escala"]): r["patrimonio"] for r in leer(OUT/archivo)
             if r["nombre"] == nombre and (archivo != "metas_repetidas_rondas.csv" or r["etapa"] == tanda)}
        assert len(a) == 50 and a == b

    saldos = cargar("replicas", "rondas")
    res = cargar("replicas", "resumen")
    medias = []
    for escala in ("banda25", "banda50"):
        xs = [r for r in res if r["escala"] == escala]
        for nombre in NOMBRES:
            rs = [r for r in xs if r["nombre"] == nombre]
            assert len(rs) == 10 and all(r["rondas"] == "25" for r in rs)
            info = dict(escala=escala, nombre=nombre)
            for k in ("media","mediana","meta15","meta23","bajo","caida_mediana","comision_mediana"):
                info[k] = round(mean(float(r[k]) for r in rs), 2)
            medias.append(info)
    escribir_csv(OUT/"caja_diez_medias.csv", medias)
    sin_uno = {}
    for nombre in NOMBRES:
        vs = [int(r["patrimonio"]) for r in saldos
              if r["escala"] == "banda25" and int(r["minimo"]) > 1 and r["nombre"] == nombre]
        sin_uno[nombre] = dict(n=len(vs), media=mean(vs), meta15=sum(v>=15610 for v in vs),
                                meta23=sum(v>=23000 for v in vs))
    f = cargar("F", "rondas")
    datos = [r for r in f if r["escala"] == "banda25"]
    clave = max((r for r in datos if r["nombre"] == "SW1"), key=lambda r: int(r["patrimonio"]))["clave"]
    sin_max = {n: round(mean(int(r["patrimonio"]) for r in datos if r["nombre"]==n and r["clave"]!=clave),2)
               for n in NOMBRES}

    comisiones = []
    controles_apple = next(px for _,m,px in conocidas() if m["clave"].startswith("AAPL_20220712_") and m["escala"]=="banda25")
    for tanda in ("D", "E", "F", "Apple_julio_2022"):
        vectores = [("Apple_julio_2022",controles_apple)] if tanda == "Apple_julio_2022" else [
            (m["clave"],px) for m,px in reserva(FUENTES[tanda]) if m["escala"]=="banda25"]
        saldos_tarifa = {(r["clave"],r["nombre"]):int(r["patrimonio"]) for r in cargar(tanda, "rondas")
                         if r["escala"]=="banda25"} if tanda!="Apple_julio_2022" else {}
        for k, px in vectores:
            for n in ("SW1","amplitud","caja_protegida"):
                b = fabrica(n)
                b.account.commission = 0
                sin = simular(b,px)["patrimonio"]
                con = saldos_tarifa[k,n] if saldos_tarifa else simular(fabrica(n),px)["patrimonio"]
                comisiones.append(dict(tanda=tanda, clave=k, nombre=n, tarifa5=con, tarifa0=sin, efecto=sin-con))
    escribir_csv(OUT/"caja_comisiones.csv", comisiones)
    datos = dict(solape=overlaps, sin_uno=sin_uno, maximo_f=clave, f_sin_un_par=sin_max)
    (OUT/"caja_auditoria.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(overlaps, sin_max)


if __name__ == "__main__":
    main()
