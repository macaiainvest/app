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
"""Technical-analysis helpers: trend line, support/resistance, a buy/sell/hold
trade signal, and a 1-5 investment rating combining trend, momentum, RSI and
volatility. Used by the chart (visual overlay) and the forecast panel."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class TrendLine:
    values: np.ndarray
    slope: float


@dataclass
class SupportResistance:
    support: float
    resistance: float


@dataclass
class TrendChannel:
    """Sloped support/resistance trendlines (a rising/falling channel), not flat levels.

    In a trending market, support and resistance are lines connecting swing
    lows/highs, not horizontal levels (see Investopedia's "Trendlines" section
    of "Support and Resistance Basics": in an uptrend the trendline runs below
    price, in a downtrend above it, always sloped with the trend).
    """

    support_line: np.ndarray
    resistance_line: np.ndarray


@dataclass
class TradeSignal:
    action: str
    reason: str


def _find_swings(values: np.ndarray, swing_order: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (high_indices, high_values, low_indices, low_values) for local extrema."""
    n = len(values)
    high_idx, low_idx = [], []
    for i in range(swing_order, n - swing_order):
        segment = values[i - swing_order : i + swing_order + 1]
        if values[i] == segment.max():
            high_idx.append(i)
        if values[i] == segment.min():
            low_idx.append(i)
    return (
        np.array(high_idx, dtype=float),
        values[high_idx] if high_idx else np.array([]),
        np.array(low_idx, dtype=float),
        values[low_idx] if low_idx else np.array([]),
    )


def compute_trend_line(df: pd.DataFrame) -> TrendLine:
    """Fit a simple linear trend to the closing price series."""
    x = np.arange(len(df))
    y = df["close"].to_numpy()
    slope, intercept = np.polyfit(x, y, 1)
    return TrendLine(values=slope * x + intercept, slope=float(slope))


def compute_trend_channel(df: pd.DataFrame, swing_order: int = 5) -> TrendChannel:
    """Fit sloped support/resistance trendlines through swing lows/highs (a price channel).

    Unlike a single flat support/resistance level, this follows the prevailing
    trend across the whole chart: the resistance line is a linear regression
    through swing highs, the support line through swing lows, each projected
    over the full date range.
    """
    values = df["close"].to_numpy()
    n = len(values)
    x = np.arange(n, dtype=float)
    if n < swing_order * 2 + 3:
        flat = compute_support_resistance(df)
        return TrendChannel(support_line=np.full(n, flat.support), resistance_line=np.full(n, flat.resistance))

    high_idx, high_vals, low_idx, low_vals = _find_swings(values, swing_order)

    if len(high_idx) >= 2:
        r_slope, r_intercept = np.polyfit(high_idx, high_vals, 1)
        resistance_line = r_slope * x + r_intercept
    else:
        resistance_line = np.full(n, float(values.max()))

    if len(low_idx) >= 2:
        s_slope, s_intercept = np.polyfit(low_idx, low_vals, 1)
        support_line = s_slope * x + s_intercept
    else:
        support_line = np.full(n, float(values.min()))

    return TrendChannel(support_line=support_line, resistance_line=resistance_line)


def compute_moving_average(df: pd.DataFrame, window: int = 20) -> np.ndarray:
    """Simple moving average of the closing price, used as a mobile trend reference."""
    return df["close"].rolling(window=window, min_periods=1).mean().to_numpy()


def compute_rolling_trend(df: pd.DataFrame, window: int = 60) -> TrendLine:
    """A trend line that follows the local slope within a rolling window, instead of a
    single straight line fitted once across the whole history. At each point, only the
    last ``window`` bars are used to fit the local slope, so the line bends with the
    price action (e.g. flattens or reverses when the recent trend changes)."""
    close = df["close"].to_numpy()
    n = len(close)
    values = np.empty(n)
    last_slope = 0.0
    for i in range(n):
        start = max(0, i - window + 1)
        y = close[start : i + 1]
        if len(y) < 2:
            values[i] = y[-1]
            continue
        x = np.arange(len(y), dtype=float)
        slope, intercept = np.polyfit(x, y, 1)
        values[i] = slope * x[-1] + intercept
        last_slope = float(slope)
    return TrendLine(values=values, slope=last_slope)


def compute_rolling_channel(df: pd.DataFrame, window: int = 60) -> TrendChannel:
    """Rolling (mobile) support/resistance: the lowest/highest close within a sliding
    window, so the levels move forward with price instead of staying fixed for the
    whole chart history."""
    close = df["close"]
    support_line = close.rolling(window=window, min_periods=1).min().to_numpy()
    resistance_line = close.rolling(window=window, min_periods=1).max().to_numpy()
    return TrendChannel(support_line=support_line, resistance_line=resistance_line)


