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
"""Auto-calibration of model hyperparameters from historical data.

Every predictive model exposes tunable parameters (ARIMA order, LSTM
lookback/units, GARCH p/q, XGBoost tree depth/estimators, Monte Carlo
simulation size...). Instead of hard-coding them, this module tunes them
against the asset's own historical data, using three analysis windows:

- ``short``  ~ 3 months  (fast-moving parameters, reacts to recent swings)
- ``medium`` ~ 9 months  (balances recent trend and seasonality)
- ``long``   ~ 18 months or more (captures long cycles, smoother parameters)

The forecast horizon requested by the user selects which window is used to
tune the parameters: short forecasts are calibrated on the short window,
long forecasts on the long window, and so on.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)

HORIZON_WINDOWS_DAYS: dict[str, int] = {
    "short": 90,    # ~3 months
    "medium": 270,  # ~9 months
    "long": 540,    # ~18 months
}

# Minimum rows required before falling back to using the whole dataset.
_MIN_WINDOW_ROWS = 40

# Maximum acceptable normalized RMSE (RMSE / mean price) before a calibrator
# widens its search grid to try to find a better-fitting set of parameters.
_MAX_ACCEPTABLE_NORM_RMSE = 0.06
# Minimum acceptable classification accuracy before widening XGBoost's grid.
_MIN_ACCEPTABLE_ACCURACY = 0.55


def _normalized_rmse(rmse: float, reference: pd.Series | np.ndarray) -> float:
    """RMSE scaled by the mean price level, so it's comparable across assets."""
    mean_level = float(np.mean(np.abs(np.asarray(reference))))
    if mean_level <= 0:
        return float("inf")
    return rmse / mean_level


@dataclass
class CalibrationResult:
    horizon: str
    window_days: int
    window_rows: int
    params: dict[str, Any] = field(default_factory=dict)
    score: float | None = None
    notes: str = ""
    # Oggetto gia' calcolato durante la taratura (es. FusionReport) riutilizzabile
    # dalla UI per non ripetere un backtest costoso; escluso da repr/confronti.
    artifact: Any = field(default=None, repr=False, compare=False)


def horizon_for_period(period_days: int) -> str:
    """Map a requested forecast period (in days) to a calibration horizon."""
    if period_days <= HORIZON_WINDOWS_DAYS["short"]:
        return "short"
    if period_days <= HORIZON_WINDOWS_DAYS["medium"]:
        return "medium"
    return "long"


def window_for_horizon(df: pd.DataFrame, horizon: str, min_rows: int = _MIN_WINDOW_ROWS) -> pd.DataFrame:
    """Slice the tail of `df` covering the requested horizon's calendar window.

    Falls back to a wider slice (or the full dataframe) when the calendar
    window holds fewer than ``min_rows`` observations: feature engineering and
    walk-forward backtests need a burn-in that short windows cannot provide.
    """
    days = HORIZON_WINDOWS_DAYS[horizon]
    if "date" in df.columns and len(df) > 0:
        cutoff = pd.to_datetime(df["date"]).max() - pd.Timedelta(days=days)
        windowed = df[pd.to_datetime(df["date"]) >= cutoff]
    else:
        windowed = df.tail(days)
    if len(windowed) < min_rows:
        windowed = df.tail(max(min_rows, len(windowed)))
    return windowed.reset_index(drop=True)


def _rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(actual) - np.asarray(predicted)) ** 2)))


def _walk_forward_rmse(df: pd.DataFrame, predict_fn, test_size: int, folds: int = 3) -> float | None:
    """Average RMSE over up to `folds` sequential holdouts (more robust than a
    single 'unlucky' final window, which dominated the old score)."""
    scores = []
    n = len(df)
    for k in range(folds):
        end = n - k * test_size
        start = end - test_size
        if start <= _MIN_WINDOW_ROWS // 2:
            break
        train, test = df.iloc[:start], df.iloc[start:end]
        try:
            predicted = predict_fn(train, len(test))
            scores.append(_rmse(test["close"].to_numpy(), np.asarray(predicted)))
        except Exception as exc:  # noqa: BLE001 - skip unstable fold
            logger.debug("Walk-forward fold discarded: %s", exc)
    return float(np.mean(scores)) if scores else None


