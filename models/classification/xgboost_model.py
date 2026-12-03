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
"""XGBoost classification model for simple buy/sell/hold trading decisions."""

from __future__ import annotations

import numpy as np
import pandas as pd
from xgboost import XGBClassifier

from utils.logger import get_logger

logger = get_logger(__name__)

LABELS = {0: "sell", 1: "hold", 2: "buy"}


class XGBoostModel:
    """Predicts a buy/hold/sell signal from engineered technical features.

    ``label_threshold=None`` (default) scales the buy/sell threshold to the
    asset's own volatility over the label horizon, so classes stay balanced
    on both calm and volatile assets (a fixed 2% threshold made almost every
    bar a "hold" on low-volatility series, degenerating the classifier).
    """

    def __init__(self, label_horizon: int = 5, label_threshold: float | None = None, **xgb_kwargs) -> None:
        params = {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1, "eval_metric": "mlogloss"}
        params.update(xgb_kwargs)
        self.model = XGBClassifier(**params)
        self.label_horizon = label_horizon
        self.label_threshold = label_threshold

    @staticmethod
    def build_features(df: pd.DataFrame) -> pd.DataFrame:
        """Compute technical indicators (returns, MA ratios, momentum, RSI, volatility)."""
        close = df["close"]
        returns = close.pct_change()
        out = pd.DataFrame(index=df.index)
        out["return_1d"] = returns
        out["ma_5"] = close.rolling(5).mean()
        out["ma_20"] = close.rolling(20).mean()
        out["volatility_10"] = returns.rolling(10).std()
        out["ma_ratio"] = out["ma_5"] / out["ma_20"] - 1.0
        out["momentum_5"] = close.pct_change(5)
        out["momentum_10"] = close.pct_change(10)
        out["momentum_20"] = close.pct_change(20)
        out["vol_ratio"] = out["volatility_10"] / returns.rolling(30).std()
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        out["rsi_14"] = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
        out["dist_ma20"] = close / out["ma_20"] - 1.0
        if "volume" in df.columns:
            vol = df["volume"].astype(float)
            out["volume_z"] = (vol - vol.rolling(20).mean()) / vol.rolling(20).std().replace(0, np.nan)
        return out.dropna()

    def _effective_threshold(self, df: pd.DataFrame, horizon: int) -> float:
        if self.label_threshold is not None:
            return self.label_threshold
        daily_vol = float(df["close"].pct_change().std() or 0.0)
        return max(0.75 * daily_vol * np.sqrt(horizon), 0.002)

    def build_labels(self, df: pd.DataFrame, horizon: int | None = None, threshold: float | None = None) -> pd.Series:
        """Label each row buy(2)/hold(1)/sell(0) based on the future return over `horizon` days."""
        horizon = self.label_horizon if horizon is None else horizon
        threshold = self._effective_threshold(df, horizon) if threshold is None else threshold
        future_return = df["close"].shift(-horizon) / df["close"] - 1
        labels = pd.cut(
            future_return,
            bins=[-np.inf, -threshold, threshold, np.inf],
            labels=[0, 1, 2],
        )
        return labels.astype("float")

    def fit(self, df: pd.DataFrame) -> "XGBoostModel":
        features = self.build_features(df)
        labels = self.build_labels(df).loc[features.index].dropna()
        features = features.loc[labels.index]
        y = labels.astype(int)
        # Class-balancing sample weights: rare buy/sell labels count more than
        # the dominant hold class, otherwise the model degenerates to "always hold".
        counts = y.value_counts()
        sample_weight = y.map(lambda c: len(y) / (len(counts) * counts[c])).to_numpy()
        # XGBoost expects contiguous class indices 0..k-1 even when a class is absent.
        self._classes = sorted(counts.index.tolist())
        y_encoded = y.map({label: idx for idx, label in enumerate(self._classes)})
        self.model.fit(features, y_encoded, sample_weight=sample_weight)
        return self

    def predict_signal(self, df: pd.DataFrame) -> str:
        """Predict a trading signal (buy/hold/sell) for the most recent data point."""
        features = self.build_features(df)
        if features.empty:
            raise ValueError("Dati insufficienti per calcolare le feature tecniche.")
        prediction = self.model.predict(features.iloc[[-1]])[0]
        classes = list(getattr(self, "_classes", [0, 1, 2]))
        return LABELS[classes[int(prediction)]]

    def predict_score(self, df: pd.DataFrame) -> float:
        """Directional score in [-1, 1]: P(buy) - P(sell) for the latest bar."""
        features = self.build_features(df)
        if features.empty:
            raise ValueError("Dati insufficienti per calcolare le feature tecniche.")
        proba = self.model.predict_proba(features.iloc[[-1]])[0]
        classes = list(getattr(self, "_classes", [0, 1, 2]))
        p_sell = float(proba[classes.index(0)]) if 0 in classes else 0.0
        p_buy = float(proba[classes.index(2)]) if 2 in classes else 0.0
        return float(np.clip(p_buy - p_sell, -1.0, 1.0))
