"""Modelos de competencia que reciben precios y publican un byte de decisión."""
from activity import ActivityTrader
from ancla import AnclaTrader
from channel100 import Channel100Trader
from channel100r import ReserveTrader
from filtered import FilteredTrader
from scaled import ScaledTrader
from swing import SwingTrader
from swing21 import ExperimentalTrader
from swing30 import Swing30Trader
from swing30_protected import ProtectedSwing30Trader
from swing30_v2 import Swing30V2Trader
from swing30_v3 import Swing30V3Trader
from selector import SelectorTrader
from selector3 import Selector3Trader
from selector4 import Selector4Trader
from swing30_v2_1 import Swing30V21Trader
from swing30_v3_1 import Swing30V31Trader


TRADERS = {
    'activity': ActivityTrader,
    'ancla': AnclaTrader,
    'channel100': Channel100Trader,
    'channel100r': ReserveTrader,
    'filtered': FilteredTrader,
    'scaled': ScaledTrader,
    'swing': SwingTrader,
    'swing21': ExperimentalTrader,
    'swing30': Swing30Trader,
    'swing30p': ProtectedSwing30Trader,
    'swing30_v2': Swing30V2Trader,
    'swing30_v3': Swing30V3Trader,
    'swing30_v2_1': Swing30V21Trader,
    'swing30_v3_1': Swing30V31Trader,
    'selector': SelectorTrader,
    'selector3': Selector3Trader,
    'selector3_display': Selector3Trader,
    'selector4_display': Selector4Trader,
}
