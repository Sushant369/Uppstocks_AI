from __future__ import annotations

from collections import deque

from app.backtest import Backtester
from app.broker import PaperBroker, UpstoxBroker
from app.config import Settings
from app.data_sources import CsvTickSource
from app.live_feed import UpstoxMarketStreamer
from app.models import Signal, Tick, TradeLogEntry
from app.option_selector import OptionSelector
from app.risk import RiskManager
from app.strategy import MomentumStrategy
from app.trade_logger import CsvTradeLogger
from app.upstox_api import UpstoxApiClient


class TradingService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.tick_source = CsvTickSource(settings.ticks_file)
        self.strategy = MomentumStrategy(settings)
        self.risk_manager = RiskManager(settings)
        self.paper_broker = PaperBroker()
        self.live_broker = UpstoxBroker(settings)
        self.api_client = UpstoxApiClient(settings)
        self.option_selector = OptionSelector(settings, self.api_client)
        self.trade_logger = CsvTradeLogger(settings.trade_log_file, settings.signal_log_file)

    def run_once_from_csv(self) -> dict[str, str]:
        ticks = self.tick_source.load_ticks()
        return self._process_ticks(ticks, mode="csv-paper")

    def run_live(self) -> dict[str, str]:
        buffer: deque[Tick] = deque(maxlen=self.settings.long_window)
        result: dict[str, str] = {"mode": "live", "execution": "No actionable signal received."}

        def on_tick(tick: Tick) -> bool:
            buffer.append(tick)
            if len(buffer) < self.settings.long_window:
                return False

            outcome = self._process_ticks(list(buffer), mode="live")
            result.update(outcome)
            return outcome.get("signal") in {Signal.BUY_CE.value, Signal.BUY_PE.value}

        streamer = UpstoxMarketStreamer(self.settings, on_tick=on_tick)
        streamer.run(max_ticks=self.settings.live_max_ticks)
        return result

    def run_backtest(self) -> dict[str, str]:
        ticks = self.tick_source.load_ticks()
        backtester = Backtester(self.settings, self.strategy, self.trade_logger)
        summary = backtester.run(ticks)
        return {
            "mode": "backtest",
            "total_trades": str(summary.total_trades),
            "wins": str(summary.wins),
            "losses": str(summary.losses),
            "net_pnl": f"{summary.net_pnl:.2f}",
            "win_rate": f"{summary.win_rate:.2%}",
            "log_file": self.settings.backtest_log_file,
        }

    def _process_ticks(self, ticks: list[Tick], mode: str) -> dict[str, str]:
        decision = self.strategy.evaluate(ticks)
        result = {
            "mode": mode,
            "signal": decision.signal.value,
            "confidence": f"{decision.confidence:.2f}",
            "reason": decision.reason,
            "strategy_name": decision.strategy_name,
            "advisor_source": decision.advisor_source,
            "underlying_price": f"{decision.underlying_price:.2f}",
        }

        self.trade_logger.log_signal(
            timestamp=ticks[-1].timestamp,
            mode=mode,
            signal=decision.signal.value,
            confidence=decision.confidence,
            underlying_price=decision.underlying_price,
            strategy_name=decision.strategy_name,
            advisor_source=decision.advisor_source,
            notes=decision.reason,
        )

        if decision.signal == Signal.HOLD:
            result["execution"] = "No order placed."
            return result

        option_contract = self.option_selector.select_option_contract(decision)
        trade_plan = self.risk_manager.build_trade_plan(decision, option_contract)
        if trade_plan is None:
            result["execution"] = "No trade plan built."
            return result

        broker = self.live_broker if self.settings.order_enabled else self.paper_broker
        broker_result = broker.place_trade(trade_plan)
        result["execution"] = broker_result.message
        result["broker_order_id"] = broker_result.broker_order_id or ""
        result["stop_loss_order_id"] = broker_result.stop_loss_order_id or ""
        result["option_symbol"] = option_contract.trading_symbol
        result["option_price"] = f"{option_contract.last_price:.2f}"
        result["stop_loss_price"] = f"{trade_plan.stop_loss_price:.2f}"
        result["target_price"] = f"{trade_plan.target_price:.2f}"
        result["product"] = trade_plan.entry_order.product

        self.trade_logger.log_trade(
            TradeLogEntry(
                timestamp=ticks[-1].timestamp,
                mode=mode,
                signal=decision.signal.value,
                confidence=decision.confidence,
                underlying_price=decision.underlying_price,
                option_symbol=option_contract.trading_symbol,
                option_price=option_contract.last_price,
                quantity=trade_plan.entry_order.quantity,
                status="filled" if broker_result.success else "rejected",
                notes=decision.reason,
                strategy_name=decision.strategy_name,
                advisor_source=decision.advisor_source,
                stop_loss_price=trade_plan.stop_loss_price,
                target_price=trade_plan.target_price,
            )
        )
        return result
