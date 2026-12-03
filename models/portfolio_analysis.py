# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Standalone historical portfolio-risk analytics."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import sqrt
from typing import TypeAlias

import numpy as np
import pandas as pd

PriceInput: TypeAlias = pd.Series | pd.DataFrame
PortfolioPrices: TypeAlias = Mapping[str, PriceInput] | pd.DataFrame


@dataclass(frozen=True)
class PortfolioAnalysis:
    """Historical return and risk metrics for a weighted portfolio.

    VaR and expected shortfall are expressed as return losses (so a loss is
    positive); max drawdown is a negative peak-to-trough return.
    """

    weights: pd.Series
    asset_returns: pd.DataFrame
    portfolio_returns: pd.Series
    correlation: pd.DataFrame
    annualized_volatility: float
    value_at_risk: float
    expected_shortfall: float
    max_drawdown: float
    confidence: float


def _extract_price_series(symbol: str, prices: PriceInput) -> pd.Series:
    if isinstance(prices, pd.Series):
        series = prices.copy()
    elif isinstance(prices, pd.DataFrame):
        close_columns = [column for column in prices.columns if str(column).lower() == "close"]
        if close_columns:
            if len(close_columns) > 1:
                raise ValueError(f"Prices for {symbol!r} contain duplicate close columns.")
            series = prices[close_columns[0]].copy()
        elif prices.shape[1] == 1:
            series = prices.iloc[:, 0].copy()
        else:
            raise ValueError(
                f"Prices for {symbol!r} must have a 'close' column or exactly one column."
            )
    else:
        raise TypeError(f"Prices for {symbol!r} must be a pandas Series or DataFrame.")

    if series.index.has_duplicates:
        raise ValueError(f"Prices for {symbol!r} contain duplicate dates.")
    try:
        series = pd.to_numeric(series, errors="raise").astype(float).sort_index()
    except (TypeError, ValueError) as error:
        raise ValueError(f"Prices for {symbol!r} must be numeric.") from error

    observed = series.dropna()
    if not np.isfinite(observed.to_numpy()).all():
        raise ValueError(f"Prices for {symbol!r} must be finite.")
    if (observed <= 0).any():
        raise ValueError(f"Prices for {symbol!r} must be positive.")
    return series.rename(symbol)


def _collect_prices(prices: PortfolioPrices) -> dict[str, pd.Series]:
    if isinstance(prices, pd.DataFrame):
        if prices.columns.has_duplicates:
            raise ValueError("Price data contains duplicate asset symbols.")
        if not len(prices.columns):
            raise ValueError("At least one asset symbol is required.")
        sources = {column: prices[column] for column in prices.columns}
    elif isinstance(prices, Mapping):
        sources = dict(prices)
    else:
        raise TypeError("Prices must be a symbol-to-price mapping or a wide DataFrame.")

    if not sources:
        raise ValueError("At least one asset symbol is required.")
    normalized_symbols: set[str] = set()
    normalized: dict[str, pd.Series] = {}
    for symbol, source in sources.items():
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("Asset symbols must be non-empty strings.")
        normalized_symbol = symbol.strip()
        if normalized_symbol in normalized_symbols:
            raise ValueError(f"Duplicate asset symbol: {normalized_symbol!r}.")
        normalized_symbols.add(normalized_symbol)
        normalized[normalized_symbol] = _extract_price_series(normalized_symbol, source)
    return normalized


