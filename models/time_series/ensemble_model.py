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
"""Performance-weighted ensemble of ARIMA, Prophet, LSTM and the custom
drift/volatility model.

Rather than trusting a single model, each component is backtested on a
held-out slice of the calibration window and given a weight proportional to
1/RMSE (inverse-error weighting - a standard, simple way to combine
forecasters without any additional training). Components that fail to fit
(missing optional dependency, unstable convergence, too little data) are
dropped instead of crashing the ensemble.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class _Component:
    name: str
    weight: float
    forecast_fn: Callable[[int], np.ndarray]


@dataclass
class EnsembleResult:
    forecast: pd.DataFrame  # columns: date, forecast, lower, upper
    weights: dict[str, float] = field(default_factory=dict)
    notes: str = ""


def _rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(actual) - np.asarray(predicted)) ** 2)))


class EnsembleForecastModel:
    """Combines ARIMA, Prophet, LSTM and DriftVolatilityModel with backtest-based weights."""

    def __init__(self, arima_order: tuple[int, int, int] = (2, 1, 0), lstm_params: dict | None = None) -> None:
        self.arima_order = arima_order
        self.lstm_params = lstm_params or {"lookback": 20, "units": 50, "epochs": 20, "batch_size": 16}
        self._components: list[_Component] = []
        self._weights: dict[str, float] = {}

    def _backtest_rmse(self, train: pd.DataFrame, test: pd.DataFrame, predict_fn) -> float | None:
        try:
            predicted = predict_fn(train, len(test))
            return _rmse(test["close"].to_numpy(), np.asarray(predicted))
        except Exception as exc:  # noqa: BLE001 - a failing component is simply excluded
            logger.debug("Componente ensemble scartata durante il backtest: %s", exc)
            return None

    def fit(self, df: pd.DataFrame, column: str = "close") -> "EnsembleForecastModel":
        test_size = max(5, min(30, len(df) // 6))
        train, test = df.iloc[:-test_size], df.iloc[-test_size:]

        def _arima_predict(train_df, steps):
            from models.time_series.arima_model import ArimaModel

            return ArimaModel(order=self.arima_order).fit(train_df[column]).forecast(steps=steps).to_numpy()

        def _prophet_predict(train_df, steps):
            from models.time_series.prophet_model import ProphetModel

            out = ProphetModel().fit(train_df, value_column=column).forecast(periods=steps)
            return out["forecast"].to_numpy()

        def _lstm_predict(train_df, steps):
            from models.time_series.lstm_model import LSTMModel

            return LSTMModel(**self.lstm_params).fit(train_df[column].astype(float)).forecast(steps=steps)

        def _drift_predict(train_df, steps):
            from models.time_series.drift_volatility_model import DriftVolatilityModel

            return DriftVolatilityModel().fit(train_df[column]).forecast(steps=steps)["forecast"].to_numpy()

        candidates = {
            "ARIMA": _arima_predict,
            "Prophet": _prophet_predict,
            "LSTM": _lstm_predict,
            "Drift": _drift_predict,
        }

        rmse_by_name: dict[str, float] = {}
        for name, fn in candidates.items():
            rmse = self._backtest_rmse(train, test, fn)
            if rmse is not None and rmse > 0:
                rmse_by_name[name] = rmse

        if not rmse_by_name:
            raise RuntimeError("Nessun modello dell'ensemble e' riuscito ad addestrarsi su questi dati.")

        inv_errors = {name: 1.0 / rmse for name, rmse in rmse_by_name.items()}
        total = sum(inv_errors.values())
        self._weights = {name: value / total for name, value in inv_errors.items()}

        self._full_fit_fns = {name: candidates[name] for name in self._weights}
        self._df, self._column = df, column
        return self

    def forecast(self, steps: int = 30) -> EnsembleResult:
        if not self._weights:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")

        predictions: dict[str, np.ndarray] = {}
        for name, fn in self._full_fit_fns.items():
            try:
                predictions[name] = np.asarray(fn(self._df, steps), dtype=float)
            except Exception as exc:  # noqa: BLE001 - drop component if the final refit fails
                logger.debug("Componente %s esclusa dalla previsione finale: %s", name, exc)

        if not predictions:
            raise RuntimeError("Nessun componente dell'ensemble disponibile per la previsione finale.")

        # Renormalize weights over the components that actually produced a forecast.
        active_weights = {name: self._weights[name] for name in predictions if name in self._weights}
        total = sum(active_weights.values())
        active_weights = {name: w / total for name, w in active_weights.items()}

        stacked = np.vstack([predictions[name] * active_weights[name] for name in predictions])
        combined = stacked.sum(axis=0)

        spread = np.vstack(list(predictions.values())).std(axis=0)
        last_date = self._df["date"].iloc[-1] if "date" in self._df.columns else pd.Timestamp.now()
        dates = pd.date_range(start=last_date, periods=steps + 1, freq="D")[1:]

        result_df = pd.DataFrame({
            "date": dates,
            "forecast": combined,
            "lower": combined - spread,
            "upper": combined + spread,
        })
        notes = "pesi: " + ", ".join(f"{name}={w:.2f}" for name, w in sorted(active_weights.items(), key=lambda kv: -kv[1]))
        return EnsembleResult(forecast=result_df, weights=active_weights, notes=notes)
