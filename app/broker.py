from __future__ import annotations

from dataclasses import asdict

import requests

from app.config import Settings
from app.models import OrderRequest, OrderResult, TradePlan


class PaperBroker:
    def place_trade(self, trade_plan: TradePlan) -> OrderResult:
        return OrderResult(
            success=True,
            message=(
                "Paper trade executed with protective stop-loss. "
                f"Entry={asdict(trade_plan.entry_order)} "
                f"StopLoss={asdict(trade_plan.stop_loss_order) if trade_plan.stop_loss_order else None}"
            ),
            broker_order_id="paper-entry-001",
            stop_loss_order_id="paper-sl-001" if trade_plan.stop_loss_order else None,
        )


class UpstoxBroker:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def place_trade(self, trade_plan: TradePlan) -> OrderResult:
        if not self.settings.order_enabled:
            raise PermissionError(
                "Live trading is disabled. Set UPSTOX_ORDER_ENABLED=true only after validation."
            )
        if not self.settings.upstox_access_token:
            raise ValueError("Missing UPSTOX_ACCESS_TOKEN in environment.")

        entry_payload = self._place_order(trade_plan.entry_order)
        stop_loss_order_id = None
        if trade_plan.stop_loss_order is not None:
            stop_loss_payload = self._place_order(trade_plan.stop_loss_order)
            stop_loss_order_id = stop_loss_payload.get("data", {}).get("order_id")

        return OrderResult(
            success=True,
            message=(
                f"Live delivery trade placed on Upstox for {trade_plan.entry_order.trading_symbol}. "
                f"Stop-loss trigger set at {trade_plan.stop_loss_price:.2f}. "
                f"Target reference is {trade_plan.target_price:.2f}."
            ),
            broker_order_id=entry_payload.get("data", {}).get("order_id"),
            stop_loss_order_id=stop_loss_order_id,
        )

    def _place_order(self, order: OrderRequest) -> dict:
        response = requests.post(
            f"{self.settings.upstox_hft_base_url}/v2/order/place",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.settings.upstox_access_token}",
                "Content-Type": "application/json",
            },
            json={
                "quantity": order.quantity,
                "product": order.product,
                "validity": order.validity,
                "price": order.price,
                "tag": order.tag,
                "instrument_token": order.instrument_key,
                "order_type": order.order_type,
                "transaction_type": order.transaction_type,
                "disclosed_quantity": 0,
                "trigger_price": order.trigger_price,
                "is_amo": False,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()
