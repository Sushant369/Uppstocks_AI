from __future__ import annotations

from statistics import pstdev

from app.models import Tick


def summarize_ticks(ticks: list[Tick], short_window: int, long_window: int) -> dict[str, float]:
    if len(ticks) < long_window:
        raise ValueError(f"Need at least {long_window} ticks, got {len(ticks)}.")

    prices = [tick.price for tick in ticks]
    short_prices = prices[-short_window:]
    long_prices = prices[-long_window:]
    current_price = prices[-1]
    opening_price = prices[0]
    short_avg = sum(short_prices) / len(short_prices)
    long_avg = sum(long_prices) / len(long_prices)
    intraday_return = (current_price - opening_price) / opening_price
    momentum = (short_avg - long_avg) / long_avg
    volatility = pstdev(long_prices) / long_avg if len(long_prices) > 1 else 0.0
    price_range = (max(long_prices) - min(long_prices)) / long_avg if long_avg else 0.0

    return {
        "current_price": current_price,
        "opening_price": opening_price,
        "short_avg": short_avg,
        "long_avg": long_avg,
        "intraday_return": intraday_return,
        "momentum": momentum,
        "volatility": volatility,
        "price_range": price_range,
    }
