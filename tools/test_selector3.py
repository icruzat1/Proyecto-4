"""Pruebas del selector, el modo fijado y las fuentes compartidas."""
import sys
import unittest
from pathlib import Path

from assemble import assemble
from comparar_practicas import leer_practica
from emulate import Machine
from generar_selector3 import MODO_ADDR, RAM_DATOS, generar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
from ancla import AnclaTrader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader


class Selector3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = [(ROOT / 'sw' / f'trade_{name}.s').read_text()
                       for name in ('ancla', 'swing30_v2', 'swing30_v3')]
        cls.words = assemble(generar(*cls.sources))
        cls.prices = leer_practica()[:512]

    @staticmethod
    def wait(machine, switches):
        machine.switches = switches
        for _ in range(150):
            machine.step()

    def check_choice(self, initial, reference_cls, later):
        machine = Machine(self.words, 'window', switches=initial)
        reference = reference_cls()
        self.wait(machine, initial)
        self.assertEqual(machine.leds, initial)
        self.wait(machine, 0)
        self.assertEqual(machine.leds, initial, 'un pulso se recuerda hasta el primer precio')
        for tick, price in enumerate(self.prices):
            if tick == 100:
                machine.switches = later
            expected = reference.receive(price)
            actual, _ = machine.receive(price)
            self.assertEqual(actual, expected, f'tick {tick}')
            self.assertEqual((machine.reg[2], machine.reg[3]),
                             (reference.account.cash, reference.account.shares))
            self.assertEqual(machine.leds, initial, 'la selección no cambia durante la ronda')

    def test_sw1_ancla(self):
        self.check_choice(1, AnclaTrader, 4)

    def test_sw2_swing_v2(self):
        self.check_choice(2, Swing30V2Trader, 4)

    def test_sw3_swing_v3(self):
        self.check_choice(4, Swing30V3Trader, 2)

    def test_varios_pulsadores_conservan_ultima_seleccion(self):
        machine = Machine(self.words, 'window')
        for switches, expected_led in ((0, 1), (3, 1), (4, 4), (7, 4),
                                       (0, 4), (2, 2), (6, 2), (1, 1), (5, 1)):
            self.wait(machine, switches)
            self.assertEqual(machine.leds, expected_led, f'switches={switches}')
        ref = AnclaTrader()
        actual, _ = machine.receive(self.prices[0])
        self.assertEqual(actual, ref.receive(self.prices[0]))

    def test_memoria_de_modo_no_invade_codigo_ni_estado(self):
        self.assertLessEqual(len(self.words) * 4, RAM_DATOS)
        self.assertGreater(MODO_ADDR, RAM_DATOS + 48)
        self.assertLessEqual(MODO_ADDR + 4, 2048)

    def test_cambios_desconocidos_en_swing_se_rechazan(self):
        altered = self.sources[1].replace('addi x14, x0, 64', 'addi x14, x0, 63', 1)
        self.assertNotEqual(altered, self.sources[1])
        with self.assertRaisesRegex(ValueError, 'difieren fuera'):
            generar(self.sources[0], altered, self.sources[2])

    def test_direccion_insegura_se_rechaza(self):
        altered = self.sources[0].replace('1024(x0)', '0(x0)', 1)
        with self.assertRaisesRegex(ValueError, 'Dirección de datos inesperada'):
            generar(altered, self.sources[1], self.sources[2])


if __name__ == '__main__':
    unittest.main()