def _train_test_split(df: pd.DataFrame, test_fraction: float = 0.15, min_test: int = 5, max_test: int = 30, period_days: int | None = None):
    if period_days is not None:
        # The holdout must be exactly the horizon the user asked for: the old
        # `min(period, 15% of window)` rule made 10gg and 30gg share the same
        # 9-row holdout (identical scores in logs/calibration_report.csv).
        test_size = max(min_test, int(period_days))
    else:
        test_size = max(min_test, min(max_test, int(len(df) * test_fraction)))
    test_size = min(test_size, len(df) - _MIN_WINDOW_ROWS // 2)
    if test_size < 2:
        return None, None
    return df.iloc[:-test_size], df.iloc[-test_size:]


def calibrate_arima(window_df: pd.DataFrame, horizon: str, period_days: int | None = None) -> CalibrationResult:
    """Grid-search ARIMA(p, d, q) orders, backtested via RMSE.

    If the best candidate from the base grid still misses the accuracy
    target (normalized RMSE), the search is widened with extra orders
    (higher p/q and d=2 for series with residual trend) before giving up.
    """
    from statsmodels.tsa.arima.model import ARIMA

    train, test = _train_test_split(window_df, period_days=period_days)
    base_candidates = [(0, 1, 0), (1, 1, 0), (2, 1, 0), (3, 1, 0), (5, 1, 0), (2, 1, 1), (1, 1, 1), (0, 1, 1)]
    extra_candidates = [(4, 1, 1), (6, 1, 0), (3, 1, 2), (2, 2, 1), (4, 2, 0), (7, 1, 0), (1, 2, 1), (2, 1, 2)]
    if train is None or test is None or train["close"].nunique() < 3:
        default = (5, 1, 0) if horizon != "short" else (2, 1, 0)
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {"order": default}, notes="dati insufficienti per il backtest, uso valori di default")

    test_size = len(test)

    def _search(candidates, best_order, best_rmse):
        for order in candidates:
            def _predict(train_df, steps, order=order):
                fitted = ARIMA(train_df["close"].astype(float), order=order).fit()
                return fitted.forecast(steps=steps).to_numpy()

            rmse = _walk_forward_rmse(window_df, _predict, test_size)
            if rmse is not None and rmse < best_rmse:
                best_rmse, best_order = rmse, order
        return best_order, best_rmse

    best_order, best_rmse = _search(base_candidates, None, float("inf"))
    notes = ""
    if best_order is None or _normalized_rmse(best_rmse, test["close"]) > _MAX_ACCEPTABLE_NORM_RMSE:
        best_order, best_rmse = _search(extra_candidates, best_order, best_rmse)
        notes = "griglia estesa: scarto residuo eccessivo con i parametri di base"

    if best_order is None:
        best_order = (5, 1, 0)
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {"order": best_order}, best_rmse if best_rmse != float("inf") else None, notes)


def calibrate_garch(window_df: pd.DataFrame, horizon: str) -> CalibrationResult:
    """Grid-search GARCH(p, q) orders and error distribution minimizing AIC.

    Besides the classic (p, q) orders, the innovation distribution is also
    tuned (normal vs Student-t) since fat-tailed return series are common
    in equities and a poor distribution choice biases volatility forecasts.
    """
    from arch import arch_model

    returns = 100 * window_df["close"].pct_change().dropna()
    candidates = [(1, 1), (1, 2), (2, 1), (2, 2), (3, 1), (1, 3), (3, 3)]
    distributions = ["normal", "t"]
    if len(returns) < _MIN_WINDOW_ROWS:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {"p": 1, "q": 1, "dist": "normal"}, notes="dati insufficienti, uso GARCH(1,1) di default")

    best_pq, best_dist, best_aic = None, "normal", float("inf")
    for p, q in candidates:
        for dist in distributions:
            try:
                fitted = arch_model(returns, vol="Garch", p=p, q=q, dist=dist).fit(disp="off")
                if fitted.aic < best_aic:
                    best_aic, best_pq, best_dist = fitted.aic, (p, q), dist
            except Exception as exc:  # noqa: BLE001 - skip unstable candidate orders
                logger.debug("GARCH candidate (%s,%s,%s) discarded: %s", p, q, dist, exc)

    if best_pq is None:
        best_pq = (1, 1)
    params = {"p": best_pq[0], "q": best_pq[1], "dist": best_dist}
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), params, best_aic if best_aic != float("inf") else None)


