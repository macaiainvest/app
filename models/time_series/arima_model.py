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
"""ARIMA-based time series forecasting model."""

from __future__ import annotations

import pandas as pd
from statsmodels.tsa.arima.model import ARIMA

from utils.logger import get_logger

logger = get_logger(__name__)


class ArimaModel:
    """Wraps statsmodels ARIMA for simple close-price forecasting."""

    def __init__(self, order: tuple[int, int, int] = (5, 1, 0)) -> None:
        self.order = order
        self._fitted = None

    def fit(self, series: pd.Series) -> "ArimaModel":
        model = ARIMA(series.astype(float), order=self.order)
        self._fitted = model.fit()
        return self

    def forecast(self, steps: int = 30) -> pd.Series:
        if self._fitted is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")
        return self._fitted.forecast(steps=steps)

    def predict_from_dataframe(self, df: pd.DataFrame, steps: int = 30, column: str = "close") -> pd.DataFrame:
        """Fit on df[column] and return a DataFrame with forecasted dates and values."""
        self.fit(df[column])
        forecast_values = self.forecast(steps=steps)
        last_date = df["date"].iloc[-1] if "date" in df.columns else pd.Timestamp.now()
        future_dates = pd.date_range(start=last_date, periods=steps + 1, freq="D")[1:]
        forecast_result = self._fitted.get_forecast(steps=steps)
        confidence = forecast_result.conf_int(alpha=0.10)
        return pd.DataFrame(
            {
                "date": future_dates,
                "forecast": forecast_values.values,
                "lower": confidence.iloc[:, 0].to_numpy(),
                "upper": confidence.iloc[:, 1].to_numpy(),
            }
        )
