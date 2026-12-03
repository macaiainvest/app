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
"""Investment holding-duration estimator.

Combines Mistral AI news analysis, statistical forecasting (ARIMA) and
heuristic rules on volatility/trend to suggest an optimal holding period.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from api.mistral_client import MistralClient
from models.calibration import calibrate_arima, window_for_horizon
from models.time_series.arima_model import ArimaModel
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DurationEstimate:
    period: str
    explanation: str


def _volatility(df: pd.DataFrame, column: str = "close") -> float:
    return float(df[column].pct_change().std())


def _trend(df: pd.DataFrame, forecast: pd.DataFrame) -> float:
    """Return relative price change (%) between last known price and forecast end."""
    last_price = df["close"].iloc[-1]
    forecast_end = forecast["forecast"].iloc[-1]
    return float((forecast_end - last_price) / last_price * 100)


def _calibration_horizon(horizon: str) -> str:
    """Map the user-facing horizon label to a calibration window (3/9/18+ months)."""
    normalized = horizon.lower()
    if "breve" in normalized or "short" in normalized:
        return "short"
    if "medio" in normalized or "medium" in normalized:
        return "medium"
    return "long"


def estimate_investment_duration(
    symbol: str,
    horizon: str,
    risk_tolerance: str,
    historical_df: pd.DataFrame,
    mistral_client: MistralClient | None = None,
) -> DurationEstimate:
    """Estimate an optimal investment holding period using news, forecasting and heuristics."""
    volatility = _volatility(historical_df)

    calib_horizon = _calibration_horizon(horizon)
    window_df = window_for_horizon(historical_df, calib_horizon)
    calibration = calibrate_arima(window_df, calib_horizon)
    order = calibration.params.get("order", (5, 1, 0))

    try:
        arima = ArimaModel(order=order)
        forecast = arima.predict_from_dataframe(historical_df, steps=30)
        trend_pct = _trend(historical_df, forecast)
    except Exception as exc:  # noqa: BLE001 - forecasting failures shouldn't break the estimate
        logger.warning("Forecast unavailable for duration estimate: %s", exc)
        trend_pct = 0.0

    # Heuristic rules
    if volatility > 0.03:
        period = "1-3 mesi"
        reason = "alta volatilità recente"
    elif trend_pct > 5:
        period = "6-12 mesi"
        reason = "trend previsto positivo e marcato"
    elif trend_pct > 0:
        period = "3-6 mesi"
        reason = "trend previsto lievemente positivo"
    else:
        period = "attendi / breve termine"
        reason = "trend previsto neutro o negativo"

    if risk_tolerance.lower() in ("bassa", "low") and period not in ("1-3 mesi", "attendi / breve termine"):
        period = "1-3 mesi"
        reason += "; ridotto per bassa tolleranza al rischio"
    elif risk_tolerance.lower() in ("alta", "high") and period == "3-6 mesi":
        period = "6-12 mesi"
        reason += "; esteso per alta tolleranza al rischio"

    explanation = (
        f"Volatilità stimata: {volatility:.2%}. Trend a 30gg previsto: {trend_pct:.2f}%. "
        f"Motivazione euristica: {reason}. "
        f"[ARIMA{order} tarato su finestra {calib_horizon} termine, {calibration.window_rows} osservazioni]"
    )

    client = mistral_client or MistralClient()
    try:
        ai_opinion = client.estimate_investment_duration(symbol, horizon, risk_tolerance)
        explanation += f"\n\nAnalisi Mistral AI:\n{ai_opinion}"
    except Exception as exc:  # noqa: BLE001 - AI is best-effort, never blocks the heuristic result
        logger.warning("Mistral duration estimate unavailable: %s", exc)
        explanation += "\n\n(Analisi Mistral AI non disponibile al momento.)"

    return DurationEstimate(period=period, explanation=explanation)
