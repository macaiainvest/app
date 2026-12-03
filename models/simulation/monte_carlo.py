# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
"""Monte Carlo simulation for portfolio/asset risk evaluation."""

from __future__ import annotations

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


class MonteCarloSimulator:
    """Simulates future price paths using Geometric Brownian Motion."""

    def __init__(self, num_simulations: int = 1000, num_days: int = 252, seed: int | None = None) -> None:
        self.num_simulations = num_simulations
        self.num_days = num_days
        self._rng = np.random.default_rng(seed)

    def simulate(self, df: pd.DataFrame, column: str = "close") -> np.ndarray:
        """Return an array of shape (num_days, num_simulations) with simulated price paths."""
        returns = df[column].pct_change().dropna()
        mu, sigma = returns.mean(), returns.std()
        last_price = df[column].iloc[-1]

        daily_returns = self._rng.normal(mu, sigma, size=(self.num_days, self.num_simulations))
        price_paths = np.zeros_like(daily_returns)
        price_paths[0] = last_price * (1 + daily_returns[0])
        for t in range(1, self.num_days):
            price_paths[t] = price_paths[t - 1] * (1 + daily_returns[t])
        return price_paths

    def risk_summary(self, df: pd.DataFrame, column: str = "close", confidence: float = 0.95) -> dict:
        """Compute Value-at-Risk and expected price range from the simulation."""
        paths = self.simulate(df, column=column)
        final_prices = paths[-1]
        var_percentile = (1 - confidence) * 100
        var_value = float(np.percentile(final_prices, var_percentile))
        return {
            "mean_final_price": float(final_prices.mean()),
            "min_final_price": float(final_prices.min()),
            "max_final_price": float(final_prices.max()),
            "value_at_risk": var_value,
            "confidence": confidence,
        }

    def analysis(self, df: pd.DataFrame, column: str = "close", confidence: float = 0.95) -> dict:
        """Return paths and distribution metrics for charting and scenario reporting."""
        paths = self.simulate(df, column=column)
        final_prices = paths[-1]
        last_price = float(df[column].iloc[-1])
        lower_q = (1.0 - confidence) / 2.0
        upper_q = 1.0 - lower_q

        quantiles = np.quantile(paths, [lower_q, 0.5, upper_q], axis=1)
        final_returns = final_prices / last_price - 1.0
        return {
            "paths": paths,
            "median_path": quantiles[1],
            "lower_path": quantiles[0],
            "upper_path": quantiles[2],
            "mean_final_price": float(final_prices.mean()),
            "median_final_price": float(np.median(final_prices)),
            "lower_final_price": float(quantiles[0, -1]),
            "upper_final_price": float(quantiles[2, -1]),
            "value_at_risk": float(np.percentile(final_returns, (1.0 - confidence) * 100)),
            "probability_gain": float(np.mean(final_returns > 0.0)),
            "probability_loss": float(np.mean(final_returns < 0.0)),
            "confidence": confidence,
            "last_price": last_price,
        }
