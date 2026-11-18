"""Compare the assembled trader with the reference at multi-order boundaries."""
import unittest

from assemble import assemble
from emulate import ROOT, verify


class ScaledAssemblyTests(unittest.TestCase):
    def test_full_and_partial_lots(self):
        source = (ROOT / 'sw/trade_scaled.s').read_text()
        words = assemble(source)
        for initial, tail, equity in (
            (60, [50, 51, 52, 53, 54, 62, 61, 59], 10799),
            (100, [90, 91, 92, 93, 94, 101, 102, 103], 10934),
        ):
            with self.subTest(initial=initial):
                report, rows = verify([initial] * 64 + tail, words, 'scaled', None)
                self.assertEqual(report['equity'], equity)
                self.assertEqual(report['orders'], 4)
                self.assertEqual([row['decision'] for row in rows[-5:]],
                                 ['7f', '7f', '00', 'bf', 'bf' if initial == 60 else 'ab'])


if __name__ == '__main__':
    unittest.main()
