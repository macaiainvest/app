# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Walk-forward backtesting helpers for existing technical signals."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from models.technical_analysis import generate_trade_signal


@dataclass
class BacktestResult:
    decisions: int
    wins: int
    win_rate: float
    mean_horizon_return: float
    buy_decisions: int
    sell_decisions: int
    max_drawdown: float
    total_return: float
    benchmark_return: float
    annualized_return: float
    annualized_volatility: float
    sharpe_ratio: float
    transaction_cost_bps: float


def walk_forward_backtest(
    df: pd.DataFrame,
    horizon: int = 10,
    step: int = 5,
    warmup: int = 60,
    transaction_cost_bps: float = 0.0,
) -> BacktestResult:
    """Backtest non-overlapping technical signals against buy-and-hold.

    Costs are charged on both entry and exit. Short-sale losses are capped at
    the allocated notional; financing, borrow fees and slippage are not modeled.
    """
    if horizon <= 0 or step <= 0 or warmup < 1:
        raise ValueError("Orizzonte, passo e warmup devono essere positivi.")
    if step < horizon:
        raise ValueError("Il passo deve essere almeno pari all'orizzonte per evitare rendimenti sovrapposti.")
    if not math.isfinite(transaction_cost_bps) or transaction_cost_bps < 0:
        raise ValueError("I costi di transazione devono essere finiti e non negativi.")
    if transaction_cost_bps >= 10_000:
        raise ValueError("Il costo di transazione per lato deve essere inferiore al 100%.")
    if df is None or df.empty or len(df) < warmup + horizon + step:
        raise ValueError("Storico insufficiente per il backtest.")
    if "close" not in df or not np.isfinite(df["close"].to_numpy(dtype=float)).all():
        raise ValueError("La serie dei prezzi di chiusura non è valida.")
    if (df["close"] <= 0).any():
        raise ValueError("I prezzi di chiusura devono essere positivi.")

    wins = 0
    decisions = 0
    buy_decisions = 0
    sell_decisions = 0
    returns: list[float] = []
    equity = [1.0]
    benchmark_start_price: float | None = None
    benchmark_end_price: float | None = None
    round_trip_multiplier = (1.0 - transaction_cost_bps / 10_000) ** 2

    for end in range(warmup, len(df) - horizon + 1, step):
        window = df.iloc[:end].copy()
        signal = generate_trade_signal(window)
        start_price = float(df["close"].iloc[end - 1])
        end_price = float(df["close"].iloc[min(end - 1 + horizon, len(df) - 1)])
        if benchmark_start_price is None:
            benchmark_start_price = start_price
        benchmark_end_price = end_price
        return_ratio = end_price / start_price - 1.0

        if signal.action.startswith("COMPRA"):
            strategy_return = max(-1.0, (1.0 + return_ratio) * round_trip_multiplier - 1.0)
            buy_decisions += 1
        elif signal.action.startswith("VENDI"):
            strategy_return = max(-1.0, (1.0 - return_ratio) * round_trip_multiplier - 1.0)
            sell_decisions += 1
        else:
            strategy_return = 0.0

        decisions += 1
        wins += int(strategy_return > 0.0)
        returns.append(strategy_return)
        equity.append(equity[-1] * (1.0 + strategy_return))

    equity_series = pd.Series(equity)
    peaks = equity_series.cummax()
    drawdowns = equity_series / peaks - 1.0
    total_return = equity[-1] - 1.0
    annualization_factor = 252.0 / step
    annualized_volatility = (
        float(np.std(returns, ddof=1) * np.sqrt(annualization_factor)) if len(returns) > 1 else 0.0
    )
    annualized_return = (
        float((equity[-1] ** (annualization_factor / decisions)) - 1.0) if equity[-1] > 0 and decisions else -1.0
    )
    mean_return = float(np.mean(returns)) if returns else 0.0
    sharpe_ratio = (
        float(mean_return / np.std(returns, ddof=1) * np.sqrt(annualization_factor))
        if len(returns) > 1 and np.std(returns, ddof=1) > 0
        else 0.0
    )
    benchmark_return = (
        (benchmark_end_price / benchmark_start_price) * round_trip_multiplier - 1.0
        if benchmark_start_price is not None and benchmark_end_price is not None
        else 0.0
    )
    return BacktestResult(
        decisions=decisions,
        wins=wins,
        win_rate=wins / decisions if decisions else 0.0,
        mean_horizon_return=float(np.mean(returns)) if returns else 0.0,
        buy_decisions=buy_decisions,
        sell_decisions=sell_decisions,
        max_drawdown=float(drawdowns.min()),
        total_return=total_return,
        benchmark_return=benchmark_return,
        annualized_return=annualized_return,
        annualized_volatility=annualized_volatility,
        sharpe_ratio=sharpe_ratio,
        transaction_cost_bps=transaction_cost_bps,
    )