def compute_support_resistance(df: pd.DataFrame, lookback: int = 180, swing_order: int = 5) -> SupportResistance:
    """Derive support/resistance from clustered swing highs/lows (fractal pivots).

    Standard technical-analysis technique: find local price extrema (a bar is a
    swing high/low if it is the max/min within +/-``swing_order`` bars), then
    group nearby extrema (within ~1.5%) into price levels and weight each level
    by how many times it was "touched" — the more touches, the stronger the
    level (see Investopedia's "Support and Resistance Basics"). Only the most
    recent ``lookback`` bars are considered so levels stay relevant to current
    price action instead of being dragged toward multi-year highs/lows.
    """
    window = df["close"].tail(max(lookback, swing_order * 2 + 1)).reset_index(drop=True)
    n = len(window)
    if n < swing_order * 2 + 1:
        return SupportResistance(support=float(window.min()), resistance=float(window.max()))

    swing_highs, swing_lows = [], []
    values = window.to_numpy()
    for i in range(swing_order, n - swing_order):
        segment = values[i - swing_order : i + swing_order + 1]
        if values[i] == segment.max():
            swing_highs.append(values[i])
        if values[i] == segment.min():
            swing_lows.append(values[i])

    last_price = float(values[-1])
    tolerance = 0.015  # cluster levels within 1.5% of each other

    def _strongest_level(points: list[float], above: bool) -> float | None:
        candidates = [p for p in points if (p >= last_price if above else p <= last_price)] or points
        if not candidates:
            return None
        best_level, best_count = candidates[0], 0
        for level in candidates:
            count = sum(1 for p in candidates if abs(p - level) / level <= tolerance)
            if count > best_count:
                best_level, best_count = level, count
        return float(best_level)

    resistance = _strongest_level(swing_highs, above=True) or float(window.max())
    support = _strongest_level(swing_lows, above=False) or float(window.min())
    if support > resistance:
        support, resistance = resistance, support
    return SupportResistance(support=support, resistance=resistance)


def _rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    last = rsi.iloc[-1] if not rsi.empty else float("nan")
    return float(last) if pd.notna(last) else 50.0


def _recent_window(df: pd.DataFrame, forecast_days: int) -> pd.DataFrame:
    """Barre recenti su cui misurare trend e volatilita': circa 6 volte l'orizzonte,
    tra 60 e 250 barre. Una retta su 5 anni di storico dice poco su cosa fara' il
    titolo nei prossimi 10 giorni."""
    bars = int(np.clip(6 * max(int(forecast_days), 1), 60, 250))
    return df.tail(bars)


def generate_trade_signal(df: pd.DataFrame, lookback: int = 120) -> TradeSignal:
    """Combine trend direction, RSI and proximity to support/resistance into a buy/sell/hold signal."""
    trend = compute_trend_line(df.tail(lookback))
    sr = compute_support_resistance(df)
    close = df["close"]
    last_price = float(close.iloc[-1])
    rsi = _rsi(close)

    near_support = last_price <= sr.support * 1.02
    near_resistance = last_price >= sr.resistance * 0.98

    if rsi < 30 and (trend.slope >= 0 or near_support):
        return TradeSignal("COMPRA", f"RSI in ipervenduto ({rsi:.1f}), prezzo vicino al supporto ({sr.support:.2f}).")
    if rsi > 70 and (trend.slope <= 0 or near_resistance):
        return TradeSignal("VENDI", f"RSI in ipercomprato ({rsi:.1f}), prezzo vicino alla resistenza ({sr.resistance:.2f}).")
    if near_support and trend.slope >= 0:
        return TradeSignal("COMPRA", f"Prezzo vicino al supporto ({sr.support:.2f}) con trend rialzista.")
    if near_resistance and trend.slope <= 0:
        return TradeSignal("VENDI", f"Prezzo vicino alla resistenza ({sr.resistance:.2f}) con trend ribassista.")
    if trend.slope > 0:
        return TradeSignal("MANTIENI / ACCUMULA", f"Trend rialzista (RSI {rsi:.1f}), nessun estremo raggiunto.")
    if trend.slope < 0:
        return TradeSignal("MANTIENI / ATTENDI", f"Trend ribassista (RSI {rsi:.1f}), nessun estremo raggiunto.")
    return TradeSignal("MANTIENI", f"Nessun segnale direzionale chiaro (RSI {rsi:.1f}).")


