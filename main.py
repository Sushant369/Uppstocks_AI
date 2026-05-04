from __future__ import annotations

import argparse

from app.config import get_settings
from app.service import TradingService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Upstocks AI trading app")
    parser.add_argument(
        "--mode",
        choices=["csv", "live", "backtest"],
        default="csv",
        help="Run with CSV ticks, live Upstox websocket ticks, or backtest mode.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    settings = get_settings()
    service = TradingService(settings)

    if args.mode == "live":
        result = service.run_live()
    elif args.mode == "backtest":
        result = service.run_backtest()
    else:
        result = service.run_once_from_csv()

    print("Upstocks AI Decision")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
