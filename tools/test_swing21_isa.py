"""Check Swing21 order timing at its stop, holding limit and re-entry boundary."""
import unittest

from assemble import assemble
from emulate import ROOT, verify


class Swing21Boundaries(unittest.TestCase):
    # The first fill is at tick 67, price 75. The second uses the remaining cash.
    opening = [80] * 64 + [74, 72, 74] + [75] * 5

    @classmethod
    def setUpClass(cls):
        cls.words = assemble((ROOT / 'sw/trade_swing21.s').read_text())

    def check_orders(self, prices, expected):
        _, rows = verify(prices, self.words, 'swing21', None)
        orders = [(r['tick'], r['decision']) for r in rows if r['decision'] != '00']
        self.assertEqual(orders, [(67, '7f'), (68, '7f')] + expected)

    def test_stop_at_entry_minus_24(self):
        # Holding at 52, then 51 triggers a sell for execution one tick later.
        self.check_orders(self.opening + [52] * 6 + [51] * 9,
                          [(79, 'bf'), (80, 'bf')])

    def test_loss_timeout_from_first_fill(self):
        self.check_orders(self.opening + [74] * 780, [(836, 'bf'), (837, 'bf')])

    def test_quiet_exit_requires_both_recovery_thresholds(self):
        # Tick 136 tests a recovery to entry + 2 and a deviation of 4 prices.
        for window, bounce, first_sale in (
            ([73] * 64, [77, 78], 137),              # Exactly meets both requirements.
            ([74] + [73] * 63, [77, 78], 138),      # Deviation initially short by 1/64.
            ([72] * 64, [76, 77], 138),              # Price initially short by 1.
        ):
            with self.subTest(window_start=window[0], bounce=bounce):
                self.check_orders(self.opening + window + bounce + [78] * 3,
                                  [(first_sale, 'bf'), (first_sale + 1, 'bf')])

    def test_quiet_reentry_begins_384_ticks_after_final_sale(self):
        exits = [(73, 'bf'), (74, 'bf')]
        for delay in (383, 384, 385):
            with self.subTest(delay=delay):
                rebound_tick = 74 + delay
                prices = self.opening + [86] * 8
                prices += [80] * (rebound_tick - 2 - len(prices))
                prices += [72, 70, 72, 73, 73]
                buys = [] if delay == 383 else [(rebound_tick + 1, '7f'), (rebound_tick + 2, '7f')]
                self.check_orders(prices, exits + buys)


if __name__ == '__main__':
    unittest.main()
