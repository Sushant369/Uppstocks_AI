from __future__ import annotations

import threading
from datetime import datetime
from typing import Any, Callable

from app.config import Settings
from app.models import Tick

try:
    import upstox_client
except ImportError:  # pragma: no cover
    upstox_client = None


class UpstoxMarketStreamer:
    def __init__(self, settings: Settings, on_tick: Callable[[Tick], bool]) -> None:
        self.settings = settings
        self.on_tick = on_tick

    def run(self, max_ticks: int) -> None:
        if upstox_client is None:
            raise ImportError(
                "Missing upstox-python-sdk. Install dependencies with `pip install -r requirements.txt`."
            )
        if not self.settings.upstox_access_token:
            raise ValueError("Missing UPSTOX_ACCESS_TOKEN in environment.")

        configuration = upstox_client.Configuration()
        configuration.access_token = self.settings.upstox_access_token
        streamer = upstox_client.MarketDataStreamerV3(
            upstox_client.ApiClient(configuration),
            [self.settings.nifty50_instrument_key],
            self.settings.market_stream_mode,
        )

        state = {"ticks_seen": 0}
        done = threading.Event()
        errors: list[str] = []

        def on_open() -> None:
            streamer.subscribe([self.settings.nifty50_instrument_key], self.settings.market_stream_mode)

        def on_message(message: Any) -> None:
            tick = _extract_tick(message)
            if tick is None:
                return

            state["ticks_seen"] += 1
            should_stop = self.on_tick(tick)
            if should_stop or state["ticks_seen"] >= max_ticks:
                done.set()
                streamer.disconnect()

        def on_error(error: Any) -> None:
            errors.append(str(error))
            done.set()

        streamer.on("open", on_open)
        streamer.on("message", on_message)
        streamer.on("error", on_error)

        if self.settings.auto_reconnect:
            streamer.auto_reconnect(
                True,
                self.settings.auto_reconnect_interval,
                self.settings.auto_reconnect_retry_count,
            )
        else:
            streamer.auto_reconnect(False)

        streamer.connect()
        done.wait()
        if errors:
            raise RuntimeError(f"Upstox market stream error: {errors[-1]}")


def _extract_tick(message: Any) -> Tick | None:
    if not isinstance(message, dict):
        return None

    price = _find_numeric_field(message, {"ltp", "last_price", "lastTradedPrice"})
    if price is None:
        return None

    timestamp = _find_timestamp_field(message) or datetime.utcnow().isoformat(timespec="seconds")
    return Tick(timestamp=timestamp, price=price)


def _find_numeric_field(value: Any, accepted_keys: set[str]) -> float | None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key in accepted_keys and isinstance(child, (int, float)):
                return float(child)
            nested = _find_numeric_field(child, accepted_keys)
            if nested is not None:
                return nested
    elif isinstance(value, list):
        for child in value:
            nested = _find_numeric_field(child, accepted_keys)
            if nested is not None:
                return nested
    return None


def _find_timestamp_field(value: Any) -> str | None:
    accepted_keys = {"ltt", "timestamp", "currentTs", "lastTradeTime"}
    if isinstance(value, dict):
        for key, child in value.items():
            if key in accepted_keys and child is not None:
                return str(child)
            nested = _find_timestamp_field(child)
            if nested is not None:
                return nested
    elif isinstance(value, list):
        for child in value:
            nested = _find_timestamp_field(child)
            if nested is not None:
                return nested
    return None