def calibrate_lstm(window_df: pd.DataFrame, horizon: str, period_days: int | None = None) -> CalibrationResult:
    """Scale LSTM lookback/units/epochs to the amount of history available, then
    backtest the horizon's preset against a couple of alternatives (deeper
    network, longer training) and keep whichever minimizes normalized RMSE.
    """
    rows = len(window_df)
    presets = {
        "short": {"lookback": 10, "units": 32, "epochs": 15, "batch_size": 8},
        "medium": {"lookback": 20, "units": 50, "epochs": 20, "batch_size": 16},
        "long": {"lookback": 40, "units": 64, "epochs": 25, "batch_size": 32},
    }
    base_params = dict(presets[horizon])
    max_lookback = max(5, (rows // 3))
    base_params["lookback"] = min(base_params["lookback"], max_lookback)

    from models.time_series.lstm_model import tensorflow_available

    if not tensorflow_available():
        return CalibrationResult(
            horizon, HORIZON_WINDOWS_DAYS[horizon], rows, base_params,
            notes="tensorflow non disponibile: LSTM disabilitato, uso preset di default",
        )

    train, test = _train_test_split(window_df, period_days=period_days)
    if train is None or test is None or len(train) < base_params["lookback"] + 10:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], rows, base_params, notes="dati insufficienti per il backtest, uso preset di default")

    alt_params = dict(base_params)
    alt_params["units"] = min(base_params["units"] * 2, 128)
    alt_params["epochs"] = min(base_params["epochs"] + 15, 60)

    def _score(params: dict) -> float | None:
        try:
            from models.time_series.lstm_model import LSTMModel

            model = LSTMModel(**params).fit(train["close"].astype(float))
            forecast = model.forecast(steps=len(test))
            return _rmse(test["close"].to_numpy(), np.asarray(forecast))
        except Exception as exc:  # noqa: BLE001 - skip unstable candidate
            logger.debug("LSTM candidate %s discarded: %s", params, exc)
            return None

    best_params, best_rmse, notes = base_params, _score(base_params), ""
    if best_rmse is None or _normalized_rmse(best_rmse, test["close"]) > _MAX_ACCEPTABLE_NORM_RMSE:
        alt_rmse = _score(alt_params)
        if alt_rmse is not None and (best_rmse is None or alt_rmse < best_rmse):
            best_params, best_rmse = alt_params, alt_rmse
            notes = "rete ampliata: scarto residuo eccessivo con il preset di base"

    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], rows, best_params, best_rmse, notes)


def calibrate_monte_carlo(window_df: pd.DataFrame, horizon: str, period_days: int) -> CalibrationResult:
    """Scale Monte Carlo simulation count with the horizon (more paths for longer/noisier windows)."""
    presets = {"short": 2000, "medium": 3000, "long": 5000}
    params = {"num_simulations": presets[horizon], "num_days": max(1, period_days)}
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), params)


