"""Comprueba SPI, selección fija y displays en la red del bitstream definitivo."""
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import project
from assemble import assemble
from comparar_practicas import leer_practica
from generar_selector4 import generar
from probar_selector3_pines import run
from reference import simulate_trader
from selector4 import Selector4Trader

ROOT = project.ROOT
IMAGE = ROOT / "evidence/synthesis/selector4_display/candidata"
EVIDENCE = ROOT / "evidence/competition/selector4_display"
BUILD = ROOT / "build/selector4_display/pines"
COUNT = 400


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((IMAGE / "resources.json").read_text(encoding="utf-8"))
    binary = (IMAGE / "trade.bin").read_bytes()
    if (manifest["variant"] != "selector4_display" or
            hashlib.sha256(binary).hexdigest() != manifest["bitstream_sha256"]):
        raise ValueError("La imagen no coincide con su manifiesto.")
    sources = [(ROOT / "sw" / name).read_text(encoding="utf-8") for name in
               ("trade_ancla.s", "trade_swing30_v2_1.s", "trade_swing30_v3_1.s", "trade_swing30_v3.s")]
    words = assemble(generar(*sources))
    expected_hex = "\n".join(words + ["00000000"] * (512 - len(words))) + "\n"
    if (IMAGE / "trade.hex").read_text(encoding="ascii") != expected_hex:
        raise ValueError("El firmware del bitstream no corresponde a las fuentes actuales.")

    asc, raw, net = (BUILD / name for name in ("selector.asc", "selector_raw.v", "selector_net.v"))
    run([project.tool("iceunpack"), str(IMAGE / "trade.bin"), str(asc)], BUILD / "iceunpack.log")
    raw.write_text(run([project.tool("icebox_vlog"), "-s", "-l", "-d", "vq100", str(asc)],
                       BUILD / "icebox_vlog.log"), encoding="utf-8")
    script = f"read_verilog {raw.relative_to(ROOT).as_posix()}; proc; write_verilog -noattr {net.relative_to(ROOT).as_posix()}"
    run([project.tool("yosys"), "-Q", "-q", "-p", script], BUILD / "netlist.log")
    executable = BUILD / "selector4.vvp"
    run([project.tool("iverilog"), "-g2012", "-s", "tb_selector4_display_pines",
         f"-Ptb_selector4_display_pines.NTICKS={COUNT}", "-o", str(executable),
         project.cells_model(), str(net), "tb/tb_selector4_display_pines.sv"], BUILD / "iverilog.log")

    prices = leer_practica()
    cases, traces = [], {}
    for start in (1408, 9056):
        for switches, after in ((1, 8), (2, 8), (4, 8), (8, 2)):
            final, trace = simulate_trader(prices[start:start + COUNT], Selector4Trader(switches), trace=True)
            name = f"inicio_{start}_sw{switches}"
            vector = EVIDENCE / f"{name}.csv"
            with vector.open("w", newline="", encoding="ascii") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(trace[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(trace)
            traces[start, switches] = trace
            cases.append(dict(prueba=name, inicio=start, ticks=COUNT, switches=switches,
                              cambio_tick=100, switches_despues=after, patrimonio=final["equity"],
                              sha_vector=hashlib.sha256(vector.read_bytes()).hexdigest()))
    for start, a, b in ((1408, 4, 8), (9056, 2, 4)):
        if not any(x["next_decision"] != y["next_decision"]
                   for x, y in zip(traces[start, a], traces[start, b])):
            raise ValueError("El tramo no distingue las estrategias previstas.")

    def ejecutar(case):
        name = case["prueba"]
        output = run([project.tool("vvp"), str(executable),
                      "+serie=" + (EVIDENCE / f"{name}.csv").relative_to(ROOT).as_posix(),
                      "+switches=" + str(case["switches"]), "+release_ns=8000",
                      "+change_tick=100", "+after=" + str(case["switches_despues"])],
                     EVIDENCE / f"{name}.log")
        if f"PASS {COUNT}/{COUNT} respuestas, LEDs, displays" not in output:
            raise ValueError(f"La prueba de pines falló para {name}.")
        print(name, output.strip(), flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(ejecutar, cases))
    (EVIDENCE / "pines.json").write_text(json.dumps(cases, indent=2) + "\n", encoding="utf-8")
    print("PASS cuatro botones y dos tramos que distinguen sus estrategias.")


if __name__ == "__main__":
    main()
