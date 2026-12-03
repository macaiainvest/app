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
"""Custom drift/volatility forecasting model (built for MacaiaInvest).

ARIMA/LSTM/Prophet all try to fit *shape* into the series; on efficient,
close-to-random-walk assets they tend to either overfit noise or collapse to
a flat line. This model instead forecasts the price as a geometric drift
(exponentially-weighted mean daily log-return, so recent behavior matters
more) and reports a volatility-based confidence band around it - i.e. it
is honest about uncertainty instead of pretending to know the exact path.

It is not meant to "beat the market": no model can reliably do that on
price level (see docs/forecast_reliability.md). Its purpose is to provide a
well-calibrated baseline whose confidence interval actually contains the
realized price most of the time, which is what "attendibilita'" should mean
for a price forecast.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


class DriftVolatilityModel:
    """Exponentially-weighted drift + volatility band forecaster.

    Parameters
    ----------
    halflife: half-life (in trading days) of the exponential weighting used
        for both the drift (mean log-return) and the volatility estimate.
    z_score: number of standard deviations used for the confidence band
        (1.645 ~ 90%, 1.96 ~ 95%).
    """

    def __init__(self, halflife: int = 20, z_score: float = 1.645) -> None:
        self.halflife = halflife
        self.z_score = z_score
        self._last_price: float | None = None
        self._mu: float | None = None
        self._sigma: float | None = None

    def fit(self, series: pd.Series) -> "DriftVolatilityModel":
        prices = series.astype(float).reset_index(drop=True)
        log_returns = np.log(prices / prices.shift(1)).dropna()
        if len(log_returns) < 2:
            raise ValueError("Serie troppo corta per stimare drift e volatilita'.")
        weights = pd.Series(log_returns).ewm(halflife=self.halflife).mean()
        self._mu = float(weights.iloc[-1])
        self._sigma = float(log_returns.ewm(halflife=self.halflife).std().iloc[-1] or log_returns.std())
        self._last_price = float(prices.iloc[-1])
        return self

    def forecast(self, steps: int = 30) -> pd.DataFrame:
        """Return expected price, lower and upper confidence bounds for each step ahead."""
        if self._last_price is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")
        horizons = np.arange(1, steps + 1)
        expected = self._last_price * np.exp(self._mu * horizons)
        band = self._sigma * np.sqrt(horizons) * self.z_score
        lower = self._last_price * np.exp(self._mu * horizons - band)
        upper = self._last_price * np.exp(self._mu * horizons + band)
        return pd.DataFrame({"step": horizons, "forecast": expected, "lower": lower, "upper": upper})

    def predict_from_dataframe(self, df: pd.DataFrame, steps: int = 30, column: str = "close") -> pd.DataFrame:
        self.fit(df[column])
        result = self.forecast(steps=steps)
        last_date = df["date"].iloc[-1] if "date" in df.columns else pd.Timestamp.now()
        # Steps are trading days: calendar days would compress a 30-step forecast into 30 days.
        result["date"] = pd.bdate_range(start=pd.Timestamp(last_date) + pd.Timedelta(days=1), periods=steps)
        return result[["date", "forecast", "lower", "upper"]]