def calibrate_nash(window_df: pd.DataFrame, horizon: str, period_days: int) -> CalibrationResult:
    """Derive buy/sell payoffs (expected gain/loss) for the Nash game from a Monte Carlo
    simulation run on the asset's own historical returns for the requested horizon.
    """
    from models.simulation.monte_carlo import MonteCarloSimulator

    mc_calibration = calibrate_monte_carlo(window_df, horizon, period_days)
    num_simulations = mc_calibration.params["num_simulations"]
    num_days = mc_calibration.params["num_days"]

    if len(window_df) < _MIN_WINDOW_ROWS:
        default = {"expected_gain": 0.05, "expected_loss": 0.05}
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), default, notes="dati insufficienti, uso payoff di default (5%/5%)")

    simulator = MonteCarloSimulator(num_simulations=num_simulations, num_days=num_days, seed=42)
    paths = simulator.simulate(window_df)
    last_price = float(window_df["close"].iloc[-1])
    returns = paths[-1] / last_price - 1

    gains = returns[returns > 0]
    losses = returns[returns < 0]
    expected_gain = float(gains.mean()) if len(gains) else 0.01
    expected_loss = float(abs(losses.mean())) if len(losses) else 0.01

    params = {"expected_gain": round(expected_gain, 4), "expected_loss": round(expected_loss, 4)}
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), params, notes=f"tarato su {num_simulations} simulazioni Monte Carlo a {num_days} giorni")


def calibrate_xgboost(window_df: pd.DataFrame, horizon: str) -> CalibrationResult:
    """Grid-search XGBoost hyperparameters and label horizon, validated walk-forward.

    The buy/sell label threshold is scaled to the asset's own volatility (see
    ``XGBoostModel``) and accuracy is averaged over multiple sequential folds
    instead of a single 80/20 split, so the score is not hostage to one
    particular market phase.
    """
    from xgboost import XGBClassifier

    from models.classification.xgboost_model import XGBoostModel

    label_horizons = {"short": 3, "medium": 5, "long": 10}
    label_horizon = label_horizons[horizon]

    helper = XGBoostModel(label_horizon=label_horizon)
    features = helper.build_features(window_df)
    labels = helper.build_labels(window_df).loc[features.index].dropna()
    features = features.loc[labels.index]

    if len(features) < _MIN_WINDOW_ROWS:
        default = {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1, "label_horizon": label_horizon}
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), default, notes="dati insufficienti, uso parametri di default")

    y_all = labels.astype(int)
    encoding = {label: idx for idx, label in enumerate(sorted(y_all.unique()))}
    y_encoded = y_all.map(encoding)

    def _walk_forward_accuracy(candidate: dict) -> float | None:
        """Average accuracy over up to 3 sequential validation folds."""
        n = len(features)
        fold = max(10, n // 8)
        scores = []
        for end in range(n - fold, n - 4 * fold, -fold):
            if end <= _MIN_WINDOW_ROWS // 2:
                break
            x_train, x_test = features.iloc[:end], features.iloc[end : end + fold]
            y_train, y_test = y_encoded.iloc[:end], y_encoded.iloc[end : end + fold]
            if y_train.nunique() < 2 or len(x_test) == 0:
                continue
            try:
                counts = y_train.value_counts()
                weight = y_train.map(lambda c: len(y_train) / (len(counts) * counts[c])).to_numpy()
                model = XGBClassifier(eval_metric="mlogloss", **candidate)
                model.fit(x_train, y_train, sample_weight=weight)
                scores.append(float((model.predict(x_test) == y_test.to_numpy()).mean()))
            except Exception as exc:  # noqa: BLE001 - skip unstable candidate
                logger.debug("XGBoost candidate %s discarded: %s", candidate, exc)
                return None
        return float(np.mean(scores)) if scores else None

    base_candidates = [
        {"n_estimators": 60, "max_depth": 3, "learning_rate": 0.1},
        {"n_estimators": 100, "max_depth": 4, "learning_rate": 0.1},
        {"n_estimators": 150, "max_depth": 5, "learning_rate": 0.05},
    ]
    extra_candidates = [
        {"n_estimators": 200, "max_depth": 6, "learning_rate": 0.03, "subsample": 0.8, "colsample_bytree": 0.8},
        {"n_estimators": 300, "max_depth": 4, "learning_rate": 0.02, "subsample": 0.9, "colsample_bytree": 0.9},
        {"n_estimators": 120, "max_depth": 3, "learning_rate": 0.08, "reg_lambda": 2.0},
        {"n_estimators": 80, "max_depth": 2, "learning_rate": 0.1, "min_child_weight": 5},
        {"n_estimators": 250, "max_depth": 3, "learning_rate": 0.05, "subsample": 0.7, "reg_alpha": 1.0},
    ]

    def _search(candidates, best_params, best_accuracy):
        for candidate in candidates:
            accuracy = _walk_forward_accuracy(candidate)
            if accuracy is not None and accuracy > best_accuracy:
                best_accuracy, best_params = accuracy, candidate
        return best_params, best_accuracy

    best_params, best_accuracy = _search(base_candidates, None, -1.0)
    notes = ""
    if best_params is None or best_accuracy < _MIN_ACCEPTABLE_ACCURACY:
        best_params, best_accuracy = _search(extra_candidates, best_params, best_accuracy)
        notes = "griglia estesa: accuratezza insufficiente con i parametri di base"

    if best_params is None:
        best_params = base_candidates[1]
    best_params = dict(best_params)
    best_params["label_horizon"] = label_horizon
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), best_params, best_accuracy if best_accuracy >= 0 else None, notes)


