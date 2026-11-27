"""Paired opening-order experiment; future prices only label completed scenarios."""
from statistics import median

from ancla import AnclaTrader
from mediana_multimercado import OUT, save, scenarios
from validate_swing import load_practices


class AnclaApertura(AnclaTrader):
    def __init__(self, lot):
        super().__init__()
        self.lot = lot
        self.tick = 0

    def receive(self, price):
        opening_tick = self.opening is None
        decision = super().receive(price)
        confirm = (self.lot == 8 and self.tick < 385 and self.account.orders == 0
                   and price >= self.opening + 3)
        if decision == 0 and ((opening_tick and self.lot == 16) or confirm):
            self.pending = 64 + min(self.lot, 2500//price)
        self.tick += 1
        return self.pending


def measure(family, seed, prices):
    # 1,154 ticks approximate three days only under uniform spacing (20,000 / 52).
    end = round(3*len(prices)/52)
    row = dict(familia=family, semilla=seed, apertura=prices[0],
               precio_tres_dias=prices[end], cambio=prices[end]-prices[0])
    for lot in (0, 16, 8):
        model = AnclaApertura(lot)
        first_fill = None
        for t, p in enumerate(prices):
            model.receive(p)
            if first_fill is None and model.account.shares:
                first_fill = t
            if t == end:
                row[f'parcial_{lot}'] = model.account.cash + p*model.account.shares
        row[f'primera_compra_{lot}'] = first_fill
        row[f'final_{lot}'] = model.account.cash + prices[-1]*model.account.shares
    return row


def main():
    practices = load_practices()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [measure(f,s,p) for f,s,p in scenarios(practices, 9810000, 32)]
    save('apertura_reserva.csv', rows)
    public = [measure(f,'',p) for f,p in practices.items()]
    save('apertura_publicas.csv', public)
    end = round(3*20000/52)
    for label, subset in [('todas',rows), ('sube',[r for r in rows if r['cambio']>0]),
                          ('baja',[r for r in rows if r['cambio']<0]),
                          ('remuestreo',[r for r in rows if r['familia'].endswith('_anterior')])]:
        print(label,len(subset), 'sin compra inicial de ancla',
              sum(r['primera_compra_0'] is None or r['primera_compra_0']>end for r in subset))
        print('medianas, rondas >=25k, bajo 10k',[(median(r[f'final_{l}'] for r in subset),
              sum(r[f'final_{l}']>=25000 for r in subset),sum(r[f'final_{l}']<10000 for r in subset))
              for l in (0,16,8)])
        print('diferencia mediana parcial y final',*[median(r[f'{key}_16']-r[f'{key}_0'] for r in subset)
                                                     for key in ('parcial','final')])
    print(public)


if __name__ == '__main__':
    main()
