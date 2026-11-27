"""Comprueba el arranque, la elección y la conservación del modo en el emulador."""
from pathlib import Path
import sys
import unittest

from assemble import assemble
from comparar_practicas import leer_practica
from emulate import Machine
from generar_selector4 import MODO_ADDR, RAM_DATOS, generar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "strategy"))
from selector4 import ESTRATEGIAS


class Selector4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        nombres = ("trade_ancla.s", "trade_swing30_v2_1.s", "trade_swing30_v3_1.s", "trade_swing30_v3.s")
        cls.sources = [(ROOT / "sw" / nombre).read_text(encoding="utf-8") for nombre in nombres]
        cls.words = assemble(generar(*cls.sources))
        cls.prices = leer_practica()[:2_000]

    @staticmethod
    def wait(machine, switches):
        machine.switches = switches
        for _ in range(150):
            machine.step()

    def test_cuatro_modos_y_cambio_posterior(self):
        for button, (_, model) in ESTRATEGIAS.items():
            with self.subTest(button=button):
                machine = Machine(self.words, "window", switches=button)
                self.wait(machine, button)
                self.assertEqual(machine.leds, button)
                self.wait(machine, 0)
                self.assertEqual(machine.leds, button)
                reference = model()
                for tick, price in enumerate(self.prices):
                    if tick == 100:
                        machine.switches = 2 if button == 8 else 8
                    expected = reference.receive(price)
                    actual, _ = machine.receive(price)
                    self.assertEqual(actual, expected, (button, tick))
                    self.assertEqual((machine.reg[2], machine.reg[3]),
                                     (reference.account.cash, reference.account.shares))
                    self.assertEqual(machine.leds, button)

    def test_botones_simultaneos_y_modo_predeterminado(self):
        machine = Machine(self.words, "window")
        for switches, expected in ((0, 1), (3, 1), (8, 8), (9, 8), (15, 8),
                                   (0, 8), (2, 2), (10, 2), (4, 4), (12, 4), (1, 1)):
            self.wait(machine, switches)
            self.assertEqual(machine.leds, expected, switches)

    def test_memoria_y_fuente_comprobadas(self):
        self.assertLessEqual(len(self.words) * 4, RAM_DATOS)
        self.assertGreater(MODO_ADDR, RAM_DATOS + 48)
        self.assertLessEqual(MODO_ADDR + 4, 2048)
        bad = self.sources[3].replace("    addi x10, x0, -320\n", "    addi x10, x0, -256\n", 1)
        self.assertNotEqual(bad, self.sources[3])
        with self.assertRaisesRegex(ValueError, "difiere"):
            generar(*self.sources[:3], bad)


if __name__ == "__main__":
    unittest.main()
