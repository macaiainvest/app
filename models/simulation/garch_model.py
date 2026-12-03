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
"""GARCH model for volatility estimation and forecasting."""

from __future__ import annotations

import pandas as pd
from arch import arch_model

from utils.logger import get_logger

logger = get_logger(__name__)


class GarchModel:
    """Wraps the `arch` package's GARCH(1,1) model for volatility forecasting."""

    def __init__(self, p: int = 1, q: int = 1, dist: str = "normal") -> None:
        self.p = p
        self.q = q
        self.dist = dist
        self._fitted = None

    def fit(self, df: pd.DataFrame, column: str = "close") -> "GarchModel":
        returns = 100 * df[column].pct_change().dropna()
        model = arch_model(returns, vol="Garch", p=self.p, q=self.q, dist=self.dist)
        self._fitted = model.fit(disp="off")
        return self

    def forecast_volatility(self, horizon: int = 10) -> pd.Series:
        """Return the annualized-style forecasted conditional volatility for the next `horizon` days."""
        if self._fitted is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")
        forecast = self._fitted.forecast(horizon=horizon)
        variance = forecast.variance.iloc[-1]
        return (variance ** 0.5).reset_index(drop=True)

    def is_high_volatility(self, threshold: float = 2.0) -> bool:
        """Heuristic check comparing the latest conditional volatility against a threshold (%)."""
        if self._fitted is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")
        latest_vol = self._fitted.conditional_volatility.iloc[-1]
        return bool(latest_vol > threshold)
