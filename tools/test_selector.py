"""Regresiones de selección y aislamiento de memoria del firmware combinado."""
import sys
import unittest
from pathlib import Path

from assemble import assemble
from comparar_practicas import leer_practica
from emulate import Machine
from generar_selector import RAM_DATOS, generar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'strategy'))
from ancla import AnclaTrader
from swing30_v3 import Swing30V3Trader


class SelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = generar((ROOT / 'sw/trade_ancla.s').read_text(),
                         (ROOT / 'sw/trade_swing30_v3.s').read_text())
        cls.words = assemble(source)
        cls.prices = leer_practica()[:512]

    def check_selection(self, initial, expected_class, other):
        machine = Machine(self.words, 'window', switches=initial)
        reference = expected_class()
        # La maestra aún no empezó. Un pulso se conserva al soltar el botón.
        for _ in range(100):
            machine.step()
        self.assertEqual(machine.leds, initial)
        machine.switches = 0
        for _ in range(100):
            machine.step()
        self.assertEqual(machine.leds, initial)
        for tick, price in enumerate(self.prices):
            if tick == 100:
                machine.switches = other
            expected = reference.receive(price)
            actual, _ = machine.receive(price)
            self.assertEqual(actual, expected, f'tick {tick}')
            self.assertEqual((machine.reg[2], machine.reg[3]),
                             (reference.account.cash, reference.account.shares))
            self.assertEqual(machine.leds, initial)

    def test_sw1_elije_ancla_y_conserva_la_cartera(self):
        self.check_selection(1, AnclaTrader, 2)

    def test_sw2_elije_swing_y_conserva_la_cartera(self):
        self.check_selection(2, Swing30V3Trader, 1)

    def test_no_hay_solapamiento_con_los_datos(self):
        self.assertLessEqual(len(self.words) * 4, RAM_DATOS)
        self.assertLessEqual(RAM_DATOS + 48, 2048)

    def test_rechaza_direcciones_inesperadas_en_las_fuentes(self):
        ancla = (ROOT / 'sw/trade_ancla.s').read_text()
        swing = (ROOT / 'sw/trade_swing30_v3.s').read_text()
        invalid = ancla.replace('1024(x0)', '0(x0)', 1)
        with self.assertRaisesRegex(ValueError, 'Dirección de datos inesperada'):
            generar(invalid, swing)


if __name__ == '__main__':
    unittest.main()
