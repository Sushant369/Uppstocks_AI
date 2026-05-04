from __future__ import annotations

import json

import requests

from app.config import Settings
from app.models import Signal, StrategyDecision, Tick


class LlmStrategyAdvisor:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def advise(self, ticks: list[Tick], indicator_summary: dict[str, float]) -> StrategyDecision:
        if not self.settings.openai_api_key:
            raise ValueError("Missing OPENAI_API_KEY in environment.")

        payload = {
            "model": self.settings.openai_model,
            "reasoning": {"effort": self.settings.openai_reasoning_effort},
            "input": [
                {
                    "role": "system",
                    "content": [
                        {
                            "type": "input_text",
                            "text": (
                                "You are a cautious financial strategy assistant for NIFTY options. "
                                "Return JSON only. Never claim guaranteed profit. "
                                "Choose only BUY_CE, BUY_PE, or HOLD. "
                                "Prefer HOLD when conviction is weak. "
                                "Set stop_loss_pct and target_pct as positive decimals."
                            ),
                        }
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_text",
                            "text": self._build_prompt(ticks, indicator_summary),
                        }
                    ],
                },
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "strategy_advice",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": {
                            "signal": {"type": "string", "enum": ["BUY_CE", "BUY_PE", "HOLD"]},
                            "confidence": {"type": "number"},
                            "strategy_name": {"type": "string"},
                            "reason": {"type": "string"},
                            "stop_loss_pct": {"type": "number"},
                            "target_pct": {"type": "number"},
                        },
                        "required": [
                            "signal",
                            "confidence",
                            "strategy_name",
                            "reason",
                            "stop_loss_pct",
                            "target_pct",
                        ],
                        "additionalProperties": False,
                    },
                }
            },
        }

        response = requests.post(
            f"{self.settings.openai_base_url}/responses",
            headers={
                "Authorization": f"Bearer {self.settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        parsed = self._extract_json(data)
        signal = Signal(parsed["signal"])
        confidence = max(0.0, min(float(parsed["confidence"]), 1.0))
        stop_loss_pct = max(self.settings.min_stop_loss_pct, float(parsed["stop_loss_pct"]))
        target_pct = max(self.settings.min_target_pct, float(parsed["target_pct"]))
        return StrategyDecision(
            signal=signal,
            confidence=confidence,
            reason=parsed["reason"],
            underlying_price=indicator_summary["current_price"],
            strategy_name=parsed["strategy_name"],
            advisor_source="llm",
            stop_loss_pct=stop_loss_pct,
            target_pct=target_pct,
        )

    def _build_prompt(self, ticks: list[Tick], indicator_summary: dict[str, float]) -> str:
        recent_ticks = [
            {"timestamp": tick.timestamp, "price": round(tick.price, 2)}
            for tick in ticks[-min(len(ticks), self.settings.llm_context_ticks) :]
        ]
        return json.dumps(
            {
                "task": "Decide strategy for the next options entry on NIFTY using live tick pattern summary.",
                "constraints": {
                    "allowed_signals": ["BUY_CE", "BUY_PE", "HOLD"],
                    "prefer_hold_under_uncertainty": True,
                    "delivery_only_product": "D",
                    "must_include_stop_loss": True,
                },
                "indicators": indicator_summary,
                "recent_ticks": recent_ticks,
            }
        )

    def _extract_json(self, response_json: dict) -> dict[str, object]:
        for item in response_json.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    text = content.get("text", "{}")
                    return json.loads(text)
        raise ValueError(f"Unexpected OpenAI response format: {response_json}")
