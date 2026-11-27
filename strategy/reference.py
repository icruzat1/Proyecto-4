"""Integer, causal reference for Pochoco Trader. No external dependencies."""
from collections import deque
from dataclasses import dataclass

INITIAL_CASH = 10000
COMMISSION = 5


@dataclass(frozen=True)
class Config:
    mode: str = 'reversion'
    window: int = 32
    threshold: int = 4
    quantity: int = 16

    def __post_init__(self):
        if self.mode not in ('reversion', 'momentum', 'hold', 'buy_hold'):
            raise ValueError('Unknown strategy')
        if self.window < 1 or self.threshold < 1 or not 1 <= self.quantity <= 63:
            raise ValueError('Invalid strategy parameters')


@dataclass
class Account:
    cash: int = INITIAL_CASH
    shares: int = 0
    orders: int = 0
    commission: int = COMMISSION

    def execute(self, decision, price):
        action, quantity = decision >> 6, decision & 63
        if action == 1:
            quantity = min(quantity, max(0, (self.cash - self.commission) // price))
            if quantity:
                self.cash -= quantity * price + self.commission
                self.shares += quantity
                self.orders += 1
        elif action == 2:
            quantity = min(quantity, self.shares)
            if quantity and self.cash + quantity * price >= self.commission:
                self.cash += quantity * price - self.commission
                self.shares -= quantity
                self.orders += 1


class Trader:
    """Own account mirror, updated only from incoming prices and previous orders."""
    def __init__(self, config):
        self.config = config
        self.account = Account()
        self.pending = 0
        self.prices = deque()
        self.total = 0
        self.ticks = 0

    def receive(self, price):
        if not 1 <= price <= 255:
            raise ValueError('SPI price must be in 1..255')
        self.account.execute(self.pending, price)
        config = self.config
        decision = 0
        if config.mode == 'buy_hold' and self.ticks == 0:
            decision = 64 | config.quantity
        elif config.mode in ('momentum', 'reversion') and len(self.prices) == config.window:
            difference = price * config.window - self.total
            signal = difference if config.mode == 'momentum' else -difference
            if signal >= config.threshold * config.window:
                quantity = max(0, config.quantity - self.account.shares)
                if quantity:
                    decision = 64 | quantity
            elif signal <= -config.threshold * config.window and self.account.shares:
                decision = 128 | min(63, self.account.shares)
        if len(self.prices) == config.window:
            self.total -= self.prices.popleft()
        self.prices.append(price)
        self.total += price
        self.pending = decision
        self.ticks += 1
        return decision


def simulate(prices, config, trace=False):
    return simulate_trader(prices, Trader(config), trace)


def simulate_trader(prices, trader, trace=False):
    peak, max_drawdown = INITIAL_CASH, 0
    rows = []
    for tick, price in enumerate(prices):
        executed = trader.pending
        next_decision = trader.receive(price)
        account = trader.account
        equity = account.cash + account.shares * price
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
        if trace:
            rows.append(dict(tick=tick, price=price, decision=f'{executed:02x}',
                             next_decision=f'{next_decision:02x}', cash=account.cash,
                             shares=account.shares, equity=equity))
    metrics = dict(equity=trader.account.cash + trader.account.shares * prices[-1],
                   orders=trader.account.orders, commissions=trader.account.orders * COMMISSION,
                   max_drawdown=max_drawdown)
    return metrics, rows
