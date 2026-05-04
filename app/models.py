from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Signal(str, Enum):
    BUY_CE = "BUY_CE"
    BUY_PE = "BUY_PE"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Tick:
    timestamp: str
    price: float


@dataclass(frozen=True)
class StrategyDecision:
    signal: Signal
    confidence: float
    reason: str
    underlying_price: float
    strategy_name: str = "momentum"
    advisor_source: str = "rules"
    stop_loss_pct: float = 0.015
    target_pct: float = 0.03


@dataclass(frozen=True)
class OptionContract:
    instrument_key: str
    trading_symbol: str
    option_type: str
    strike_price: float
    expiry: str
    lot_size: int
    last_price: float
    bid_price: float
    ask_price: float
    volume: int
    open_interest: int
    delta: float
    iv: float
    underlying_spot_price: float


@dataclass(frozen=True)
class OrderRequest:
    instrument_key: str
    quantity: int
    transaction_type: str
    trading_symbol: str
    order_type: str = "MARKET"
    product: str = "D"
    validity: str = "DAY"
    price: float = 0.0
    trigger_price: float = 0.0
    tag: str = "upstocks-ai"


@dataclass(frozen=True)
class TradePlan:
    entry_order: OrderRequest
    stop_loss_order: OrderRequest | None
    target_price: float
    stop_loss_price: float


@dataclass(frozen=True)
class OrderResult:
    success: bool
    message: str
    broker_order_id: str | None = None
    stop_loss_order_id: str | None = None


@dataclass(frozen=True)
class TradeLogEntry:
    timestamp: str
    mode: str
    signal: str
    confidence: float
    underlying_price: float
    option_symbol: str
    option_price: float
    quantity: int
    status: str
    notes: str
    strategy_name: str = "momentum"
    advisor_source: str = "rules"
    stop_loss_price: float = 0.0
    target_price: float = 0.0
    pnl: float = 0.0


@dataclass(frozen=True)
class BacktestResult:
    total_trades: int
    wins: int
    losses: int
    net_pnl: float
    win_rate: float
