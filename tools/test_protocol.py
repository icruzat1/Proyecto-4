#!/usr/bin/env python3
"""Run standalone SPI protocol verification without touching firmware."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build" / "protocol"
EVIDENCE = ROOT / "evidence" / "protocol"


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
    BUILD.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    sources = ["rtl/pochoco_spi_slave.v", "tb/tb_spi_protocol.sv"]
    output = ""
    result_code = 0
    commands = [[tool("iverilog"), "-g2012", "-s", "tb_spi_protocol", "-o", str(BUILD / "spi.vvp"), *sources],
                [tool("vvp"), str(BUILD / "spi.vvp")]]
    for command in commands:
        result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output += result.stdout
        result_code = result.returncode
        if result_code:
            break
    (BUILD / "protocol.log").write_text(output, encoding="utf-8")
    (EVIDENCE / "protocol.log").write_text(output, encoding="utf-8")
    manifest = {"command": "python3 tools/test_protocol.py", "platform": sys.platform,
                "exit_code": result_code,
                "sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                           for p in sources + ["tools/test_protocol.py"]}}
    (EVIDENCE / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(output.strip())
    if result_code or "PASS protocol suite:" not in output:
        raise RuntimeError("Falló prueba SPI; consulte evidence/protocol/protocol.log")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
