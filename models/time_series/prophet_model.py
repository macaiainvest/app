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
"""Prophet-based time series forecasting model (trend + seasonality)."""

from __future__ import annotations

import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


class ProphetModel:
    """Wraps Facebook/Meta Prophet for close-price forecasting with trend and seasonality."""

    def __init__(self, **prophet_kwargs) -> None:
        self.prophet_kwargs = prophet_kwargs
        self._model = None

    def _build(self):
        try:
            from prophet import Prophet  # imported lazily: heavy optional dependency

            return Prophet(**self.prophet_kwargs)
        except Exception as exc:  # noqa: BLE001 - broken installs raise odd errors (e.g. missing stan_backend)
            raise RuntimeError(
                "Prophet non è disponibile o l'installazione è danneggiata "
                f"({exc}). Reinstallalo con: pip install --force-reinstall prophet"
            ) from exc

    def fit(self, df: pd.DataFrame, date_column: str = "date", value_column: str = "close") -> "ProphetModel":
        train_df = df[[date_column, value_column]].rename(columns={date_column: "ds", value_column: "y"})
        self._model = self._build()
        try:
            self._model.fit(train_df)
        except AttributeError as exc:  # e.g. 'Prophet' object has no attribute 'stan_backend'
            raise RuntimeError(
                "L'installazione di Prophet è danneggiata (backend Stan mancante). "
                "Reinstallalo con: pip install --force-reinstall prophet cmdstanpy"
            ) from exc
        return self

    def forecast(self, periods: int = 30, freq: str = "D") -> pd.DataFrame:
        if self._model is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")
        future = self._model.make_future_dataframe(periods=periods, freq=freq)
        forecast = self._model.predict(future)
        return forecast[["ds", "yhat", "yhat_lower", "yhat_upper"]].tail(periods).rename(
            columns={"ds": "date", "yhat": "forecast", "yhat_lower": "lower", "yhat_upper": "upper"}
        )
