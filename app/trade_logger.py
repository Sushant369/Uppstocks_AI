from __future__ import annotations

import csv
from dataclasses import asdict
from pathlib import Path

from app.models import TradeLogEntry


class CsvTradeLogger:
    def __init__(self, trade_log_file: str, signal_log_file: str) -> None:
        self.trade_log_path = Path(trade_log_file)
        self.signal_log_path = Path(signal_log_file)
        self._ensure_header(self.trade_log_path, self._trade_fields())
        self._ensure_header(
            self.signal_log_path,
            [
                "timestamp",
                "mode",
                "signal",
                "confidence",
                "underlying_price",
                "strategy_name",
                "advisor_source",
                "notes",
            ],
        )

    def log_trade(self, entry: TradeLogEntry, override_path: str | None = None) -> None:
        path = Path(override_path) if override_path else self.trade_log_path
        self._ensure_header(path, list(asdict(entry).keys()))
        with path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(asdict(entry).keys()))
            writer.writerow(asdict(entry))

    def ensure_trade_file(self, override_path: str | None = None) -> None:
        path = Path(override_path) if override_path else self.trade_log_path
        self._ensure_header(path, self._trade_fields())

    def log_signal(
        self,
        *,
        timestamp: str,
        mode: str,
        signal: str,
        confidence: float,
        underlying_price: float,
        strategy_name: str,
        advisor_source: str,
        notes: str,
    ) -> None:
        with self.signal_log_path.open("a", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "timestamp",
                    "mode",
                    "signal",
                    "confidence",
                    "underlying_price",
                    "strategy_name",
                    "advisor_source",
                    "notes",
                ],
            )
            writer.writerow(
                {
                    "timestamp": timestamp,
                    "mode": mode,
                    "signal": signal,
                    "confidence": confidence,
                    "underlying_price": underlying_price,
                    "strategy_name": strategy_name,
                    "advisor_source": advisor_source,
                    "notes": notes,
                }
            )

    def _ensure_header(self, path: Path, fieldnames: list[str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            with path.open("r", encoding="utf-8", newline="") as handle:
                first_line = handle.readline().strip()
            expected = ",".join(fieldnames)
            if first_line == expected:
                return
            backup_path = path.with_suffix(path.suffix + ".bak")
            path.replace(backup_path)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()

    def _trade_fields(self) -> list[str]:
        return [
            "timestamp",
            "mode",
            "signal",
            "confidence",
            "underlying_price",
            "option_symbol",
            "option_price",
            "quantity",
            "status",
            "notes",
            "strategy_name",
            "advisor_source",
            "stop_loss_price",
            "target_price",
            "pnl",
        ]
