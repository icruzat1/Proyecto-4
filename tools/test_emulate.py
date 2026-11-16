"""Checks for the independent instruction model, not a hardware verification."""
import unittest

from assemble import assemble
from emulate import Machine, SPI, WINDOW, ROOT


class InstructionModelTests(unittest.TestCase):
    def test_arithmetic_wrap_sign_extension_and_x0(self):
        machine = Machine(assemble('''
            addi x1, x0, -1
            addi x2, x1, 1
            add x3, x1, x1
            sub x4, x0, x1
            andi x5, x3, -2
            lui x6, 0x80000
            addi x0, x6, 42
        '''))
        for _ in range(7):
            machine.step()
        self.assertEqual(machine.reg[:7], [0, 0xffffffff, 0, 0xfffffffe, 1, 0xfffffffe, 0x80000000])

    def test_signed_branch_backward_and_jal_link(self):
        machine = Machine(assemble('''
            addi x1, x0, -3
        loop: addi x1, x1, 1
            blt x1, x0, loop
            jal x2, done
            addi x1, x0, 99
        done: bne x1, x0, loop
            beq x0, x0, end
            addi x1, x0, 77
        end: addi x3, x2, 0
        '''))
        for _ in range(11):
            machine.step()
        self.assertEqual(machine.reg[1:4], [0, 16, 16])
        self.assertEqual(machine.pc, 36)

    def test_store_load_word_and_negative_offset(self):
        machine = Machine(assemble('''
            addi x1, x0, 1028
            addi x2, x0, -16
            sw x2, -4(x1)
            lw x3, -4(x1)
        '''))
        for _ in range(4):
            machine.step()
        self.assertEqual(machine.reg[3], 0xfffffff0)
        self.assertEqual(machine.ram[256], 0xfffffff0)

    def test_invalid_memory_and_instruction_fail(self):
        machine = Machine([0x13])
        for address in (2, 2048, 0xfffffffc):
            with self.subTest(address=address), self.assertRaises(RuntimeError):
                machine.read(address)
            with self.subTest(address=address), self.assertRaises(RuntimeError):
                machine.write(address, 7)
        with self.assertRaisesRegex(RuntimeError, 'overlaps'):
            machine.write(0, 7)
        with self.assertRaisesRegex(RuntimeError, 'Unsupported'):
            Machine([0xffffffff]).step()
        with self.assertRaisesRegex(RuntimeError, 'RV32E'):
            Machine([0x00000813]).step()  # addi x16,x0,0
        machine.pc = 4
        with self.assertRaisesRegex(RuntimeError, 'outside'):
            machine.step()
        machine.pc = 2
        with self.assertRaisesRegex(RuntimeError, 'Unaligned'):
            machine.step()

    def test_shift_mask_and_variant_guard(self):
        # Explicit binary encodings keep this test independent of assembler SLLI support.
        machine = Machine([0xfff00093, 0x01f09113, 0x00109193], variant='shift')
        for _ in range(3):
            machine.step()
        self.assertEqual(machine.reg[2:4], [0x80000000, 0xfffffffe])
        with self.assertRaisesRegex(RuntimeError, 'Unsupported'):
            Machine([0x00109193]).step()
        with self.assertRaisesRegex(RuntimeError, 'Unsupported'):
            Machine([0x02109193], variant='shift').step()  # Illegal shift funct7.

    def test_price_consumption_and_persistent_program(self):
        machine = Machine(assemble('''
            lui x1, 0x80010
        wait: lw x2, 0(x1)
            beq x2, x0, wait
            lw x3, 4(x1)
            sw x3, 8(x1)
            jal x0, wait
        '''))
        self.assertEqual(machine.receive(17), (17, 5))
        self.assertEqual(machine.receive(255), (255, 5))
        self.assertEqual(machine.read(SPI), 0)
        with self.assertRaisesRegex(RuntimeError, 'without a new price'):
            machine.read(SPI + 4)
        machine.price = 3
        with self.assertRaisesRegex(RuntimeError, 'before reading'):
            machine.write(SPI + 8, 0)

    def test_window_uses_previous_64_and_wraps(self):
        machine = Machine([0x13], variant='window')
        history = []
        for price in [1, 255, 128, 2] * 100:
            previous_sum = sum(history[-64:])
            machine.write(WINDOW, price)
            self.assertEqual(machine.read(WINDOW + 4), (64 * price - previous_sum) & 0xffffffff)
            self.assertEqual(machine.read(WINDOW + 8), 0)
            history.append(price)
            self.assertEqual(machine.window_sum, sum(history[-64:]))
        with self.assertRaisesRegex(RuntimeError, 'Unmapped'):
            Machine([0x13]).write(WINDOW, 1)

    def test_nonresponsive_firmware_is_bounded(self):
        machine = Machine(assemble('again: jal x0, again'))
        with self.assertRaisesRegex(RuntimeError, 'No DECISION'):
            machine.receive(100, instruction_limit=10)


