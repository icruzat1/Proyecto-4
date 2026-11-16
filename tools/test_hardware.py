#!/usr/bin/env python3
"""Independent deterministic RTL tests for the two optional accelerators."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "unit_hardware"


def tool(name):
    suite = Path(os.environ.get("OSS_CAD_SUITE", Path.home() / "oss-cad-suite"))
    binary = suite / "bin" / (name + (".exe" if os.name == "nt" else ""))
    if binary.is_file():
        return str(binary)
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f"Falta {name}; configure OSS_CAD_SUITE o PATH")
    return found


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cases = [
        ("alu_baseline", "tb_alu_shift_unit", [], ["rtl/espino_core/espino_alu.v", "tb/tb_alu_shift_unit.sv"]),
        ("alu_shift", "tb_alu_shift_unit", ["-DP4_SHIFT"], ["rtl/espino_core/espino_alu.v", "tb/tb_alu_shift_unit.sv"]),
        ("window", "tb_window_unit", [], ["rtl/pochoco_window.v", "tb/tb_window_unit.sv"]),
    ]
    suite = Path(os.environ.get("OSS_CAD_SUITE", Path.home() / "oss-cad-suite"))
    cells = suite / "share/yosys/ice40/cells_sim.v"
    if not cells.is_file():
        cells = Path(os.environ.get("YOSYS_DATDIR", "")) / "ice40/cells_sim.v"
    if not cells.is_file():
        raise RuntimeError("Defina OSS_CAD_SUITE o YOSYS_DATDIR para cells_sim.v")
    soc_sources = [str(p.relative_to(ROOT)) for p in sorted((ROOT / "rtl").rglob("*.v"))]
    cases.append(("window_bus", "tb_window_bus", ["-DP4_WINDOW"],
                  [str(cells), *soc_sources, "tb/tb_window_bus.sv"]))
    for name, top, defines, sources in cases:
        compiled = OUTPUT / (name + ".vvp")
        commands = [[tool("iverilog"), "-g2012", "-s", top, *defines,
                     "-o", str(compiled), *sources], [tool("vvp"), str(compiled)]]
        output = ""
        for command in commands:
            result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            output += result.stdout
            (OUTPUT / (name + ".log")).write_text(output, encoding="utf-8")
            if result.returncode:
                raise RuntimeError(f"Fallo en {name}: {result.stdout}")
        if "PASS " not in output:
            raise RuntimeError(f"Test {name} termino sin evidencia PASS")
        print(output.strip())


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
