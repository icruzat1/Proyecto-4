"""Coteja las órdenes, los saldos y el plazo SPI de la protección en el SoC."""
from pathlib import Path
import sys

from atribuir import OUT, ROOT, conocidas, leer, simular
from defensa import AnclaDefensa
sys.path.insert(0, str(ROOT))
from experiments.ancla_seguimiento.firmware import generar as generar_seis


def reemplazar(texto, antes, despues):
    if texto.count(antes) != 1:
        raise ValueError("Cambió la fuente de seis señales en " + antes.strip())
    return texto.replace(antes, despues)


def generar():
    """RAM 1740 contiene el mayor precio desde la venta diferida y 1744 la salida en curso."""
    base = generar_seis()
    base = reemplazar(base, "esperar:\n", "    sw x0, 1740(x0)\n    sw x0, 1744(x0)\nesperar:\n")
    base = reemplazar(base, "seis_fin:\n", """seis_fin:
    beq x3, x0, proteccion_limpiar
    lw x9, 1716(x0)
    bne x9, x0, proteccion_limpiar
    addi x9, x0, 8
    blt x9, x8, proteccion_lista
proteccion_limpiar:
    sw x0, 1740(x0)
    sw x0, 1744(x0)
proteccion_lista:
""")
    base = reemplazar(base, "senal:\n", """senal:
    lw x9, 1740(x0)
    beq x9, x0, proteccion_seguir
    lw x10, 1744(x0)
    bne x10, x0, vender
    blt x8, x9, proteccion_medir
    sw x8, 1740(x0)
    jal x0, proteccion_seguir
proteccion_medir:
    sub x10, x9, x8
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    add x10, x10, x10
    blt x10, x9, proteccion_seguir
    addi x10, x0, 1
    sw x10, 1744(x0)
    jal x0, vender
proteccion_seguir:
""")
    return reemplazar(base, """sobre_media:
    blt x0, x15, actualizar_media
    addi x10, x0, 32
    blt x9, x10, actualizar_media
""", """sobre_media:
    addi x10, x0, 32
    blt x9, x10, actualizar_media
    blt x15, x0, vender
    beq x15, x0, vender
    beq x3, x0, actualizar_media
    lw x9, 1740(x0)
    bne x9, x0, actualizar_media
    sw x8, 1740(x0)
    jal x0, actualizar_media
""")


def main():
    from datos import controles
    sys.path.insert(0,str(ROOT/"experiments/ancla_cierre"))
    from verificar_hw import verificar_programa
    regla = leer(OUT/"seleccion.csv")[0]["regla"]
    assert regla == "pico16"
    anteriores = [r for r in leer(OUT/"atribucion.csv") if r["grupo"]=="posterior"
                  and int(r["sw1"])>=10000>int(r["seis_alza"])]
    nombres = {r["clave"] for r in anteriores}
    # Conserva las cuatro pérdidas identificadas y una fecha de las dos empresas restantes.
    casos = {"practica":next(raw for m,raw in controles() if m["clave"]=="practica")}
    for grupo, m, raw in conocidas():
        if m["escala"]!="banda25":
            continue
        if m["clave"] in nombres or (grupo=="adicional" and m["mercado"]=="NFLX"):
            casos[m["clave"]]=raw
        if m["mercado"]=="TSLA" and m["inicio"].startswith("2022") and "tesla_2022" not in casos:
            casos["tesla_2022"]=raw
    assert len(casos)==7
    if (OUT/"reserva.npz").is_file():
        from reserva_defensa import fechas_nuevas
        for m,raw in fechas_nuevas():
            if m["escala"]=="banda25" and m["mercado"]=="TSLA":
                casos[m["clave"]]=raw
                break
    esperados={n:simular(AnclaDefensa(regla),raw)["patrimonio"] for n,raw in casos.items()}
    (OUT/"ancla_pico16.s").write_text(generar(),encoding="utf8")
    verificar_programa(generar, ROOT/"build/ancla_defensa/firmware", OUT,
                       lambda:AnclaDefensa(regla), casos, esperados, "ancla_pico16_experimental.bin",
                       registrar_cierres=False)


if __name__ == "__main__":
    main()
