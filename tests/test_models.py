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
"""Unit tests for predictive models."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from models.classification.xgboost_model import XGBoostModel
from models.simulation.monte_carlo import MonteCarloSimulator
from models.time_series.arima_model import ArimaModel
from models.simulation.scenario_analysis import stress_scenario
from models.backtesting import walk_forward_backtest
from models.sentiment_analysis import analyze_headline_sentiment


@pytest.fixture
def sample_df() -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", periods=120, freq="D")
    rng = np.random.default_rng(42)
    prices = 100 + np.cumsum(rng.normal(0.1, 1.0, size=120))
    return pd.DataFrame(
        {
            "date": dates,
            "open": prices,
            "high": prices + 1,
            "low": prices - 1,
            "close": prices,
            "volume": rng.integers(1000, 5000, size=120),
        }
    )


def test_arima_forecast_shape(sample_df: pd.DataFrame) -> None:
    forecast_df = ArimaModel().predict_from_dataframe(sample_df, steps=10)
    assert len(forecast_df) == 10
    assert "forecast" in forecast_df.columns
    assert {"lower", "upper"}.issubset(forecast_df.columns)
    assert (forecast_df["lower"] <= forecast_df["forecast"]).all()
    assert (forecast_df["forecast"] <= forecast_df["upper"]).all()


def test_monte_carlo_risk_summary(sample_df: pd.DataFrame) -> None:
    summary = MonteCarloSimulator(num_simulations=100, num_days=30, seed=1).risk_summary(sample_df)
    assert "value_at_risk" in summary
    assert summary["min_final_price"] <= summary["mean_final_price"] <= summary["max_final_price"]


def test_monte_carlo_analysis(sample_df: pd.DataFrame) -> None:
    analysis = MonteCarloSimulator(num_simulations=100, num_days=30, seed=1).analysis(sample_df)
    assert analysis["paths"].shape == (30, 100)
    assert analysis["lower_path"].shape == (30,)
    assert 0.0 <= analysis["probability_gain"] <= 1.0
    assert analysis["probability_gain"] + analysis["probability_loss"] <= 1.000001


@pytest.mark.parametrize("name", ["Mercato normale", "Mercato rialzista", "Mercato ribassista", "Shock di mercato"])
def test_stress_scenarios(sample_df: pd.DataFrame, name: str) -> None:
    result = stress_scenario(sample_df, name=name, num_days=30, num_simulations=100, seed=7)
    assert result.paths.shape == (30, 100)
    assert result.lower_final_return <= result.mean_final_return <= result.upper_final_return
    assert -1.0 <= result.max_drawdown <= 0.0


def test_walk_forward_backtest(sample_df: pd.DataFrame) -> None:
    result = walk_forward_backtest(sample_df, horizon=5, step=5, warmup=50)
    assert result.decisions > 0
    assert 0.0 <= result.win_rate <= 1.0
    assert result.buy_decisions + result.sell_decisions <= result.decisions
    assert -1.0 <= result.max_drawdown <= 0.0
    assert np.isfinite(result.annualized_return)
    assert np.isfinite(result.benchmark_return)


def test_walk_forward_backtest_rejects_overlapping_returns(sample_df: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="rendimenti sovrapposti"):
        walk_forward_backtest(sample_df, horizon=10, step=5, warmup=50)
    with pytest.raises(ValueError, match="100%"):
        walk_forward_backtest(sample_df, horizon=5, step=5, warmup=50, transaction_cost_bps=10_000)


def test_walk_forward_backtest_transaction_cost_reduces_returns(
    sample_df: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    from types import SimpleNamespace

    monkeypatch.setattr(
        "models.backtesting.generate_trade_signal",
        lambda _window: SimpleNamespace(action="COMPRA", reason="test"),
    )
    no_cost = walk_forward_backtest(sample_df, horizon=5, step=5, warmup=50)
    with_cost = walk_forward_backtest(sample_df, horizon=5, step=5, warmup=50, transaction_cost_bps=10)

    assert with_cost.total_return < no_cost.total_return


def test_local_headline_sentiment_handles_positive_negative_and_negation() -> None:
    positive = analyze_headline_sentiment(["Azienda supera le stime e registra forte crescita"])
    negative = analyze_headline_sentiment(["Azienda registra perdite e crollo dei ricavi"])
    negated = analyze_headline_sentiment(["Risultati non positivi"])

    assert "positivo" in positive
    assert "negativo" in negative
    assert "negativo" in negated


def test_xgboost_build_features(sample_df: pd.DataFrame) -> None:
    features = XGBoostModel.build_features(sample_df)
    assert not features.empty
    assert {"return_1d", "ma_5", "ma_20", "volatility_10"}.issubset(features.columns)


def test_xgboost_predict_signal(sample_df: pd.DataFrame) -> None:
    model = XGBoostModel().fit(sample_df)
    signal = model.predict_signal(sample_df)
    assert signal in {"buy", "hold", "sell"}
