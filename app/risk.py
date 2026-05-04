from __future__ import annotations

from app.config import Settings
from app.models import OptionContract, OrderRequest, Signal, StrategyDecision, TradePlan


class RiskManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def build_trade_plan(
        self,
        decision: StrategyDecision,
        option_contract: OptionContract,
    ) -> TradePlan | None:
        if decision.signal == Signal.HOLD:
            return None

        quantity = self.settings.order_quantity or option_contract.lot_size
        estimated_cost = option_contract.last_price * quantity
        if estimated_cost > self.settings.max_capital_per_trade:
            raise ValueError(
                f"Trade rejected by risk limit. Estimated cost {estimated_cost:.2f} "
                f"exceeds max capital {self.settings.max_capital_per_trade:.2f}."
            )

        stop_loss_price = round(
            max(option_contract.last_price * (1 - decision.stop_loss_pct), 0.05),
            2,
        )
        target_price = round(option_contract.last_price * (1 + decision.target_pct), 2)

        entry_order = OrderRequest(
            instrument_key=option_contract.instrument_key,
            quantity=quantity,
            transaction_type="BUY",
            trading_symbol=option_contract.trading_symbol,
            order_type="MARKET",
            product="D",
        )
        stop_loss_order = OrderRequest(
            instrument_key=option_contract.instrument_key,
            quantity=quantity,
            transaction_type="SELL",
            trading_symbol=option_contract.trading_symbol,
            order_type="SL-M",
            product="D",
            trigger_price=stop_loss_price,
        )
        return TradePlan(
            entry_order=entry_order,
            stop_loss_order=stop_loss_order,
            target_price=target_price,
            stop_loss_price=stop_loss_price,
        )
