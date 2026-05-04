from __future__ import annotations

from app.config import Settings
from app.indicators import summarize_ticks
from app.llm_advisor import LlmStrategyAdvisor
from app.models import Signal, StrategyDecision, Tick


class MomentumStrategy:
    def __init__(self, settings: Settings) -> None:
        if settings.short_window >= settings.long_window:
            raise ValueError("SHORT_WINDOW must be smaller than LONG_WINDOW.")
        self.settings = settings
        self.llm_advisor = LlmStrategyAdvisor(settings) if settings.enable_llm_advisor else None

    def evaluate(self, ticks: list[Tick]) -> StrategyDecision:
        indicators = summarize_ticks(
            ticks,
            short_window=self.settings.short_window,
            long_window=self.settings.long_window,
        )
        rules_decision = self._evaluate_rules(indicators)

        if not self.llm_advisor:
            return rules_decision

        llm_decision = self.llm_advisor.advise(ticks, indicators)
        if llm_decision.confidence < self.settings.llm_min_confidence:
            return StrategyDecision(
                signal=Signal.HOLD,
                confidence=llm_decision.confidence,
                reason=(
                    f"LLM confidence {llm_decision.confidence:.2f} is below minimum "
                    f"{self.settings.llm_min_confidence:.2f}. {llm_decision.reason}"
                ),
                underlying_price=llm_decision.underlying_price,
                strategy_name=llm_decision.strategy_name,
                advisor_source=llm_decision.advisor_source,
                stop_loss_pct=llm_decision.stop_loss_pct,
                target_pct=llm_decision.target_pct,
            )

        if llm_decision.signal != rules_decision.signal and rules_decision.signal != Signal.HOLD:
            return StrategyDecision(
                signal=Signal.HOLD,
                confidence=min(llm_decision.confidence, rules_decision.confidence),
                reason=(
                    f"LLM and rules disagree. LLM={llm_decision.signal.value}, "
                    f"rules={rules_decision.signal.value}. Holding position."
                ),
                underlying_price=llm_decision.underlying_price,
                strategy_name=f"{llm_decision.strategy_name}+rules-confirmation",
                advisor_source="hybrid",
                stop_loss_pct=llm_decision.stop_loss_pct,
                target_pct=llm_decision.target_pct,
            )

        return llm_decision

    def _evaluate_rules(self, indicators: dict[str, float]) -> StrategyDecision:
        raw_score = (indicators["momentum"] * 0.7) + (indicators["intraday_return"] * 0.3)
        confidence = min(abs(raw_score) * 100, 1.0)
        threshold = self.settings.signal_threshold / 100

        if raw_score >= threshold:
            return StrategyDecision(
                signal=Signal.BUY_CE,
                confidence=confidence,
                reason=(
                    f"Bullish trend detected: short_avg={indicators['short_avg']:.2f}, "
                    f"long_avg={indicators['long_avg']:.2f}, return={indicators['intraday_return']:.4f}, "
                    f"score={raw_score:.5f}"
                ),
                underlying_price=indicators["current_price"],
                strategy_name="momentum-breakout",
                advisor_source="rules",
                stop_loss_pct=self.settings.stop_loss_pct,
                target_pct=self.settings.target_pct,
            )

        if raw_score <= -threshold:
            return StrategyDecision(
                signal=Signal.BUY_PE,
                confidence=confidence,
                reason=(
                    f"Bearish trend detected: short_avg={indicators['short_avg']:.2f}, "
                    f"long_avg={indicators['long_avg']:.2f}, return={indicators['intraday_return']:.4f}, "
                    f"score={raw_score:.5f}"
                ),
                underlying_price=indicators["current_price"],
                strategy_name="momentum-breakdown",
                advisor_source="rules",
                stop_loss_pct=self.settings.stop_loss_pct,
                target_pct=self.settings.target_pct,
            )

        return StrategyDecision(
            signal=Signal.HOLD,
            confidence=confidence,
            reason=(
                f"No strong edge: short_avg={indicators['short_avg']:.2f}, "
                f"long_avg={indicators['long_avg']:.2f}, return={indicators['intraday_return']:.4f}, "
                f"score={raw_score:.5f}"
            ),
            underlying_price=indicators["current_price"],
            strategy_name="no-trade",
            advisor_source="rules",
            stop_loss_pct=self.settings.stop_loss_pct,
            target_pct=self.settings.target_pct,
        )