def _normalize_weights(
    symbols: list[str],
    weights: Mapping[str, float] | Sequence[tuple[str, float]] | None,
) -> pd.Series:
    if weights is None:
        return pd.Series(1.0 / len(symbols), index=symbols, dtype=float, name="weight")
    if isinstance(weights, Mapping):
        supplied_weights = dict(weights)
    elif isinstance(weights, Sequence) and not isinstance(weights, (str, bytes)):
        supplied_weights: dict[str, float] = {}
        for item in weights:
            if not isinstance(item, Sequence) or len(item) != 2:
                raise ValueError("Weights must contain symbol and value pairs.")
            symbol, value = item
            if not isinstance(symbol, str) or not symbol.strip():
                raise ValueError("Weight symbols must be non-empty strings.")
            if symbol in supplied_weights:
                raise ValueError(f"Duplicate weight for symbol: {symbol!r}.")
            supplied_weights[symbol] = value
    else:
        raise TypeError("Weights must map asset symbols to numbers or be symbol/value pairs.")

    normalized_weights: dict[str, float] = {}
    for symbol, value in supplied_weights.items():
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("Weight symbols must be non-empty strings.")
        canonical_symbol = symbol.strip()
        if canonical_symbol in normalized_weights:
            raise ValueError(f"Duplicate weight for symbol: {canonical_symbol!r}.")
        normalized_weights[canonical_symbol] = value
    supplied_weights = normalized_weights

    missing = set(symbols) - set(supplied_weights)
    extra = set(supplied_weights) - set(symbols)
    if missing:
        raise ValueError(f"Missing weights for symbols: {sorted(missing)!r}.")
    if extra:
        raise ValueError(f"Weights provided for unknown symbols: {sorted(extra)!r}.")

    try:
        values = pd.Series(
            {symbol: float(supplied_weights[symbol]) for symbol in symbols}, dtype=float
        )
    except (TypeError, ValueError) as error:
        raise ValueError("Weights must be finite numbers.") from error
    if not np.isfinite(values.to_numpy()).all():
        raise ValueError("Weights must be finite numbers.")
    if (values < 0).any():
        raise ValueError("Weights must be non-negative.")
    total = float(values.sum())
    if total <= 0:
        raise ValueError("Weights must sum to a positive value.")
    values = values / total
    values.name = "weight"
    return values


def analyze_portfolio(
    price_history: PortfolioPrices,
    weights: Mapping[str, float] | Sequence[tuple[str, float]] | None = None,
    confidence: float = 0.95,
) -> PortfolioAnalysis:
    """Calculate weighted historical returns and risk from asset price history.

    ``price_history`` may be a mapping of symbols to price Series or DataFrames (using
    a ``close`` column, or a single price column), or a wide DataFrame with one
    symbol per column. Histories are aligned on their shared dates before
    returns are calculated. Supplied non-negative weights are normalized to
    sum to one; omitted weights default to equal weighting.

    Historical VaR is the negative ``(1 - confidence)`` return quantile, and
    expected shortfall is the negative mean return at or below that quantile.
    """
    try:
        confidence = float(confidence)
    except (TypeError, ValueError) as error:
        raise ValueError("Confidence must be a number strictly between 0 and 1.") from error
    if not np.isfinite(confidence) or not 0 < confidence < 1:
        raise ValueError("Confidence must be a number strictly between 0 and 1.")
    asset_prices = _collect_prices(price_history)
    symbols = list(asset_prices)
    portfolio_weights = _normalize_weights(symbols, weights)
    aligned_prices = pd.concat(asset_prices, axis=1, join="inner").dropna(how="any")
    if len(aligned_prices) < 3:
        raise ValueError("At least three overlapping positive price observations are required.")

    asset_returns = aligned_prices.pct_change(fill_method=None).iloc[1:]
    if len(asset_returns) < 2:
        raise ValueError("At least two overlapping return observations are required.")
    portfolio_returns = asset_returns.mul(portfolio_weights, axis="columns").sum(axis=1)
    portfolio_returns.name = "portfolio_return"
    correlation = asset_returns.corr()
    annualized_volatility = float(portfolio_returns.std(ddof=1) * sqrt(252))

    lower_quantile = float(portfolio_returns.quantile(1.0 - confidence, interpolation="linear"))
    tail_returns = portfolio_returns[portfolio_returns <= lower_quantile]
    return PortfolioAnalysis(
        weights=portfolio_weights,
        asset_returns=asset_returns,
        portfolio_returns=portfolio_returns,
        correlation=correlation,
        annualized_volatility=annualized_volatility,
        value_at_risk=-lower_quantile,
        expected_shortfall=-float(tail_returns.mean()),
        max_drawdown=float((1.0 + portfolio_returns).cumprod().div(
            (1.0 + portfolio_returns).cumprod().cummax()
        ).sub(1.0).min()),
        confidence=confidence,
    )
