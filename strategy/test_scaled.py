"""Protocol regressions for a position requiring more than one SPI order."""
import unittest

from reference import simulate_trader
from scaled import GuardedTrader, ScaledTrader


class ScaledProtocolTest(unittest.TestCase):
    def check_round(self, initial_price, tail, expected):
        _, rows = simulate_trader([initial_price] * 64 + tail, ScaledTrader(), trace=True)
        self.assertEqual([(r['decision'], r['cash'], r['shares']) for r in rows[-len(expected):]], expected)

    def test_two_full_lots(self):
        self.check_round(60, [50, 51, 52, 53, 54, 62, 61, 59], [
            ('7f', 6656, 63), ('7f', 3249, 126), ('00', 3249, 126),
            ('bf', 7087, 63), ('bf', 10799, 0),
        ])

    def test_partially_filled_second_buy(self):
        self.check_round(100, [90, 91, 92, 93, 94, 101, 102, 103], [
            ('7f', 4136, 63), ('7f', 89, 106), ('00', 89, 106),
            ('bf', 6510, 43), ('ab', 10934, 0),
        ])

    def test_jump_blocks_new_buys(self):
        result, _ = simulate_trader([128] * 64 + [1, 255] * 1024, ScaledTrader())
        self.assertEqual((result['orders'], result['equity']), (0, 10000))

    def test_guard_sizes_on_closed_cash(self):
        # Same entry signal after warm-up, with different realized losses.
        for cash, expected in ((4096, 0), (4097, 0x50), (6144, 0x50),
                               (6145, 0x60), (7500, 0x60), (7501, 0x7f)):
            with self.subTest(cash=cash):
                trader = GuardedTrader()
                trader.account.cash = cash
                for price in [100] * 64 + [90, 91, 92]:
                    decision = trader.receive(price)
                self.assertEqual(decision, expected)


if __name__ == '__main__':
    unittest.main()
