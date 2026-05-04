from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from app.config import get_settings
from app.service import TradingService


st.set_page_config(
    page_title="Upstocks AI Dashboard",
    page_icon="U",
    layout="wide",
)


def load_table(path: str) -> pd.DataFrame:
    file_path = Path(path)
    if not file_path.exists():
        return pd.DataFrame()
    return pd.read_csv(file_path)


def load_ticks(path: str) -> pd.DataFrame:
    file_path = Path(path)
    if not file_path.exists():
        return pd.DataFrame(columns=["timestamp", "price"])
    ticks = pd.read_csv(file_path)
    if "timestamp" in ticks.columns:
        ticks["timestamp"] = pd.to_datetime(ticks["timestamp"], errors="coerce")
    return ticks


def metric_row(result: dict[str, str] | None) -> None:
    if not result:
        st.info("Run CSV mode, live mode, or backtest to populate the dashboard.")
        return

    cols = st.columns(5)
    cols[0].metric("Mode", result.get("mode", "-"))
    cols[1].metric("Signal", result.get("signal", "-"))
    cols[2].metric("Confidence", result.get("confidence", "-"))
    cols[3].metric("Underlying", result.get("underlying_price", "-"))
    cols[4].metric("Option", result.get("option_symbol", result.get("total_trades", "-")))


def render_result(result: dict[str, str] | None) -> None:
    if not result:
        return

    st.subheader("Latest Result")
    metric_row(result)
    left, right = st.columns([2, 1])
    left.text_area("Reason", result.get("reason", "No explanation yet."), height=120)
    right.text_area("Execution", result.get("execution", "No execution yet."), height=120)

    detail_keys = [
        key
        for key in result
        if key not in {"reason", "execution"}
    ]
    st.dataframe(pd.DataFrame([{"key": key, "value": result[key]} for key in detail_keys]), use_container_width=True)


def main() -> None:
    settings = get_settings()
    service = TradingService(settings)

    if "latest_result" not in st.session_state:
        st.session_state.latest_result = None

    st.title("Upstocks AI Dashboard")
    st.caption("Monitor tick data, strategy decisions, option selection, and trade logs from one place.")

    with st.sidebar:
        st.subheader("Controls")
        if st.button("Run CSV Analysis", use_container_width=True):
            try:
                st.session_state.latest_result = service.run_once_from_csv()
            except Exception as exc:  # pragma: no cover
                st.session_state.latest_result = {"mode": "csv-paper", "execution": f"Error: {exc}"}

        if st.button("Run Backtest", use_container_width=True):
            try:
                st.session_state.latest_result = service.run_backtest()
            except Exception as exc:  # pragma: no cover
                st.session_state.latest_result = {"mode": "backtest", "execution": f"Error: {exc}"}

        if st.button("Run Live Feed", use_container_width=True):
            try:
                st.session_state.latest_result = service.run_live()
            except Exception as exc:  # pragma: no cover
                st.session_state.latest_result = {"mode": "live", "execution": f"Error: {exc}"}

        st.divider()
        st.subheader("Environment")
        st.write(f"Tick file: `{settings.ticks_file}`")
        st.write(f"Order enabled: `{settings.order_enabled}`")
        st.write(f"Instrument: `{settings.nifty50_instrument_key}`")
        st.write(f"Stream mode: `{settings.market_stream_mode}`")
        st.write(f"Preferred delta: `{settings.preferred_delta}`")
        st.write(f"LLM advisor: `{settings.enable_llm_advisor}`")
        st.write(f"OpenAI model: `{settings.openai_model}`")

    render_result(st.session_state.latest_result)

    ticks = load_ticks(settings.ticks_file)
    signals = load_table(settings.signal_log_file)
    trades = load_table(settings.trade_log_file)
    backtests = load_table(settings.backtest_log_file)

    chart_col, summary_col = st.columns([2, 1])
    with chart_col:
        st.subheader("Tick Trend")
        if ticks.empty:
            st.warning("No tick file found.")
        else:
            chart_data = ticks.set_index("timestamp")[["price"]] if "timestamp" in ticks.columns else ticks[["price"]]
            st.line_chart(chart_data, height=320)

    with summary_col:
        st.subheader("Quick Stats")
        st.metric("Signals Logged", str(len(signals.index)))
        st.metric("Trades Logged", str(len(trades.index)))
        st.metric("Backtest Trades", str(len(backtests.index)))
        if not backtests.empty and "pnl" in backtests.columns:
            st.metric("Backtest Net PnL", f"{backtests['pnl'].sum():.2f}")

    st.subheader("Recent Signals")
    if signals.empty:
        st.info("No signals logged yet.")
    else:
        st.dataframe(signals.tail(20), use_container_width=True, hide_index=True)

    st.subheader("Recent Trades")
    if trades.empty:
        st.info("No trades logged yet.")
    else:
        st.dataframe(trades.tail(20), use_container_width=True, hide_index=True)

    st.subheader("Backtest Ledger")
    if backtests.empty:
        st.info("No backtest trades logged yet.")
    else:
        pnl_col = st.columns(2)
        if "pnl" in backtests.columns:
            pnl_col[0].bar_chart(backtests["pnl"], height=220)
        if "signal" in backtests.columns:
            signal_mix = backtests["signal"].value_counts()
            pnl_col[1].bar_chart(signal_mix, height=220)
        st.dataframe(backtests.tail(50), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
