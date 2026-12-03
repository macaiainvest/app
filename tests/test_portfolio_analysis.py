"""Tests for standalone historical portfolio-risk analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from models.portfolio_analysis import PortfolioAnalysis, analyze_portfolio


@pytest.fixture
def prices_and_returns() -> tuple[dict[str, pd.Series], np.ndarray, np.ndarray]:
    asset_a_returns = np.array([0.10, -0.10, 0.05, -0.20, 0.10])
    asset_b_returns = np.array([-0.05, 0.05, 0.10, -0.10, 0.05])
    dates = pd.date_range("2025-01-01", periods=6, freq="D")
    prices = {
        "AAA": pd.Series(100 * np.r_[1.0, np.cumprod(1.0 + asset_a_returns)], index=dates),
        "BBB": pd.Series(80 * np.r_[1.0, np.cumprod(1.0 + asset_b_returns)], index=dates),
    }
    return prices, asset_a_returns, asset_b_returns


def test_analyze_portfolio_equal_weights_and_historical_metrics(
    prices_and_returns: tuple[dict[str, pd.Series], np.ndarray, np.ndarray],
) -> None:
    prices, asset_a, asset_b = prices_and_returns
    result = analyze_portfolio(prices, confidence=0.8)
    expected_returns = (asset_a + asset_b) / 2

    assert isinstance(result, PortfolioAnalysis)
    assert result.weights.to_dict() == {"AAA": 0.5, "BBB": 0.5}
    np.testing.assert_allclose(result.portfolio_returns, expected_returns)
    assert result.correlation.loc["AAA", "BBB"] == pytest.approx(np.corrcoef(asset_a, asset_b)[0, 1])
    assert result.annualized_volatility == pytest.approx(np.std(expected_returns, ddof=1) * np.sqrt(252))
    assert result.value_at_risk == pytest.approx(0.05)
    assert result.expected_shortfall == pytest.approx(0.15)
    assert result.max_drawdown == pytest.approx(-0.15)


def test_analyze_portfolio_normalizes_weights_and_accepts_close_dataframes(
    prices_and_returns: tuple[dict[str, pd.Series], np.ndarray, np.ndarray],
) -> None:
    prices, asset_a, asset_b = prices_and_returns
    dataframes = {
        symbol: series.to_frame(name="close")
        for symbol, series in prices.items()
    }
    result = analyze_portfolio(dataframes, weights={"AAA": 3, "BBB": 1})

    np.testing.assert_allclose(result.weights, [0.75, 0.25])
    np.testing.assert_allclose(result.portfolio_returns, asset_a * 0.75 + asset_b * 0.25)
    assert result.annualized_volatility == pytest.approx(
        np.std(result.portfolio_returns, ddof=1) * np.sqrt(252)
    )


def test_analyze_portfolio_accepts_wide_dataframe_and_aligns_dates() -> None:
    dates_a = pd.date_range("2025-01-01", periods=4)
    dates_b = pd.date_range("2025-01-02", periods=4)
    prices = pd.DataFrame(
        {
            "AAA": pd.Series([100.0, 110.0, 121.0, 133.1], index=dates_a),
            "BBB": pd.Series([50.0, 55.0, 60.5, 66.55], index=dates_b),
        }
    )

    result = analyze_portfolio(prices)

    assert len(result.asset_returns) == 2
    np.testing.assert_allclose(result.portfolio_returns, [0.1, 0.1])


@pytest.mark.parametrize(
    ("weights", "message"),
    [
        ({"AAA": 1.0}, "Missing weights"),
        ({"AAA": 1.0, "BBB": 1.0, "CCC": 1.0}, "unknown symbols"),
        ({"AAA": -1.0, "BBB": 2.0}, "non-negative"),
        ({"AAA": float("nan"), "BBB": 1.0}, "finite"),
        ({"AAA": 0.0, "BBB": 0.0}, "positive value"),
        ([("AAA", 1.0), ("AAA", 2.0), ("BBB", 1.0)], "Duplicate weight"),
    ],
)
def test_analyze_portfolio_rejects_invalid_weights(
    prices_and_returns: tuple[dict[str, pd.Series], np.ndarray, np.ndarray],
    weights: object,
    message: str,
) -> None:
    prices, _, _ = prices_and_returns
    with pytest.raises(ValueError, match=message):
        analyze_portfolio(prices, weights=weights)


def test_analyze_portfolio_rejects_invalid_symbols_and_prices() -> None:
    dates = pd.date_range("2025-01-01", periods=3)
    with pytest.raises(ValueError, match="non-empty strings"):
        analyze_portfolio({" ": pd.Series([1, 2, 3], index=dates)})
    with pytest.raises(ValueError, match="positive"):
        analyze_portfolio({"AAA": pd.Series([1.0, 0.0, 2.0], index=dates)})
    with pytest.raises(ValueError, match="duplicate asset symbols"):
        analyze_portfolio(pd.DataFrame([[1, 2], [2, 3], [3, 4]], columns=["AAA", "AAA"]))


def test_analyze_portfolio_rejects_insufficient_overlapping_prices() -> None:
    prices = {
        "AAA": pd.Series([10.0, 11.0], index=pd.date_range("2025-01-01", periods=2)),
        "BBB": pd.Series([20.0, 21.0], index=pd.date_range("2025-01-03", periods=2)),
    }
    with pytest.raises(ValueError, match="three overlapping"):
        analyze_portfolio(prices)


@pytest.mark.parametrize("confidence", [0.0, 1.0, float("nan"), -0.1])
def test_analyze_portfolio_rejects_invalid_confidence(
    prices_and_returns: tuple[dict[str, pd.Series], np.ndarray, np.ndarray],
    confidence: float,
) -> None:
    prices, _, _ = prices_and_returns
    with pytest.raises(ValueError, match="strictly between 0 and 1"):
        analyze_portfolio(prices, confidence=confidence)