def calibrate_ensemble(window_df: pd.DataFrame, horizon: str, period_days: int | None = None) -> CalibrationResult:
    """Backtest the performance-weighted ensemble (ARIMA+Prophet+LSTM+Drift) and
    report its combined RMSE alongside the resulting per-model weights.
    """
    from models.time_series.ensemble_model import EnsembleForecastModel

    arima_calib = calibrate_arima(window_df, horizon, period_days)
    lstm_calib = calibrate_lstm(window_df, horizon, period_days)
    # Same holdout as the single models, so the RMSE values are comparable.
    train, test = _train_test_split(window_df, period_days=period_days)
    if train is None or test is None or len(train) < _MIN_WINDOW_ROWS:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {}, notes="dati insufficienti per l'ensemble")

    try:
        ensemble = EnsembleForecastModel(
            arima_order=arima_calib.params.get("order", (2, 1, 0)),
            lstm_params={k: v for k, v in lstm_calib.params.items() if k != "notes"},
        ).fit(train)
        result = ensemble.forecast(steps=len(test))
        rmse = _rmse(test["close"].to_numpy(), result.forecast["forecast"].to_numpy())
        params = {"weights": result.weights, "arima_order": arima_calib.params.get("order"), "lstm_params": lstm_calib.params}
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), params, rmse, result.notes)
    except Exception as exc:  # noqa: BLE001 - ensemble calibration must never block forecasting
        logger.warning("Calibrazione ensemble fallita (%s): %s", horizon, exc)
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {}, notes=f"taratura ensemble non riuscita: {exc}")


def calibrate_drift(window_df: pd.DataFrame, horizon: str, period_days: int | None = None) -> CalibrationResult:
    """Grid-search the drift/volatility model's half-life, backtested via RMSE."""
    from models.time_series.drift_volatility_model import DriftVolatilityModel

    train, test = _train_test_split(window_df, period_days=period_days)
    candidates = [5, 10, 20, 40, 60, 90, 120]
    if train is None or test is None:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {"halflife": 20, "z_score": 1.645}, notes="dati insufficienti, uso half-life di default")

    test_size = len(test)
    best_halflife, best_rmse = None, float("inf")
    for halflife in candidates:
        def _predict(train_df, steps, halflife=halflife):
            model = DriftVolatilityModel(halflife=halflife).fit(train_df["close"])
            return model.forecast(steps=steps)["forecast"].to_numpy()

        rmse = _walk_forward_rmse(window_df, _predict, test_size)
        if rmse is not None and rmse < best_rmse:
            best_rmse, best_halflife = rmse, halflife

    if best_halflife is None:
        best_halflife = 20
    return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {"halflife": best_halflife, "z_score": 1.645}, best_rmse if best_rmse != float("inf") else None)


