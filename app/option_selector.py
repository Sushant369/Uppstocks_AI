from __future__ import annotations

from math import fabs

from app.config import Settings
from app.models import OptionContract, Signal, StrategyDecision
from app.upstox_api import UpstoxApiClient


class OptionSelector:
    def __init__(self, settings: Settings, api_client: UpstoxApiClient) -> None:
        self.settings = settings
        self.api_client = api_client

    def select_option_contract(self, decision: StrategyDecision) -> OptionContract:
        expiry_date = self.api_client.resolve_expiry_date(
            self.settings.nifty50_instrument_key,
            self.settings.option_expiry_date,
        )
        chain_rows = self.api_client.get_option_chain(
            self.settings.nifty50_instrument_key,
            expiry_date,
        )
        option_type = "CE" if decision.signal == Signal.BUY_CE else "PE"
        target_delta = self.settings.preferred_delta if option_type == "CE" else -self.settings.preferred_delta

        candidates: list[OptionContract] = []
        for row in chain_rows:
            strike_price = float(row.get("strike_price", 0))
            if abs(strike_price - decision.underlying_price) > self.settings.option_chain_near_strikes * 50:
                continue

            option_data = row["call_options"] if option_type == "CE" else row["put_options"]
            market_data = option_data.get("market_data", {})
            greeks = option_data.get("option_greeks", {})
            volume = int(market_data.get("volume") or 0)
            open_interest = int(market_data.get("oi") or 0)
            if volume < self.settings.option_chain_min_volume:
                continue
            if open_interest < self.settings.option_chain_min_oi:
                continue

            candidates.append(
                OptionContract(
                    instrument_key=option_data["instrument_key"],
                    trading_symbol=option_data.get("trading_symbol", f"{option_type} {strike_price:.0f}"),
                    option_type=option_type,
                    strike_price=strike_price,
                    expiry=row["expiry"],
                    lot_size=int(option_data.get("lot_size") or row.get("lot_size") or 1),
                    last_price=float(market_data.get("ltp") or 0.0),
                    bid_price=float(market_data.get("bid_price") or 0.0),
                    ask_price=float(market_data.get("ask_price") or 0.0),
                    volume=volume,
                    open_interest=open_interest,
                    delta=float(greeks.get("delta") or 0.0),
                    iv=float(greeks.get("iv") or 0.0),
                    underlying_spot_price=float(row.get("underlying_spot_price") or decision.underlying_price),
                )
            )

        if not candidates:
            raise ValueError(
                f"No liquid {option_type} contracts found for expiry {expiry_date}. "
                "Try lowering OPTION_CHAIN_MIN_OI or OPTION_CHAIN_MIN_VOLUME."
            )

        candidates.sort(
            key=lambda contract: (
                fabs(contract.delta - target_delta),
                fabs(contract.strike_price - contract.underlying_spot_price),
                -contract.open_interest,
                -contract.volume,
            )
        )
        return candidates[0]
