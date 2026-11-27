#!/usr/bin/env python3
"""Independent RV32E instruction model; this is NOT an RTL timing simulation.

An incoming price becomes available at each call to receive(). Execution stops
at the next DECISION store, so instruction counts exclude inter-tick idle time.
The first count includes boot instructions. MMIO window computation is atomic;
its hardware FSM latency must be measured separately in the RTL testbench.
"""
import argparse
from collections import Counter, deque
import csv
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import statistics
import sys

from assemble import assemble
from generar_selector import generar as generar_selector
from generar_selector3 import generar as generar_selector3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
from variantes import TRADERS
from reference import Config, Trader  # noqa: E402

COMPETITION_VARIANTS = ('ancla', 'activity', 'filtered', 'scaled', 'swing', 'swing21',
                        'swing30', 'swing30_v2', 'swing30_v3', 'swing30p', 'selector', 'selector3',
                        'selector3_display')

MASK = (1 << 32) - 1
SPI = 0x80010000
PERIPH = 0x80000000
WINDOW = 0x80020000


def signed(value, bits=32):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


class Machine:
    """Decode binary words independently of assembler encode()."""
    def __init__(self, words, variant='baseline', switches=0):
        if variant not in ('baseline', 'shift', 'window'):
            raise ValueError('Unknown hardware variant')
        if not 0 < len(words) <= 512:
            raise ValueError('Program must contain 1..512 words')
        self.variant = variant
        self.switches = switches & 15
        self.leds = 0
        self.ram = [int(word, 16) if isinstance(word, str) else word for word in words]
        self.code_bytes = len(self.ram) * 4
        self.ram += [0] * (512 - len(self.ram))
        self.reg = [0] * 16
        self.pc = 0
        self.price = None
        self.decision = None
        self.last_price = 0
        self.window = deque()
        self.window_sum = 0
        self.window_difference = 0
        self.instructions = 0
        self.pc_counts = Counter()
        self.op_counts = Counter()

    def _register(self, number):
        if number > 15:
            raise RuntimeError(f'RV32E register x{number} at PC 0x{self.pc:x}')
        return self.reg[number]

    @staticmethod
    def _aligned(address):
        if address % 4:
            raise RuntimeError(f'Unaligned word address 0x{address:08x}')

    def read(self, address):
        self._aligned(address)
        if 0 <= address < 2048:
            return self.ram[address // 4]
        if address == SPI:
            return int(self.price is not None)
        if address == SPI + 4:
            if self.price is None:
                raise RuntimeError('PRICE read without a new price')
            self.last_price, self.price = self.price, None
            return self.last_price
        if address == PERIPH + 8:
            return self.switches
        if self.variant == 'window' and address == WINDOW + 4:
            return self.window_difference & MASK
        if self.variant == 'window' and address == WINDOW + 8:
            return 0  # Atomic instruction-level model: busy is already clear.
        raise RuntimeError(f'Unmapped word read 0x{address:08x}')

    def write(self, address, value):
        self._aligned(address)
        value &= MASK
        if 0 <= address < 2048:
            if address < self.code_bytes:
                raise RuntimeError(f'Write overlaps firmware at 0x{address:08x}')
            self.ram[address // 4] = value
        elif address == PERIPH + 4:
            self.leds = value & 15
        elif address == SPI + 8:
            if self.price is not None:
                raise RuntimeError('DECISION written before reading the new price')
            self.decision = value & 255
        elif self.variant == 'window' and address == WINDOW:
            price = value & 255
            self.window_difference = 64 * price - self.window_sum
            if len(self.window) == 64:
                self.window_sum -= self.window.popleft()
            self.window.append(price)
            self.window_sum += price
        else:
            raise RuntimeError(f'Unmapped word write 0x{address:08x}')

    def step(self):
        self._aligned(self.pc)
        if not 0 <= self.pc < self.code_bytes:
            raise RuntimeError(f'PC outside program: 0x{self.pc:08x}')
        instruction = self.ram[self.pc // 4]
        opcode = instruction & 0x7f
        rd = (instruction >> 7) & 31
        funct3 = (instruction >> 12) & 7
        rs1 = (instruction >> 15) & 31
        rs2 = (instruction >> 20) & 31
        funct7 = instruction >> 25
        next_pc, result, operation = (self.pc + 4) & MASK, None, None
        if opcode == 0x37:
            operation, result = 'lui', instruction & 0xfffff000
        elif opcode == 0x13:
            left = self._register(rs1)
            immediate = signed(instruction >> 20, 12)
            if funct3 == 0:
                operation, result = 'addi', left + immediate
            elif funct3 == 7:
                operation, result = 'andi', left & immediate
            elif funct3 == 1 and funct7 == 0 and self.variant == 'shift':
                operation, result = 'slli', left << rs2
        elif opcode == 0x33:
            left, right = self._register(rs1), self._register(rs2)
            if funct3 == 0 and funct7 == 0:
                operation, result = 'add', left + right
            elif funct3 == 0 and funct7 == 0x20:
                operation, result = 'sub', left - right
        elif opcode == 0x03 and funct3 == 2:
            operation = 'lw'
            address = (self._register(rs1) + signed(instruction >> 20, 12)) & MASK
            result = self.read(address)
        elif opcode == 0x23 and funct3 == 2:
            operation = 'sw'
            immediate = signed(((instruction >> 25) << 5) | ((instruction >> 7) & 31), 12)
            self.write((self._register(rs1) + immediate) & MASK, self._register(rs2))
        elif opcode == 0x63:
            left, right = self._register(rs1), self._register(rs2)
            offset = (((instruction >> 31) & 1) << 12
                      | ((instruction >> 7) & 1) << 11
                      | ((instruction >> 25) & 63) << 5
                      | ((instruction >> 8) & 15) << 1)
            offset = signed(offset, 13)
            take = False
            if funct3 == 0:
                operation, take = 'beq', left == right
            elif funct3 == 1:
                operation, take = 'bne', left != right
            elif funct3 == 4:
                operation, take = 'blt', signed(left) < signed(right)
            if take:
                next_pc = (self.pc + offset) & MASK
        elif opcode == 0x6f:
            operation, result = 'jal', next_pc
            offset = (((instruction >> 31) & 1) << 20
                      | ((instruction >> 12) & 255) << 12
                      | ((instruction >> 20) & 1) << 11
                      | ((instruction >> 21) & 1023) << 1)
            next_pc = (self.pc + signed(offset, 21)) & MASK
        if operation is None:
            raise RuntimeError(f'Unsupported instruction 0x{instruction:08x} at PC 0x{self.pc:x}')
        if result is not None:
            self._register(rd)  # Validate register even when writing x0.
            if rd:
                self.reg[rd] = result & MASK
        self.pc_counts[self.pc] += 1
        self.op_counts[operation] += 1
        self.instructions += 1
        self.pc = next_pc

    def receive(self, price, instruction_limit=10000):
        if not 1 <= price <= 255:
            raise ValueError('Price must be in 1..255')
        if self.price is not None:
            raise RuntimeError('Previous price was not consumed')
        self.price, self.decision = price, None
        start = self.instructions
        while self.decision is None:
            if self.instructions - start >= instruction_limit:
                raise RuntimeError(f'No DECISION after {instruction_limit} instructions')
            self.step()
        return self.decision, self.instructions - start


def verify(prices, words, variant, config, switches=0):
    if variant in COMPETITION_VARIANTS:
        machine = Machine(words, 'baseline' if variant == 'ancla' else 'window', switches=switches)
        reference = TRADERS[variant](switches) if variant in ('selector', 'selector3', 'selector3_display') else TRADERS[variant]()
    else:
        machine, reference = Machine(words, variant), Trader(config)
    cash, shares, pending, orders, peak, drawdown = 10000, 0, 0, 0, 10000, 0
    rows, counts = [], []
    for tick, price in enumerate(prices):
        # Independent master ledger, applied BEFORE computing this tick's order.
        quantity, action = pending & 63, pending >> 6
        if action == 1:
            quantity = min(quantity, max(0, (cash - 5) // price))
            if quantity:
                cash, shares, orders = cash - quantity * price - 5, shares + quantity, orders + 1
        elif action == 2:
            quantity = min(quantity, shares)
            if quantity and cash + quantity * price >= 5:
                cash, shares, orders = cash + quantity * price - 5, shares - quantity, orders + 1
        expected = reference.receive(price)
        actual, count = machine.receive(price)
        actual_state = (actual, cash, shares, machine.reg[2], machine.reg[3])
        expected_state = (expected, reference.account.cash, reference.account.shares,
                          reference.account.cash, reference.account.shares)
        if actual_state != expected_state:
            raise RuntimeError(f'Tick {tick}, price {price}: '
                               f'(decision, cash, shares, x2, x3) {actual_state} != {expected_state}')
        equity = cash + shares * price
        peak, drawdown = max(peak, equity), max(drawdown, max(peak, equity) - equity)
        rows.append(dict(tick=tick, price=price, decision=f'{pending:02x}',
                         next_decision=f'{actual:02x}', cash=cash, shares=shares,
                         equity=equity, instructions=count))
        counts.append(count)
        pending = actual
    if not counts:
        raise ValueError('Price series is empty')
    report = dict(model='RV32E instruction model, NOT RTL and NOT cycle-accurate',
                  variant=variant, config=asdict(config) if config is not None else
                  {'strategy': variant, 'reference': f'strategy/{"selector3" if variant == "selector3_display" else variant}.py'}, ticks=len(counts),
                  equality='all calculated decisions and external/internal ledgers match reference',
                  equity=rows[-1]['equity'], orders=orders, commissions=orders * 5,
                  max_drawdown=drawdown,
                  instruction_scope='price injection through DECISION store; boot included on tick 0; idle polling excluded',
                  instructions=dict(total=sum(counts), mean=statistics.mean(counts),
                                    median=statistics.median(counts), minimum=min(counts),
                                    maximum=max(counts), first_tick=counts[0]),
                  instruction_histogram=dict(sorted(machine.op_counts.items())),
                  pc_histogram={f'0x{pc:04x}': count for pc, count in sorted(machine.pc_counts.items())})
    # Same digest across variants means identical ordered (executed,next) bytes.
    decision_bytes = bytes(value for row in rows for value in
                           (int(row['decision'], 16), int(row['next_decision'], 16)))
    report['decision_bytes_sha256'] = hashlib.sha256(decision_bytes).hexdigest()
    report['decision_digest_format'] = 'for each tick: executed byte, next byte; no header'
    return report, rows


def read_prices(path, ticks=None):
    values = []
    with Path(path).open(newline='', encoding='utf-8') as file:
        for index, row in enumerate(csv.DictReader(file)):
            if ticks is not None and index >= ticks:
                break
            price = int(row['price'])
            if int(row['tick']) != index or not 1 <= price <= 255:
                raise ValueError(f'Invalid price row {index}')
            values.append(price)
    if ticks is not None and len(values) != ticks:
        raise ValueError('Requested more ticks than the series contains')
    return values


def stress_series():
    """Deterministic boundary and random-walk inputs shared by all variants."""
    series = [('flat', [128] * 2000),
              ('up', [1 + min(254, i // 8) for i in range(2040)]),
              ('down', [255 - min(254, i // 8) for i in range(2040)]),
              ('alternating_extremes', [1, 255] * 1000)]
    rng = random.Random(4)
    for index in range(10):
        values = [128]
        for _ in range(1999):
            values.append(max(1, min(255, values[-1] + rng.choice((-2, -1, 0, 1, 2)))))
        series.append((f'random_walk_{index}', values))
    return series


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', choices=('baseline', 'shift', 'window', *COMPETITION_VARIANTS), default='baseline')
    parser.add_argument('--series', type=Path, default=ROOT / 'tb/practica.csv')
    parser.add_argument('--ticks', type=int)
    parser.add_argument('--output', type=Path, help='JSON report; optional trace shares its stem')
    parser.add_argument('--trace', action='store_true', help='Write CSV next to --output')
    parser.add_argument('--stress', action='store_true', help='Also verify 14 deterministic synthetic series')
    parser.add_argument('--switches', type=int, choices=range(8), default=0,
                        help='selector3: 1 Ancla, 2 Swing30 v2, 4 Swing30 v3')
    args = parser.parse_args()
    if args.ticks is not None and args.ticks < 1:
        parser.error('--ticks must be positive')
    if args.trace and args.output is None:
        parser.error('--trace requires --output')
    filename = 'trade.s' if args.variant == 'baseline' else f'trade_{args.variant}.s'
    source = ROOT / 'sw' / filename
    try:
        config = None if args.variant in COMPETITION_VARIANTS else Config(**json.loads(
            (ROOT / 'evidence/strategy/selected.json').read_text()))
        if args.variant == 'selector':
            source_text = generar_selector((ROOT / 'sw/trade_ancla.s').read_text(encoding='utf-8'),
                                           (ROOT / 'sw/trade_swing30_v3.s').read_text(encoding='utf-8'))
        elif args.variant in ('selector3', 'selector3_display'):
            source_text = generar_selector3((ROOT / 'sw/trade_ancla.s').read_text(encoding='utf-8'),
                                            (ROOT / 'sw/trade_swing30_v2.s').read_text(encoding='utf-8'),
                                            (ROOT / 'sw/trade_swing30_v3.s').read_text(encoding='utf-8'))
        else:
            source_text = source.read_text(encoding='utf-8')
        words = assemble(source_text)
        report, rows = verify(read_prices(args.series, args.ticks), words, args.variant, config, args.switches)
        if args.stress:
            report['stress'] = []
            for name, prices in stress_series():
                result, _ = verify(prices, words, args.variant, config, args.switches)
                report['stress'].append(dict(series=name, ticks=len(prices),
                                             equity=result['equity'], orders=result['orders'],
                                             max_drawdown=result['max_drawdown'],
                                             max_instructions=result['instructions']['maximum'],
                                             decision_bytes_sha256=result['decision_bytes_sha256']))
        report['source_sha256'] = hashlib.sha256(source_text.encode('utf-8')).hexdigest()
        report['series_sha256'] = hashlib.sha256(args.series.read_bytes()).hexdigest()
        rendered = json.dumps(report, indent=2) + '\n'
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding='utf-8')
            if args.trace:
                with args.output.with_suffix('.csv').open('w', newline='', encoding='utf-8') as file:
                    writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
                    writer.writeheader()
                    writer.writerows(rows)
        summary = {key: report[key] for key in ('model', 'variant', 'ticks', 'equality', 'equity', 'orders', 'instructions')}
        if args.stress:
            summary['synthetic_series_passed'] = len(report['stress'])
        print(json.dumps(summary, indent=2))
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f'ERROR: {error}\n')


if __name__ == '__main__':
    main()
