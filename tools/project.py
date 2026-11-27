#!/usr/bin/env python3
"""Flujo reproducible macOS/Windows: RV32E, RTL y bitstream Go Board."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

from assemble import assemble, strip_comment

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
sys.path.insert(0, str(ROOT / 'strategy'))
from channel100 import ACTIONS, LOW_CUTS, OPEN_CUTS
from variantes import TRADERS
from reference import Config, simulate as reference_simulate, simulate_trader
from generar_selector import generar as generar_selector
from generar_selector3 import generar as generar_selector3
from generar_selector4 import generar as generar_selector4
from selector3 import nombre_estrategia as nombre_selector3
from selector4 import nombre_estrategia as nombre_selector4

VARIANTS = {'baseline': ('trade.s', None), 'shift': ('trade_shift.s', 'P4_SHIFT'),
            'window': ('trade_window.s', 'P4_WINDOW'),
            'ancla': ('trade_ancla.s', None),
            'activity': ('trade_activity.s', 'P4_WINDOW'),
            'filtered': ('trade_filtered.s', 'P4_WINDOW'),
            'scaled': ('trade_scaled.s', 'P4_WINDOW'),
            'swing': ('trade_swing.s', 'P4_WINDOW'),
            'swing21': ('trade_swing21.s', 'P4_WINDOW'),
            'swing30': ('trade_swing30.s', 'P4_WINDOW'),
            'swing30_v2': ('trade_swing30_v2.s', 'P4_WINDOW'),
            'swing30_v3': ('trade_swing30_v3.s', 'P4_WINDOW'),
            'selector': ('trade_ancla.s', 'P4_WINDOW'),
            'selector3': ('trade_ancla.s', 'P4_WINDOW'),
            'selector3_display': ('trade_ancla.s', 'P4_WINDOW'),
            'selector4_display': ('trade_ancla.s', 'P4_WINDOW'),
            'swing30p': ('trade_swing30p.s', 'P4_WINDOW'),
            'channel100': ('trade_channel100.s', None),
            'channel100r': ('trade_channel100r.s', None)}


def suite_root():
    configured = os.environ.get('OSS_CAD_SUITE')
    if configured:
        return Path(configured).expanduser().resolve()
    candidate = Path.home() / 'oss-cad-suite'
    return candidate if candidate.is_dir() else None


def tool(name):
    suite = suite_root()
    suffix = '.exe' if os.name == 'nt' else ''
    if suite and (suite / 'bin' / (name + suffix)).is_file():
        return str(suite / 'bin' / (name + suffix))
    found = shutil.which(name)
    if not found:
        raise RuntimeError(f'Falta {name}. Configure OSS_CAD_SUITE o PATH.')
    return found


def run(command, log):
    env = os.environ.copy()
    suite = suite_root()
    if suite:
        env['PATH'] = str(suite / 'bin') + os.pathsep + env.get('PATH', '')
    result = subprocess.run(command, cwd=ROOT, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (BUILD / log).write_text(result.stdout, encoding='utf-8')
    # Keep detailed tool output in its log, show useful tail in terminal.
    print(result.stdout if len(result.stdout) < 2000 else result.stdout[-1200:])
    if result.returncode:
        raise RuntimeError(f'Fallo de {command[0]}. Consulte {BUILD / log}.')
    return result.stdout


def check_flash_id(output):
    match = re.search(r'flash ID:\s*((?:0x[0-9a-fA-F]{2}\s*)+)', output)
    if not match:
        raise RuntimeError('No se pudo leer la identificación de la memoria flash.')
    values = [int(value, 16) for value in re.findall(r'0x[0-9a-fA-F]{2}', match.group(1))]
    if len(values) < 3 or values[:3] in ([0xff] * 3, [0x00] * 3):
        raise RuntimeError('Identificación de flash inválida; se canceló la programación.')


def check_program_result(output):
    if not re.search(r'VERIFY\s+OK', output, re.IGNORECASE):
        raise RuntimeError('No se confirmó la verificación de la flash.')
    states = re.findall(r'cdone:\s*(high|low)', output, re.IGNORECASE)
    if not states or states[-1].lower() != 'high':
        raise RuntimeError('La FPGA no confirmó la configuración con CDONE alto.')


def labels(source):
    result, pc = {}, 0
    for line in source.splitlines():
        line = strip_comment(line)
        if not line or line.startswith('.'):
            continue
        while True:
            match = re.match(r'([A-Za-z_]\w*):\s*(.*)$', line)
            if not match:
                break
            result[match[1]], line = pc, match[2]
        if line:
            pc += 4
    return result


def assemble_firmware(args):
    source = (ROOT / 'sw' / VARIANTS[args.variant][0]).read_text(encoding='utf-8')
    if args.variant == 'selector':
        swing = (ROOT / 'sw/trade_swing30_v3.s').read_text(encoding='utf-8')
        source = generar_selector(source, swing)
        (BUILD / 'trade_selector.s').write_text(source, encoding='utf-8')
    if args.variant in ('selector3', 'selector3_display'):
        v2 = (ROOT / 'sw/trade_swing30_v2.s').read_text(encoding='utf-8')
        v3 = (ROOT / 'sw/trade_swing30_v3.s').read_text(encoding='utf-8')
        source = generar_selector3(source, v2, v3)
        (BUILD / 'trade_selector3.s').write_text(source, encoding='utf-8')
    if args.variant == 'selector4_display':
        v21 = (ROOT / 'sw/trade_swing30_v2_1.s').read_text(encoding='utf-8')
        v31 = (ROOT / 'sw/trade_swing30_v3_1.s').read_text(encoding='utf-8')
        v3 = (ROOT / 'sw/trade_swing30_v3.s').read_text(encoding='utf-8')
        source = generar_selector4(source, v21, v31, v3)
        (BUILD / 'trade_selector4.s').write_text(source, encoding='utf-8')
    if args.variant in ('channel100', 'channel100r'):
        source += (ROOT / 'sw/channel100_signal.s').read_text(encoding='utf-8')
    words = assemble(source)
    max_words = 448 if args.variant in ('selector', 'selector3', 'selector3_display', 'selector4_display') else 320 if args.variant == 'swing30p' else 256
    if len(words) > max_words:
        raise RuntimeError('El código invade los datos reservados.')
    if args.variant != 'shift' and re.search(r'^\s*slli\s', source, re.M):
        raise RuntimeError('SLLI requiere la variante shift.')
    memory = words + ['00000000'] * (512 - len(words))
    if args.variant in ('channel100', 'channel100r'):
        if len(words) > 224:
            raise RuntimeError('El código invade los umbrales desde 0x380.')
        for start, cuts in ((224, LOW_CUTS), (240, OPEN_CUTS)):
            for i, value in enumerate((*cuts, 255)):
                memory[start + i] = f'{value & 0xffffffff:08x}'
        encoded = {'0': '00000000', '1': '0000007f', '2': '000000bf'}
        for i, action in enumerate(''.join(ACTIONS)):
            memory[256 + i] = encoded[action]
    image = '\n'.join(memory) + '\n'
    (BUILD / 'trade.hex').write_text(image, encoding='ascii')
    # Yosys elaborates the default SoC before deriving the selected top instance.
    # Always provide its default baseline image, including in a fresh checkout.
    baseline_words = words if args.variant == 'baseline' else assemble(
        (ROOT / 'sw/trade.s').read_text(encoding='utf-8'))
    (ROOT / 'sw/trade.hex').write_text(
        '\n'.join(baseline_words + ['00000000'] * (512 - len(baseline_words))) + '\n',
        encoding='ascii')
    print(f'{args.variant}: {len(words)} instrucciones, {4*len(words)} bytes código; RAM 2048 bytes.')
    return labels(source)


def cells_model():
    suite = suite_root()
    candidates = [suite / 'share/yosys/ice40/cells_sim.v'] if suite else []
    if os.environ.get('YOSYS_DATDIR'):
        candidates.append(Path(os.environ['YOSYS_DATDIR']) / 'ice40/cells_sim.v')
    for path in candidates:
        if path.is_file():
            return str(path)
    raise RuntimeError('Defina OSS_CAD_SUITE o YOSYS_DATDIR para cells_sim.v.')


def manifest(args):
    files = [ROOT / 'sw' / VARIANTS[args.variant][0], ROOT / 'tb/tb_proyecto_4.sv',
             ROOT / 'tools/project.py', ROOT / 'tools/assemble.py', ROOT / 'strategy/reference.py',
             ROOT / 'strategy/variantes.py',
             ROOT / 'goboard.pcf']
    files.append(ROOT / (('strategy/swing30_protected.py' if args.variant == 'swing30p' else
                          'strategy/selector4.py' if args.variant == 'selector4_display' else
                          'strategy/selector3.py' if args.variant == 'selector3_display' else f'strategy/{args.variant}.py') if args.variant in TRADERS
                         else 'evidence/strategy/selected.json'))
    if args.variant in ('scaled', 'swing', 'swing21', 'swing30', 'swing30p', 'swing30_v2', 'swing30_v3'):
        files.append(ROOT / 'strategy/filtered.py')
    if args.variant in ('swing21', 'swing30', 'swing30p', 'swing30_v2', 'swing30_v3'):
        files.append(ROOT / 'strategy/swing.py')
    if args.variant in ('channel100', 'channel100r'):
        files.append(ROOT / 'sw/channel100_signal.s')
    if args.variant == 'channel100r':
        files.append(ROOT / 'strategy/channel100.py')
    if args.variant in ('swing30p', 'swing30_v2', 'swing30_v3'):
        files.append(ROOT / 'strategy/swing30.py')
    if args.variant == 'swing30_v3':
        files.append(ROOT / 'strategy/swing30_v2.py')
    if args.variant == 'selector':
        files.extend(ROOT / name for name in ('sw/trade_swing30_v3.s', 'tools/generar_selector.py',
                     'strategy/ancla.py', 'strategy/swing30_v3.py', 'strategy/swing30_v2.py',
                     'strategy/swing30.py', 'strategy/swing.py', 'strategy/filtered.py'))
    if args.variant in ('selector3', 'selector3_display'):
        files.extend(ROOT / name for name in ('sw/trade_swing30_v2.s', 'sw/trade_swing30_v3.s',
                     'tools/generar_selector.py', 'tools/generar_selector3.py',
                     'strategy/ancla.py', 'strategy/swing30_v3.py', 'strategy/swing30_v2.py',
                     'strategy/swing30.py', 'strategy/swing.py', 'strategy/filtered.py'))
    if args.variant == 'selector4_display':
        files.extend(ROOT / name for name in ('sw/trade_swing30_v2_1.s', 'sw/trade_swing30_v3_1.s',
                     'sw/trade_swing30_v3.s', 'tools/generar_selector.py', 'tools/generar_selector3.py',
                     'tools/generar_selector4.py', 'strategy/ancla.py', 'strategy/swing30_v2_1.py',
                     'strategy/swing30_v3_1.py', 'strategy/swing30_d6_exp.py', 'strategy/swing30_v3.py',
                     'strategy/swing30_v2.py', 'strategy/swing30.py', 'strategy/swing.py', 'strategy/filtered.py'))
    files += sorted((ROOT / 'rtl').rglob('*.v'))
    if args.action == 'sim':
        files.append(ROOT / args.series)
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as file:
        return list(csv.DictReader(file))


def verify_simulation(args):
    inputs = read_csv(ROOT / args.series)[:args.ticks]
    prices = [int(row['price']) for row in inputs]
    if args.variant in TRADERS:
        trader = (TRADERS[args.variant](args.switches) if args.variant in ('selector', 'selector3', 'selector3_display', 'selector4_display')
                  else TRADERS[args.variant]())
        financial, expected = simulate_trader(prices, trader, trace=True)
    else:
        config = Config(**json.loads((ROOT / 'evidence/strategy/selected.json').read_text()))
        financial, expected = reference_simulate(prices, config, trace=True)
    executed = read_csv(BUILD / 'decisiones.csv')
    computed = read_csv(BUILD / 'computed.csv')
    timing = read_csv(BUILD / 'timing.csv')
    if any(len(rows) != args.ticks for rows in (inputs, executed, computed, timing)):
        raise RuntimeError('Cantidad de filas incorrecta.')
    for index, (actual, next_row, target) in enumerate(zip(executed, computed, expected)):
        values = (int(actual['tick']), int(actual['precio']), int(actual['decision'], 16),
                  int(actual['caja']), int(actual['acciones']), int(actual['patrimonio']),
                  int(next_row['tick']), int(next_row['next_decision'], 16))
        wanted = (index, prices[index], int(target['decision'], 16), target['cash'],
                  target['shares'], target['equity'], index, int(target['next_decision'], 16))
        if values != wanted:
            raise RuntimeError(f'Tick {index}: RTL {values} != referencia {wanted}')
    measures = {}
    for field in ('latency_cycles', 'active_cycles', 'instructions', 'scale_cycles', 'window_cycles'):
        samples = [int(row[field]) for row in timing]
        measures[field] = dict(total=sum(samples), mean=statistics.mean(samples),
                               minimum=min(samples), maximum=max(samples))
    cpi = measures['active_cycles']['total'] / measures['instructions']['total']
    for row in timing:
        row['active_cpi'] = f"{int(row['active_cycles']) / int(row['instructions']):.8f}"
        row['active_us'] = f"{int(row['active_cycles']) / 25:.8f}"
        row['latency_us'] = f"{int(row['latency_cycles']) / 25:.8f}"
    with (BUILD / 'timing.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(timing[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(timing)
    summary = dict(variant=args.variant, ticks=args.ticks, period_ns=args.period_ns,
                   clock_hz=25000000, engine=args.engine, reference_equality='ALL executed and calculated decisions + ledgers',
                   financial=financial, timing=measures, active_cpi=cpi,
                   active_cpi_max=max(float(row['active_cpi']) for row in timing),
                   active_us_mean=measures['active_cycles']['mean'] / 25,
                   active_us_max=measures['active_cycles']['maximum'] / 25,
                   useful_ops_per_second=25000000 / measures['active_cycles']['mean'],
                   useful_operation='one price processed into a published decision; capacity excludes idle polling',
                   sha256=manifest(args))
    if args.variant in ('selector', 'selector3', 'selector3_display', 'selector4_display'):
        summary['selector'] = dict(switches_iniciales=args.switches,
                                   cambio_tick=args.switch_change_tick,
                                   switches_despues=args.switch_after,
                                   estrategia=(nombre_selector4(args.switches) if args.variant == 'selector4_display'
                                               else nombre_selector3(args.switches) if args.variant in ('selector3', 'selector3_display')
                                               else 'swing30_v3' if args.switches == 2 else 'ancla'))
    (BUILD / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'PASS equivalencia RTL/referencia: {args.ticks} ticks, patrimonio {financial["equity"]}; '
          f'latencia máxima {measures["latency_cycles"]["maximum"]} ciclos, CPI activo {cpi:.3f}.')


def simulate(args):
    pcs = assemble_firmware(args)
    source_hashes = manifest(args)
    sources = [str(p.relative_to(ROOT)) for p in sorted((ROOT / 'rtl').rglob('*.v'))]
    uses_hw_window = VARIANTS[args.variant][1] == 'P4_WINDOW'
    parameters = dict(NTICKS=args.ticks, PERIODO_NS=args.period_ns,
                      PROGRAMA=json.dumps((BUILD / 'trade.hex').relative_to(ROOT).as_posix()),
                      SERIE=json.dumps(args.series), OUTDIR=json.dumps(BUILD.relative_to(ROOT).as_posix()),
                      SCALE_START=pcs.get('escalar', pcs.get('swing_escalar', 0)),
                      SCALE_END=pcs.get('escalar', pcs.get('swing_escalar', 0)) if uses_hw_window else pcs.get('decidir', 4) - 4,
                      WINDOW_START=0 if uses_hw_window else pcs.get('ventana_llena', 0),
                      WINDOW_END=pcs['publicar'] if 'ventana_llena' in pcs and not uses_hw_window else 0,
                      HW_START=pcs.get('hw_update', pcs.get('swing_hw_update', 0)),
                      HW_END=pcs.get('hw_fin', pcs.get('swing_hw_fin', 0)),
                      SWITCHES_INICIALES=args.switches, SWITCH_CAMBIO_TICK=args.switch_change_tick,
                      SWITCHES_DESPUES=args.switch_after)
    if args.variant == 'ancla':
        parameters['SCALE_END'] = 0
    define = VARIANTS[args.variant][1]
    inputs = [*(['-D' + define] if define else []),
              cells_model(), *sources, 'tb/tb_proyecto_4.sv']
    if args.variant == 'selector':
        inputs.insert(0, '-DP4_SELECTOR')
    if args.variant in ('selector3', 'selector3_display'):
        inputs.insert(0, '-DP4_SELECTOR3')
    if args.variant == 'selector3_display':
        inputs.insert(0, '-DP4_SELECTOR3_DISPLAY')
    if args.variant == 'selector4_display':
        inputs[0:0] = ['-DP4_SELECTOR4', '-DP4_SELECTOR4_DISPLAY']
    if args.engine == 'verilator':
        # GNU Make rejects object directories containing spaces (common in course paths).
        with tempfile.TemporaryDirectory(prefix='p4_rtl_') as obj:
            run([tool('verilator'), '--binary', '--timing', '-Wno-fatal',
                 '--top-module', 'tb_proyecto_4', '--Mdir', obj,
                 *[f'-G{key}={value}' for key, value in parameters.items()], *inputs], 'compile.log')
            binary = 'Vtb_proyecto_4.exe' if os.name == 'nt' else 'Vtb_proyecto_4'
            output = run([str(Path(obj) / binary)], 'simulation.log')
    else:
        run([tool('iverilog'), '-g2012', '-s', 'tb_proyecto_4',
             *[f'-Ptb_proyecto_4.{key}={value}' for key, value in parameters.items()],
             '-o', str(BUILD / 'sim.vvp'), *inputs], 'compile.log')
        output = run([tool('vvp'), str(BUILD / 'sim.vvp')], 'simulation.log')
    if 'FAIL' in output or 'Testbenchs aprobados: 5/5' not in output:
        raise RuntimeError('La simulación no aprobó todos los chequeos.')
    if manifest(args) != source_hashes:
        raise RuntimeError('Las fuentes cambiaron durante la simulación; repetir antes de archivar.')
    verify_simulation(args)


def build(args):
    assemble_firmware(args)
    source_hashes = manifest(args)
    relative = BUILD.relative_to(ROOT).as_posix()
    define = VARIANTS[args.variant][1]
    options = f'-D {define} ' if define else ''
    if args.variant == 'selector':
        options += '-D P4_SELECTOR '
    if args.variant in ('selector3', 'selector3_display'):
        options += '-D P4_SELECTOR3 '
    if args.variant == 'selector3_display':
        options += '-D P4_SELECTOR3_DISPLAY '
    if args.variant == 'selector4_display':
        options += '-D P4_SELECTOR4 -D P4_SELECTOR4_DISPLAY '
    options += f'-D P4_MEMFILE="{relative}/trade.hex" '
    script = (f'read_verilog {options}rtl/*.v rtl/espino_core/*.v; '
              f'synth_ice40 -top trade_top -json {relative}/trade.json; stat')
    synth = run([tool('yosys'), '-p', script], 'synthesis.log')
    route = run([tool('nextpnr-ice40'), '--hx1k', '--package', 'vq100', '--freq', '25',
                 '--json', f'{relative}/trade.json', '--pcf', 'goboard.pcf',
                 '--asc', f'{relative}/trade.asc'], 'place_route.log')
    run([tool('icepack'), f'{relative}/trade.asc', f'{relative}/trade.bin'], 'icepack.log')
    if manifest(args) != source_hashes:
        raise RuntimeError('Las fuentes cambiaron durante la síntesis; repetir antes de archivar.')
    data = json.loads((BUILD / 'trade.json').read_text())
    types = [cell['type'] for cell in data['modules']['trade_top']['cells'].values()]
    frequency = re.findall(r'Max frequency for clock .*?: ([0-9.]+) MHz', route)
    utilization = re.search(r'ICESTORM_LC:\s+(\d+)/\s*(\d+)', route)
    result = dict(variant=args.variant, clock_target_mhz=25,
                  lut4=types.count('SB_LUT4'), bram=types.count('SB_RAM40_4K'),
                  logic_cells=int(utilization[1]) if utilization else None,
                  fmax_mhz=float(frequency[-1]) if frequency else None,
                  bitstream_bytes=(BUILD / 'trade.bin').stat().st_size,
                  bitstream_sha256=hashlib.sha256((BUILD / 'trade.bin').read_bytes()).hexdigest(),
                  sha256=manifest(args), physical_test=False)
    (BUILD / 'resources.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'sha256'}, indent=2))


def versions(args):
    data = {'python': sys.version, 'platform': sys.platform}
    for name, flag in [('iverilog', '-V'), ('yosys', '-V'), ('nextpnr-ice40', '--version')]:
        data[name] = run([tool(name), flag], name + '_version.log').strip()
    (BUILD / 'versions.json').write_text(json.dumps(data, indent=2), encoding='utf-8')


def archive(args):
    kind = 'rtl' if args.action == 'sim' else 'synthesis'
    target = ROOT / 'evidence' / kind / args.variant / args.tag
    target.mkdir(parents=True, exist_ok=True)
    names = (['decisiones.csv', 'computed.csv', 'timing.csv', 'compile.log', 'simulation.log', 'summary.json']
             if args.action == 'sim' else
             ['synthesis.log', 'place_route.log', 'icepack.log', 'resources.json', 'trade.bin', 'trade.hex'])
    if args.action == 'build' and args.variant == 'selector':
        names.append('trade_selector.s')
    if args.action == 'build' and args.variant in ('selector3', 'selector3_display'):
        names.append('trade_selector3.s')
    if args.action == 'build' and args.variant == 'selector4_display':
        names.append('trade_selector4.s')
    for name in names:
        shutil.copyfile(BUILD / name, target / name)
    print('Evidencia guardada:', target.relative_to(ROOT))


def main():
    global BUILD
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['assemble', 'sim', 'build', 'program', 'versions'])
    parser.add_argument('--variant', choices=VARIANTS, default='baseline')
    parser.add_argument('--ticks', type=int, default=20000)
    parser.add_argument('--period-ns', type=int, choices=[100000, 1000000, 10000000], default=100000)
    parser.add_argument('--series', default='tb/practica.csv')
    parser.add_argument('--engine', choices=['iverilog', 'verilator'], default='iverilog',
                        help='Simulador RTL. Icarus comprueba también valores X en MISO.')
    parser.add_argument('--tag', default='full', help='Subcarpeta reproducible, letras/dígitos/guión bajo')
    parser.add_argument('--switches', type=int, choices=range(16), default=0,
                        help='Estado inicial de los cuatro pulsadores.')
    parser.add_argument('--switch-change-tick', type=int, default=-1,
                        help='Tick en que cambian los pulsadores durante la simulación.')
    parser.add_argument('--switch-after', type=int, choices=range(16), default=0,
                        help='Estados de los pulsadores tras el cambio simulado.')
    parser.add_argument('--archive', action='store_true', help='Conserva resultados en evidence/')
    args = parser.parse_args()
    if args.switch_change_tick < -1:
        parser.error('El tick de cambio debe ser -1 o un tick no negativo.')
    if args.switch_change_tick == 0:
        parser.error('El cambio simulado entre ticks debe ocurrir a partir del tick 1.')
    if not re.fullmatch(r'[A-Za-z0-9_]+', args.tag) or not 1 <= args.ticks <= 20000:
        parser.error('Tag inválido o ticks fuera de 1..20000.')
    if Path(args.series).is_absolute() or '..' in Path(args.series).parts:
        parser.error('--series debe ser una ruta relativa dentro del repositorio.')
    BUILD = ROOT / 'build' / args.variant / args.tag
    BUILD.mkdir(parents=True, exist_ok=True)
    try:
        if args.action == 'assemble':
            assemble_firmware(args)
        elif args.action == 'sim':
            simulate(args)
        elif args.action == 'versions':
            versions(args)
        else:
            build(args)
            if args.action == 'program':
                programmer = tool('iceprog')
                check_flash_id(run([programmer, '-t'], 'flash_id.log'))
                output = run([programmer, str(BUILD / 'trade.bin')], 'program.log')
                check_program_result(output)
        if args.archive and args.action in ('sim', 'build'):
            archive(args)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f'ERROR: {error}\n')


if __name__ == '__main__':
    main()