def calibrate_macaia(window_df: pd.DataFrame, horizon: str, period_days: int) -> CalibrationResult:
    """Backtest Macaia Fusion walk-forward and report its measured reliability (0-1)
    together with the per-component weights it learned on this asset."""
    from models.meta_model import MacaiaFusionModel

    if len(window_df) < _MIN_WINDOW_ROWS:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {}, notes="dati insufficienti per Macaia Fusion")
    # The fusion components use the parameters tuned on this very asset/horizon
    # instead of library defaults (halflife=20, ARIMA(1,1,0)).
    drift_calib = calibrate_drift(window_df, horizon, period_days)
    arima_calib = calibrate_arima(window_df, horizon, period_days)
    fusion = MacaiaFusionModel(
        horizon_days=min(max(period_days, 1), 30),
        drift_halflife=drift_calib.params.get("halflife", 20),
        arima_order=arima_calib.params.get("order", (1, 1, 0)),
    )
    report = fusion.analyze(window_df)
    params = {
        "weights": {k: round(v, 3) for k, v in report.weights.items()},
        "horizon_days": report.horizon_days,
        "drift_halflife": fusion.drift_halflife,
        "arima_order": fusion.arima_order,
        "decision_threshold": report.threshold,
    }
    return CalibrationResult(
        horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), params, report.reliability, report.notes, artifact=report
    )


_CALIBRATORS: dict[str, Callable[..., CalibrationResult]] = {
    "ARIMA": lambda window_df, horizon, period_days: calibrate_arima(window_df, horizon, period_days),
    "GARCH": lambda window_df, horizon, period_days: calibrate_garch(window_df, horizon),
    "LSTM": lambda window_df, horizon, period_days: calibrate_lstm(window_df, horizon, period_days),
    "XGBoost": lambda window_df, horizon, period_days: calibrate_xgboost(window_df, horizon),
    "Monte Carlo": lambda window_df, horizon, period_days: calibrate_monte_carlo(window_df, horizon, period_days),
    "Nash": lambda window_df, horizon, period_days: calibrate_nash(window_df, horizon, period_days),
    "Ensemble": lambda window_df, horizon, period_days: calibrate_ensemble(window_df, horizon, period_days),
    "Drift": lambda window_df, horizon, period_days: calibrate_drift(window_df, horizon, period_days),
    "Macaia": lambda window_df, horizon, period_days: calibrate_macaia(window_df, horizon, period_days),
}


# Feature burn-in (rolling windows, RSI) and walk-forward anchors need more
# history than the plain time-series calibrators.
_MODEL_MIN_WINDOW_ROWS: dict[str, int] = {"XGBoost": 200, "Macaia": 220}


def calibrate_for_period(df: pd.DataFrame, period_days: int, model_name: str) -> CalibrationResult:
    """Tune `model_name`'s hyperparameters using the historical window matching `period_days`.

    - period_days <= 90  -> calibrated on the last ~3 months of history.
    - period_days <= 270 -> calibrated on the last ~9 months of history.
    - period_days > 270  -> calibrated on the last ~18 months (or the full history if shorter).
    """
    horizon = horizon_for_period(period_days)
    min_rows = _MODEL_MIN_WINDOW_ROWS.get(model_name, _MIN_WINDOW_ROWS)
    # A 3-fold walk-forward on a `period_days` holdout needs 3*period rows of
    # test data plus a training burn-in; the fixed 90-day window (~62 rows) was
    # too short for anything above ~10 days.
    min_rows = max(min_rows, _MIN_WINDOW_ROWS + 3 * int(period_days))
    if model_name == "Macaia":
        from models.meta_model import MacaiaFusionModel, _MIN_HISTORY

        # Non-overlapping backtest windows: anchors spaced at least one horizon apart.
        min_rows = max(min_rows, _MIN_HISTORY + 2 * MacaiaFusionModel.DEFAULT_ANCHORS * min(int(period_days), 30))
    window_df = window_for_horizon(df, horizon, min_rows=min_rows)
    calibrator = _CALIBRATORS.get(model_name)
    if calibrator is None:
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {}, notes="nessuna taratura disponibile per questo modello")
    try:
        return calibrator(window_df, horizon, period_days)
    except Exception as exc:  # noqa: BLE001 - calibration must never block the forecast itself
        logger.warning("Calibrazione fallita per %s (%s): %s", model_name, horizon, exc)
        return CalibrationResult(horizon, HORIZON_WINDOWS_DAYS[horizon], len(window_df), {}, notes=f"taratura non riuscita: {exc}")
