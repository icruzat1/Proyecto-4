"""Giros en unidades de volatilidad y cierre permanente, para el simulador SPI."""
import numpy as np
from numba import njit

from reference import COMMISSION, INITIAL_CASH

TARGET = 23000
LOCK = 23500
MULTIPLIERS = (2, 4, 8, 16, 32)


@njit(cache=True)
def directions(prices, multiplier):
    """+1 tras rebote desde mínimo, -1 tras retroceso desde máximo, 0 durante el arranque."""
    result = np.zeros(len(prices), np.int8)
    direction = 0
    travel = 0
    low = high = prices[0]
    for tick in range(1, len(prices)):
        price = prices[tick]
        travel += abs(price - prices[tick - 1])
        if tick > 64:
            travel -= abs(prices[tick - 64] - prices[tick - 65])
        if tick < 64:
            continue
        if tick == 64:
            low = high = price
        width = max(1, (multiplier * travel + 63) // 64)
        if direction <= 0:
            low = min(low, price)
        if direction >= 0:
            high = max(high, price)
        rise = direction <= 0 and price >= low + width
        fall = direction >= 0 and price <= high - width
        # A falling volatility threshold can make both true at initial direction zero.
        if rise and (not fall or price >= prices[tick - 1]):
            direction = 1
            high = price
        elif fall:
            direction = -1
            low = price
        result[tick] = direction
    return result


@njit(cache=True)
def account_path(prices, signals, side, lock_at, trace=False):
    """side=0 accepts SPI bytes; +1 follows a direction, -1 opposes it."""
    cash = peak = INITIAL_CASH
    shares = pending = fees = 0
    lock_tick = -1
    drawdown = 0.
    tape = np.zeros(len(prices) if trace else 0, np.uint8)
    for i, price in enumerate(prices):
        action = pending >> 6
        if action == 1:
            size = min(pending & 63, max(0, cash - COMMISSION) // price)
            if size:
                shares += size
                cash -= size*price + COMMISSION
                fees += COMMISSION
        elif action == 2:
            size = min(pending & 63, shares)
            if size and cash + size*price >= COMMISSION:
                shares -= size
                cash += size*price - COMMISSION
                fees += COMMISSION

        equity = cash + shares*price
        peak = max(peak, equity)
        drawdown = max(drawdown, (peak-equity)/peak)
        if lock_at and lock_tick < 0 and equity >= lock_at:
            lock_tick = i
        if lock_tick >= 0:
            pending = 128 + min(63, shares) if shares else 0
        elif side == 0:
            pending = int(signals[i])
        elif side*signals[i] > 0:
            size = min(63, max(0, cash-COMMISSION) // price)
            pending = 64 + size if size else 0
        elif side*signals[i] < 0 and shares:
            pending = 128 + min(63, shares)
        else:
            pending = 0
        if trace:
            tape[i] = pending
    return cash + shares*prices[-1], drawdown, fees, lock_tick, cash, shares, tape