class FirmwareBoundaryTests(unittest.TestCase):
    """Directed state injection exercises paths scarce in the practice series.

    These tests check assembled code, not only the Python reference. Testbench
    state injection is deliberately separate from natural market simulations.
    """
    @staticmethod
    def machines():
        for variant, filename in [('baseline', 'trade.s'), ('shift', 'trade_shift.s'),
                                  ('window', 'trade_window.s')]:
            yield variant, Machine(assemble((ROOT / 'sw' / filename).read_text()), variant)

    def test_purchase_clips_to_cash_and_does_not_charge_empty_order(self):
        for cash, price, expected_cash, expected_shares in [(100, 30, 5, 3),
                                                            (4, 1, 4, 0),
                                                            (35, 30, 0, 1)]:
            for variant, machine in self.machines():
                with self.subTest(variant=variant, cash=cash):
                    machine.receive(128)
                    machine.reg[2:5] = [cash, 0, 0x50]  # Pending BUY 16.
                    machine.receive(price)
                    self.assertEqual(machine.reg[2:4], [expected_cash, expected_shares])

    def test_sale_inventory_clip_and_fee_coverage(self):
        for cash, shares, order, price, expected in [
                (0, 3, 0x83, 1, [0, 3]),  # Cannot cover fee: sale rejected.
                (2, 3, 0x83, 1, [0, 0]),  # Exactly covers fee: sale accepted.
                (0, 2, 0xbf, 3, [1, 0]),  # Sell 63 clipped to inventory 2.
                (7, 0, 0x90, 100, [7, 0]),
                (9, 3, 0x80, 100, [9, 3])]:
            for variant, machine in self.machines():
                with self.subTest(variant=variant, state=(cash, shares, order, price)):
                    machine.receive(128)
                    machine.reg[2:5] = [cash, shares, order]
                    machine.receive(price)
                    self.assertEqual(machine.reg[2:4], expected)

    def test_exact_warmup_and_inclusive_thresholds(self):
        for variant, machine in self.machines():
            with self.subTest(variant=variant, boundary='warmup'):
                for price in [128] * 63 + [1]:
                    self.assertEqual(machine.receive(price)[0], 0)
                self.assertEqual(machine.receive(1)[0], 0x50)  # First eligible tick 64.
        # Set one previous price to obtain exact differences -513..-511/+511..+513.
        for first, current, shares, expected in [(129, 120, 0, 0x50),
                                                 (128, 120, 0, 0x50),
                                                 (127, 120, 0, 0),
                                                 (129, 136, 16, 0),
                                                 (128, 136, 16, 0x90),
                                                 (127, 136, 16, 0x90)]:
            for variant, machine in self.machines():
                with self.subTest(variant=variant, difference=current * 64 - (first + 63 * 128)):
                    for price in [first] + [128] * 63:
                        self.assertEqual(machine.receive(price)[0], 0)
                    machine.reg[3] = shares
                    self.assertEqual(machine.receive(current)[0], expected)


if __name__ == '__main__':
    unittest.main()
