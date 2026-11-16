"""Regression checks for execution latency, fees, causality and inherited results."""
import unittest
from reference import Account, Config, Trader, simulate
from compare import simulate as previous_simulate


class ReferenceTests(unittest.TestCase):
    def test_latency_and_last_unexecuted_order(self):
        result, rows = simulate([100, 200, 50], Config('buy_hold', quantity=16), trace=True)
        self.assertEqual([row['decision'] for row in rows], ['00', '50', '00'])
        self.assertEqual([row['cash'] for row in rows], [10000, 6795, 6795])
        self.assertEqual(result['equity'], 7595)
        self.assertEqual(simulate([100], Config('buy_hold'))[0]['orders'], 0)

    def test_cash_and_inventory_clipping(self):
        account = Account(cash=10)
        account.execute(64 | 63, 2)
        self.assertEqual((account.cash, account.shares, account.orders), (1, 2, 1))
        account.execute(128 | 63, 1)  # proceeds cannot cover fee
        self.assertEqual((account.cash, account.shares, account.orders), (1, 2, 1))
        account.execute(128 | 63, 3)
        self.assertEqual((account.cash, account.shares, account.orders), (2, 0, 2))
        account.execute(64, 1)  # zero quantity has no fee
        account.execute(255, 1)  # reserved action is hold
        self.assertEqual(account.orders, 2)

    def test_reference_matches_previous_algorithm(self):
        prices = [100, 90, 80, 110, 130, 75, 160, 100] * 20
        for mode in ('hold', 'momentum', 'reversion'):
            result, _ = simulate(prices, Config(mode, 8, 3, 16))
            self.assertEqual(tuple(result.values()), previous_simulate(prices, mode))

    def test_future_prices_cannot_change_prior_decisions(self):
        prefix = [100, 90, 80, 70, 60, 110, 130, 150]*10
        _, left = simulate(prefix + [1]*50, Config(), trace=True)
        _, right = simulate(prefix + [255]*50, Config(), trace=True)
        self.assertEqual(left[:len(prefix)], right[:len(prefix)])

    def test_rolling_sum_uses_previous_window(self):
        trader = Trader(Config('reversion', 2, 2, 16))
        self.assertEqual(trader.receive(100), 0)
        self.assertEqual(trader.receive(100), 0)
        self.assertEqual(trader.receive(98), 64 | 16)
        self.assertEqual(trader.total, 198)
        self.assertEqual(trader.account.shares, 0)
        trader.receive(100)
        self.assertEqual(trader.account.shares, 16)


if __name__ == '__main__':
    unittest.main()
