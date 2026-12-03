# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
"""Market stress-scenario analysis based on historical returns."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from models.simulation.monte_carlo import MonteCarloSimulator


SCENARIOS = {
    "Mercato normale": {"drift_shift": 0.0, "volatility_multiplier": 1.0},
    "Mercato rialzista": {"drift_shift": 0.0008, "volatility_multiplier": 0.8},
    "Mercato ribassista": {"drift_shift": -0.0008, "volatility_multiplier": 1.25},
    "Shock di mercato": {"drift_shift": -0.0030, "volatility_multiplier": 2.0},
}


@dataclass
class ScenarioResult:
    name: str
    paths: np.ndarray
    lower_path: np.ndarray
    median_path: np.ndarray
    upper_path: np.ndarray
    probability_gain: float
    probability_loss: float
    mean_final_return: float
    lower_final_return: float
    upper_final_return: float
    max_drawdown: float


def stress_scenario(
    df: pd.DataFrame,
    name: str = "Mercato normale",
    num_days: int = 63,
    num_simulations: int = 2000,
    seed: int = 42,
    drift_shift: float | None = None,
    volatility_multiplier: float | None = None,
) -> ScenarioResult:
    """Simulate one scenario with configurable drift and volatility stress."""
    if num_days < 1 or num_simulations < 10:
        raise ValueError("La durata e il numero di simulazioni devono essere validi.")
    if df is None or df.empty or "close" not in df.columns:
        raise ValueError("Sono necessari dati storici con una colonna close.")

    preset = SCENARIOS.get(name, SCENARIOS["Mercato normale"])
    drift_shift = preset["drift_shift"] if drift_shift is None else float(drift_shift)
    volatility_multiplier = preset["volatility_multiplier"] if volatility_multiplier is None else float(volatility_multiplier)
    if volatility_multiplier <= 0:
        raise ValueError("Il moltiplicatore di volatilità deve essere positivo.")

    returns = df["close"].pct_change().dropna()
    if returns.empty:
        raise ValueError("Storico insufficiente per la simulazione.")

    rng = np.random.default_rng(seed)
    mu = float(returns.mean()) + drift_shift
    sigma = max(float(returns.std()), 1e-6) * volatility_multiplier
    last_price = float(df["close"].iloc[-1])
    daily_returns = rng.normal(mu, sigma, size=(num_days, num_simulations))
    paths = np.empty_like(daily_returns)
    paths[0] = last_price * (1.0 + daily_returns[0])
    for index in range(1, num_days):
        paths[index] = paths[index - 1] * (1.0 + daily_returns[index])

    lower, median, upper = np.quantile(paths, [0.05, 0.5, 0.95], axis=1)
    final_returns = paths[-1] / last_price - 1.0

    running_max = np.maximum.accumulate(paths, axis=0)
    drawdowns = paths / running_max - 1.0
    max_drawdown = float(drawdowns.min())
    return ScenarioResult(
        name=name,
        paths=paths,
        lower_path=lower,
        median_path=median,
        upper_path=upper,
        probability_gain=float(np.mean(final_returns > 0.0)),
        probability_loss=float(np.mean(final_returns < 0.0)),
        mean_final_return=float(final_returns.mean()),
        lower_final_return=float(np.quantile(final_returns, 0.05)),
        upper_final_return=float(np.quantile(final_returns, 0.95)),
        max_drawdown=max_drawdown,
    )