def rate_investment(df: pd.DataFrame, forecast_days: int = 30) -> tuple[float, str]:
    """Return a 1.0-5.0 rating (5 = most favorable) combining trend, momentum, RSI and volatility.

    The rating keeps one decimal digit (rather than being rounded to an integer) so that
    otherwise-tied assets can still be sorted meaningfully.

    ``forecast_days`` sets the momentum look-back (capped to the available history) and the
    window over which trend and volatility are measured, so the rating reflects the chosen
    investment horizon instead of the whole multi-year history.
    """
    recent = _recent_window(df, forecast_days)
    trend = compute_trend_line(recent)
    close = df["close"]
    returns = recent["close"].pct_change().dropna()
    volatility = float(returns.std()) if not returns.empty else 0.0
    momentum_window = min(max(int(forecast_days), 1), len(close) - 1) if len(close) > 1 else 0
    momentum = float(close.pct_change(periods=momentum_window).iloc[-1]) if momentum_window > 0 else 0.0
    rsi = _rsi(close)

    score = 3.0
    recent_mean = float(recent["close"].mean())
    normalized_slope = trend.slope / recent_mean if recent_mean else 0.0
    score += float(np.clip(normalized_slope * 500, -1.5, 1.5))
    # Momentum letto in unita' di volatilita' dell'orizzonte: un +3% vale molto
    # su un titolo calmo e poco su uno che oscilla del 3% al giorno.
    horizon_vol = volatility * np.sqrt(max(momentum_window, 1)) or 1e-9
    score += float(np.clip(momentum / horizon_vol * 0.5, -1.0, 1.0))
    if rsi > 70:
        score -= 0.5
    elif rsi < 30:
        score += 0.3
    score -= float(np.clip(volatility * 20, 0, 1.0))

    rating = round(min(max(score, 1.0), 5.0), 1)
    trend_word = "rialzista" if trend.slope > 0 else "ribassista" if trend.slope < 0 else "laterale"
    explanation = (
        f"Trend: {trend_word}, momentum {momentum_window}gg: {momentum * 100:+.1f}%, "
        f"RSI: {rsi:.1f}, volatilità giornaliera: {volatility * 100:.2f}%."
    )
    return rating, explanation


def suggestion_for_rating(rating: float) -> str:
    """Map a 1.0-5.0 investment rating to a plain-language operational suggestion, e.g. '4.3 - COMPRA'."""
    band = int(round(min(max(rating, 1.0), 5.0)))
    label = {
        1: "VENDI DECISAMENTE",
        2: "VENDI",
        3: "MANTIENI",
        4: "COMPRA",
        5: "COMPRA DECISAMENTE",
    }.get(band, "MANTIENI")
    return f"{rating:.1f} - {label}"



def evaluate_forecast_recommendation(
    current_price: float, forecast_dates: pd.Series, forecast_prices: pd.Series, buy_threshold: float = 0.02
) -> str:
    """Turn a model's price forecast into an explicit buy/hold and best-sell-date recommendation.

    ``buy_threshold`` is the minimum expected gain (default 2%) over the
    forecast horizon required to recommend buying now.
    """
    prices = pd.Series(forecast_prices).reset_index(drop=True)
    dates = pd.Series(forecast_dates).reset_index(drop=True)
    if prices.empty or current_price <= 0:
        return "Previsione insufficiente per una raccomandazione operativa."

    best_idx = int(prices.idxmax())
    best_price = float(prices.iloc[best_idx])
    best_date = dates.iloc[best_idx]
    best_gain = (best_price - current_price) / current_price

    worst_idx = int(prices.idxmin())
    worst_price = float(prices.iloc[worst_idx])
    worst_loss = (worst_price - current_price) / current_price

    final_gain = (float(prices.iloc[-1]) - current_price) / current_price

    if best_gain >= buy_threshold:
        buy_line = (
            f"CONVIENE COMPRARE: la previsione indica un guadagno potenziale del {best_gain:+.1%} "
            f"(prezzo atteso {best_price:.2f} il {pd.Timestamp(best_date).date()})."
        )
        sell_line = f"Momento migliore per rivendere: intorno al {pd.Timestamp(best_date).date()} (picco previsto)."
    elif final_gain <= -buy_threshold or worst_loss <= -buy_threshold:
        buy_line = (
            f"NON CONVIENE COMPRARE ORA: la previsione indica un calo fino al {worst_loss:+.1%} "
            f"(prezzo atteso {worst_price:.2f} il {pd.Timestamp(dates.iloc[worst_idx]).date()})."
        )
        sell_line = "Se già in portafoglio, valutare la vendita prima del calo previsto."
    else:
        buy_line = f"ACQUISTO MARGINALE: variazione attesa contenuta ({final_gain:+.1%} a fine periodo)."
        sell_line = f"Nessun picco significativo: rivalutare vicino al {pd.Timestamp(dates.iloc[-1]).date()}."

    return f"{buy_line}\n{sell_line}"
