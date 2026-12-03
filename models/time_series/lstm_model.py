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
"""LSTM-based time series forecasting model for complex non-linear patterns."""

from __future__ import annotations

import importlib.util

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


def tensorflow_available() -> bool:
    """True if the optional tensorflow dependency can be imported on this Python."""
    return importlib.util.find_spec("tensorflow") is not None


class LSTMModel:
    """Wraps a small Keras LSTM network for close-price forecasting."""

    def __init__(self, lookback: int = 30, units: int = 50, epochs: int = 10, batch_size: int = 16) -> None:
        self.lookback = lookback
        self.units = units
        self.epochs = epochs
        self.batch_size = batch_size
        self._model = None
        self._min = 0.0
        self._max = 1.0

    def _scale(self, values: np.ndarray) -> np.ndarray:
        self._min, self._max = float(values.min()), float(values.max())
        span = (self._max - self._min) or 1.0
        return (values - self._min) / span

    def _unscale(self, values: np.ndarray) -> np.ndarray:
        span = (self._max - self._min) or 1.0
        return values * span + self._min

    def _build(self):
        if not tensorflow_available():
            raise RuntimeError(
                "Il modello LSTM richiede 'tensorflow', non disponibile per questa versione di Python. "
                "Usa un altro modello (es. Ensemble o ARIMA) oppure installa tensorflow."
            )
        from tensorflow.keras.models import Sequential  # lazy import: heavy optional dependency
        from tensorflow.keras.layers import LSTM, Dense

        model = Sequential(
            [
                LSTM(self.units, input_shape=(self.lookback, 1)),
                Dense(1),
            ]
        )
        model.compile(optimizer="adam", loss="mse")
        return model

    def fit(self, series: pd.Series) -> "LSTMModel":
        values = self._scale(series.astype(float).to_numpy())
        x_train, y_train = [], []
        for i in range(self.lookback, len(values)):
            x_train.append(values[i - self.lookback : i])
            y_train.append(values[i])

        if not x_train:
            raise ValueError("Serie storica troppo corta per la finestra di lookback impostata.")

        x_train = np.array(x_train).reshape(-1, self.lookback, 1)
        y_train = np.array(y_train)

        self._model = self._build()
        self._model.fit(x_train, y_train, epochs=self.epochs, batch_size=self.batch_size, verbose=0)
        self._last_window = values[-self.lookback :]
        return self

    def forecast(self, steps: int = 30) -> np.ndarray:
        if self._model is None:
            raise RuntimeError("Il modello deve essere addestrato (fit) prima della previsione.")

        window = self._last_window.copy()
        predictions = []
        for _ in range(steps):
            x = window[-self.lookback :].reshape(1, self.lookback, 1)
            pred = self._model.predict(x, verbose=0)[0][0]
            predictions.append(pred)
            window = np.append(window, pred)

        return self._unscale(np.array(predictions))
