from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value else default


def _get_float(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value else default


@dataclass(frozen=True)
class Settings:
    upstox_access_token: str
    upstox_api_base_url: str
    upstox_hft_base_url: str
    order_enabled: bool
    nifty50_instrument_key: str
    option_expiry_date: str
    preferred_delta: float
    order_quantity: int
    max_capital_per_trade: float
    stop_loss_pct: float
    target_pct: float
    short_window: int
    long_window: int
    signal_threshold: float
    ticks_file: str
    trade_log_file: str
    signal_log_file: str
    backtest_log_file: str
    market_stream_mode: str
    auto_reconnect: bool
    auto_reconnect_interval: int
    auto_reconnect_retry_count: int
    live_max_ticks: int
    option_chain_min_oi: int
    option_chain_min_volume: int
    option_chain_near_strikes: int
    openai_api_key: str
    openai_base_url: str
    openai_model: str
    openai_reasoning_effort: str
    enable_llm_advisor: bool
    llm_min_confidence: float
    llm_context_ticks: int
    min_stop_loss_pct: float
    min_target_pct: float


def get_settings() -> Settings:
    return Settings(
        upstox_access_token=os.getenv("UPSTOX_ACCESS_TOKEN", ""),
        upstox_api_base_url=os.getenv("UPSTOX_API_BASE_URL", "https://api.upstox.com"),
        upstox_hft_base_url=os.getenv("UPSTOX_HFT_BASE_URL", "https://api-hft.upstox.com"),
        order_enabled=_get_bool("UPSTOX_ORDER_ENABLED", False),
        nifty50_instrument_key=os.getenv("UPSTOX_NIFTY50_INSTRUMENT_KEY", "NSE_INDEX|Nifty 50"),
        option_expiry_date=os.getenv("UPSTOX_OPTION_EXPIRY_DATE", ""),
        preferred_delta=_get_float("PREFERRED_DELTA", 0.35),
        order_quantity=_get_int("UPSTOX_ORDER_QUANTITY", 0),
        max_capital_per_trade=_get_float("MAX_CAPITAL_PER_TRADE", 5000.0),
        stop_loss_pct=_get_float("STOP_LOSS_PCT", 0.015),
        target_pct=_get_float("TARGET_PCT", 0.03),
        short_window=_get_int("SHORT_WINDOW", 5),
        long_window=_get_int("LONG_WINDOW", 15),
        signal_threshold=_get_float("SIGNAL_THRESHOLD", 0.6),
        ticks_file=os.getenv("TICKS_FILE", "sample_ticks.csv"),
        trade_log_file=os.getenv("TRADE_LOG_FILE", "logs/trades.csv"),
        signal_log_file=os.getenv("SIGNAL_LOG_FILE", "logs/signals.csv"),
        backtest_log_file=os.getenv("BACKTEST_LOG_FILE", "logs/backtest_trades.csv"),
        market_stream_mode=os.getenv("MARKET_STREAM_MODE", "ltpc"),
        auto_reconnect=_get_bool("UPSTOX_AUTO_RECONNECT", True),
        auto_reconnect_interval=_get_int("UPSTOX_AUTO_RECONNECT_INTERVAL", 5),
        auto_reconnect_retry_count=_get_int("UPSTOX_AUTO_RECONNECT_RETRY_COUNT", 5),
        live_max_ticks=_get_int("LIVE_MAX_TICKS", 200),
        option_chain_min_oi=_get_int("OPTION_CHAIN_MIN_OI", 100),
        option_chain_min_volume=_get_int("OPTION_CHAIN_MIN_VOLUME", 1),
        option_chain_near_strikes=_get_int("OPTION_CHAIN_NEAR_STRIKES", 8),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5.2"),
        openai_reasoning_effort=os.getenv("OPENAI_REASONING_EFFORT", "medium"),
        enable_llm_advisor=_get_bool("ENABLE_LLM_ADVISOR", False),
        llm_min_confidence=_get_float("LLM_MIN_CONFIDENCE", 0.65),
        llm_context_ticks=_get_int("LLM_CONTEXT_TICKS", 30),
        min_stop_loss_pct=_get_float("MIN_STOP_LOSS_PCT", 0.01),
        min_target_pct=_get_float("MIN_TARGET_PCT", 0.02),
    )
