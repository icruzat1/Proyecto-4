"""Causal experimental policy selected on the two public 20,000-price rounds."""
from bisect import bisect_left
from reference import Account

# First bin whose inclusive upper bound contains the observed difference.
LOW_CUTS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 19, 25)
OPEN_CUTS = (-42, -33, -27, -21, -15, -11, -7, -4, 0, 6, 11, 15, 20, 25, 37)
# Rows index distance from the low. Columns index change from the opening.
# 0 keeps the previous signal, 1 requests a buy, 2 requests a sale.
ACTIONS = (
    '0000000002100112',
    '0010010020121020',
    '0000001002002000',
    '0022001200020200',
    '0020000000022001',
    '0000000201210000',
    '1020012100220000',
    '0020000200020021',
    '0001200000000100',
    '0100210120002000',
    '2200022010001102',
    '0201001001020001',
    '0020210200101021',
    '0002022020000002',
    '0000000001000020',
)


class Channel100Trader:
    def __init__(self):
        self.account = Account()
        self.pending = 0
        self.tick = 0
        self.low = self.previous_low = 0
        self.opening = self.previous_opening = 0

    def receive(self, price):
        self.account.execute(self.pending, price)
        if self.tick == 0:
            self.low = self.opening = price
        if self.tick % 256 == 0:
            self.previous_low, self.low = self.low, price
        if self.tick % 1024 == 0:
            self.previous_opening, self.opening = self.opening, price
        self.low = min(self.low, price)
        row = bisect_left(LOW_CUTS, price - min(self.low, self.previous_low))
        column = bisect_left(OPEN_CUTS, price - self.previous_opening)
        action = ACTIONS[row][column]
        if action == '1':
            self.pending = 0x7F
        elif action == '2':
            self.pending = 0xBF
        self.tick += 1
        return self.pending
