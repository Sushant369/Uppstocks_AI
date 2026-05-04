from __future__ import annotations

from app.config import Settings
from app.models import BacktestResult, Signal, Tick, TradeLogEntry
from app.strategy import MomentumStrategy
from app.trade_logger import CsvTradeLogger


class Backtester:
    def __init__(
        self,
        settings: Settings,
        strategy: MomentumStrategy,
        trade_logger: CsvTradeLogger,
    ) -> None:
        self.settings = settings
        self.strategy = strategy
        self.trade_logger = trade_logger

    def run(self, ticks: list[Tick]) -> BacktestResult:
        self.trade_logger.ensure_trade_file(self.settings.backtest_log_file)
        wins = 0
        losses = 0
        total_pnl = 0.0
        total_trades = 0

        for end_index in range(self.settings.long_window, len(ticks) - 1):
            window = ticks[: end_index + 1]
            decision = self.strategy.evaluate(window)
            if decision.signal == Signal.HOLD:
                continue

            entry_tick = ticks[end_index]
            exit_tick = self._find_exit_tick(ticks, end_index, decision)
            pnl = self._estimate_option_pnl(
                decision.signal,
                entry_tick.price,
                exit_tick.price,
            )
            total_trades += 1
            total_pnl += pnl
            if pnl >= 0:
                wins += 1
            else:
                losses += 1

            option_price = max(entry_tick.price * 0.01, 50.0)
            self.trade_logger.log_trade(
                TradeLogEntry(
                    timestamp=entry_tick.timestamp,
                    mode="backtest",
                    signal=decision.signal.value,
                    confidence=decision.confidence,
                    underlying_price=entry_tick.price,
                    option_symbol="synthetic-option",
                    option_price=option_price,
                    quantity=self.settings.order_quantity or 1,
                    status="closed",
                    notes=f"exit={exit_tick.timestamp}",
                    strategy_name=decision.strategy_name,
                    advisor_source=decision.advisor_source,
                    stop_loss_price=round(option_price * (1 - decision.stop_loss_pct), 2),
                    target_price=round(option_price * (1 + decision.target_pct), 2),
                    pnl=pnl,
                ),
                override_path=self.settings.backtest_log_file,
            )

        win_rate = (wins / total_trades) if total_trades else 0.0
        return BacktestResult(
            total_trades=total_trades,
            wins=wins,
            losses=losses,
            net_pnl=total_pnl,
            win_rate=win_rate,
        )

    def _find_exit_tick(self, ticks: list[Tick], entry_index: int, decision) -> Tick:
        entry_price = ticks[entry_index].price
        for tick in ticks[entry_index + 1 :]:
            direction = 1 if decision.signal == Signal.BUY_CE else -1
            move = ((tick.price - entry_price) / entry_price) * direction
            if move >= decision.target_pct or move <= -decision.stop_loss_pct:
                return tick
        return ticks[-1]

    def _estimate_option_pnl(self, signal: Signal, entry_price: float, exit_price: float) -> float:
        direction = 1 if signal == Signal.BUY_CE else -1
        underlying_move = (exit_price - entry_price) * direction
        synthetic_delta = self.settings.preferred_delta
        quantity = self.settings.order_quantity or 1
        return underlying_move * synthetic_delta * quantity
