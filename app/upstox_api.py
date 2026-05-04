from __future__ import annotations

from datetime import date

import requests

from app.config import Settings


class UpstoxApiClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def get_option_contracts(self, instrument_key: str, expiry_date: str | None = None) -> list[dict]:
        return self._get(
            "/v2/option/contract",
            {
                "instrument_key": instrument_key,
                **({"expiry_date": expiry_date} if expiry_date else {}),
            },
        )

    def get_option_chain(self, instrument_key: str, expiry_date: str) -> list[dict]:
        return self._get(
            "/v2/option/chain",
            {"instrument_key": instrument_key, "expiry_date": expiry_date},
        )

    def resolve_expiry_date(self, instrument_key: str, configured_expiry: str) -> str:
        if configured_expiry:
            return configured_expiry

        contracts = self.get_option_contracts(instrument_key)
        expiries = sorted(
            {
                contract["expiry"]
                for contract in contracts
                if contract.get("expiry") and contract["expiry"] >= date.today().isoformat()
            }
        )
        if not expiries:
            raise ValueError("No valid option expiry date found for the selected instrument.")
        return expiries[0]

    def _get(self, path: str, params: dict[str, str]) -> list[dict]:
        if not self.settings.upstox_access_token:
            raise ValueError("Missing UPSTOX_ACCESS_TOKEN in environment.")

        response = requests.get(
            f"{self.settings.upstox_api_base_url}{path}",
            headers={
                "Accept": "application/json",
                "Authorization": f"Bearer {self.settings.upstox_access_token}",
                "Content-Type": "application/json",
            },
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", [])
        if not isinstance(data, list):
            raise ValueError(f"Unexpected Upstox response format for {path}: {payload}")
        return data
