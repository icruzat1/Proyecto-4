#!/usr/bin/env python3
"""Audita las pruebas RTL de ambas prácticas y produce una comparación trazable.

Las simulaciones deben existir previamente en evidence/rtl; ver los comandos en
evidence/competition/comparacion_meta_selector/README.md. No modifica las series.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "strategy"))
sys.path.insert(0, str(ROOT / "tools"))

from ancla import AnclaTrader
from comparar_practicas import medir
from reference import simulate_trader
from swing30 import Swing30Trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader

META_HASH = "fed122e0a9861276d76b1396b264fd34077c280c80fe6b356b6971d55242da3f"
PRACTICA_HASH = "9db90594ce790c7d046f4045a0affcefdb04012a7f2e2ab989ba45d15794ec7f"
HEX_HASH = "7f19a480dd1ebddecfd44c3638d3ecb8a4a5af51b019edb14c46799777256cee"
BITSTREAM_HASH = "7fdca2f76efc828fc2d49bbbf0e73fd3810ae7f34dcae17a12ff0e7352f6c934"
OUT = ROOT / "evidence/competition/comparacion_meta_selector"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prices(name, expected_hash):
    path = ROOT / "tb" / name
    require(sha(path) == expected_hash, f"Hash inesperado: {path}")
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == ["tick", "price"], f"Cabecera inválida: {path}")
        result = []
        for tick, row in enumerate(reader):
            price = int(row["price"])
            require(int(row["tick"]) == tick and 1 <= price <= 255,
                    f"Precio o tick inválido en {path}, tick {tick}")
            result.append(price)
    require(len(result) == 20_000, f"Número de ticks incorrecto: {path}")
    return result


def audit_run(label, series_name, series_hash, data, relative_dir, trader, switch=None):
    directory = ROOT / "evidence/rtl" / relative_dir
    summary = json.loads((directory / "summary.json").read_text())
    require(summary["ticks"] == len(data), f"Ticks RTL incorrectos: {label}")
    require(summary["sha256"]["tb/" + series_name] == series_hash,
            f"La simulación utilizó otra serie: {label}")
    require(summary["reference_equality"] == "ALL executed and calculated decisions + ledgers",
            f"No está registrada la equivalencia: {label}")
    require("Testbenchs aprobados: 5/5" in (directory / "simulation.log").read_text(),
            f"No pasaron las comprobaciones RTL: {label}")
    if switch is not None:
        require(summary["selector"]["switches_iniciales"] == switch,
                f"Posición del selector incorrecta: {label}")
        require(summary["selector"]["cambio_tick"] == -1,
                f"La selección cambió durante la prueba: {label}")

    with (directory / "decisiones.csv").open(newline="") as stream:
        decisions = list(csv.DictReader(stream))
    with (directory / "computed.csv").open(newline="") as stream:
        computed = list(csv.DictReader(stream))
    _, reference = simulate_trader(data, trader(), trace=True)
    require(len(decisions) == len(computed) == len(reference) == len(data),
            f"Traza incompleta: {label}")
    digest = hashlib.sha256()
    names = (("tick", "tick"), ("precio", "price"), ("decision", "decision"),
             ("caja", "cash"), ("acciones", "shares"), ("patrimonio", "equity"))
    jump_rows = []
    for tick, (actual, next_row, expected) in enumerate(zip(decisions, computed, reference)):
        require(int(next_row["tick"]) == tick, f"Tick calculado distinto: {label}, {tick}")
        for source, target in names:
            require(str(actual[source]) == str(expected[target]),
                    f"Desacuerdo {label}, tick {tick}, campo {source}")
        require(next_row["next_decision"] == expected["next_decision"],
                f"Próxima decisión distinta: {label}, tick {tick}")
        require(int(actual["caja"]) >= 0 and int(actual["acciones"]) >= 0,
                f"Cartera inválida: {label}, tick {tick}")
        require(int(actual["patrimonio"]) == int(actual["caja"]) +
                int(actual["acciones"]) * int(actual["precio"]),
                f"Patrimonio inválido: {label}, tick {tick}")
        digest.update(bytes((int(actual["decision"], 16), int(next_row["next_decision"], 16))))
        if series_name == "practica_meta.csv" and tick in (17199, 17200):
            jump_rows.append(dict(estrategia=label, **actual))
    metrics = medir(reference)
    financial = summary["financial"]
    for measured, recorded in (("patrimonio", "equity"), ("ordenes", "orders"),
                               ("comisiones", "commissions"),
                               ("caida_max_unidades", "max_drawdown")):
        require(metrics[measured] == financial[recorded], f"Resumen distinto: {label}, {measured}")
    emulator = directory / "emulador.json"
    if emulator.exists():
        emu = json.loads(emulator.read_text())
        require(emu["series_sha256"] == series_hash and emu["ticks"] == len(data),
                f"Emulador usó otra serie: {label}")
        require(emu["decision_bytes_sha256"] == digest.hexdigest(),
                f"Emulador y RTL difieren en decisiones: {label}")
        require(emu["equity"] == metrics["patrimonio"], f"Patrimonio del emulador distinto: {label}")
    return (dict(practica=series_name, estrategia=label, **metrics), jump_rows,
            dict(archivo=relative_dir, selector=switch, ticks=len(data),
                 latencia_max_ciclos=summary["timing"]["latency_cycles"]["maximum"],
                 decisiones_sha256=digest.hexdigest(), emulador_verificado=emulator.exists()))


def benchmark(series_name, data, buy):
    initial = 10_000
    shares = (initial - 5) // data[0] if buy else 0
    cash = initial - 5 - shares * data[0] if buy else initial
    values = [cash + shares * p for p in data]
    peak, max_abs, max_pct = initial, 0, 0.0
    for value in values:
        peak = max(peak, value)
        max_abs = max(max_abs, peak - value)
        max_pct = max(max_pct, 100 * (peak - value) / peak)
    return dict(practica=series_name,
                estrategia="comprar_y_mantener_banco" if buy else "no_operar",
                patrimonio_inicial=initial, patrimonio=values[-1], cambio=values[-1] - initial,
                caja=cash, acciones=shares, ordenes=int(buy), comisiones=5 * int(buy),
                caida_max_unidades=max_abs, caida_max_pct=round(max_pct, 4))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    meta = prices("practica_meta.csv", META_HASH)
    multi = prices("practica.csv", PRACTICA_HASH)
    image = ROOT / "evidence/synthesis/selector/candidata"
    require(sha(image / "trade.bin") == BITSTREAM_HASH, "Imagen binaria distinta")
    require(sha(image / "trade.hex") == HEX_HASH, "Firmware seleccionado distinto")
    require(json.loads((image / "resources.json").read_text())["bitstream_sha256"] == BITSTREAM_HASH,
            "La imagen no coincide con su manifiesto")
    entries = [
        ("practica_meta.csv", META_HASH, meta, "Ancla (SW1)", "selector/comparacion_meta_ancla", AnclaTrader, 1),
        ("practica_meta.csv", META_HASH, meta, "Swing30 v3 (SW2)", "selector/comparacion_meta_swing", Swing30V3Trader, 2),
        ("practica_meta.csv", META_HASH, meta, "Swing30 original", "swing30/comparacion_meta", Swing30Trader, None),
        ("practica_meta.csv", META_HASH, meta, "Swing30 v2", "swing30_v2/comparacion_meta", Swing30V2Trader, None),
        ("practica.csv", PRACTICA_HASH, multi, "Ancla (SW1)", "selector/comparacion_practica_ancla", AnclaTrader, 1),
        ("practica.csv", PRACTICA_HASH, multi, "Swing30 v3 (SW2)", "selector/comparacion_practica_swing", Swing30V3Trader, 2),
        ("practica.csv", PRACTICA_HASH, multi, "Swing30 v2", "swing30_v2/comparacion_practica", Swing30V2Trader, None),
    ]
    metrics, jumps, runs = [], [], []
    for series_name, series_hash, data, label, directory, trader, switch in entries:
        if switch is not None:
            tag = directory.split("/")[1]
            require(sha(ROOT / "build/selector" / tag / "trade.hex") == HEX_HASH,
                    f"La prueba {directory} no utilizó el firmware del selector")
        result, selected_rows, run = audit_run(label, series_name, series_hash, data, directory, trader, switch)
        metrics.append(result)
        jumps.extend(selected_rows)
        runs.append(run)
        print(series_name, label, result["patrimonio"], result["ordenes"], result["caida_max_pct"])
    for series_name, data in (("practica_meta.csv", meta), ("practica.csv", multi)):
        metrics.extend((benchmark(series_name, data, False), benchmark(series_name, data, True)))
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "resumen.csv", metrics)
    write_csv(OUT / "salto_meta.csv", jumps)
    audit = dict(input_sha256={"tb/practica_meta.csv": META_HASH, "tb/practica.csv": PRACTICA_HASH},
                 firmware_selector_sha256=HEX_HASH, bitstream_selector_sha256=BITSTREAM_HASH,
                 capital_inicial=10_000, comision_por_orden=5, pruebas=runs)
    (OUT / "auditoria.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n")
    print("Comparación y auditoría guardadas en", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
