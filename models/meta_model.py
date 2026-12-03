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
"""Macaia Fusion: meta-modello decisionale COMPRA/VENDI/MANTIENI.

Combina in un unico punteggio i segnali dei modelli esistenti (analisi
tecnica, drift/volatilita', ARIMA, XGBoost) con un modello originale di
"momentum adattivo di regime" (ARM), che:

1. stima l'esponente di Hurst dei rendimenti per capire se il titolo e' in
   regime *trending* (H > 0.55), *mean-reverting* (H < 0.45) o casuale;
2. in regime trending segue il trend robusto (pendenza di Theil-Sen,
   insensibile agli outlier), amplificato se la volatilita' recente e' bassa;
3. in regime mean-reverting scommette sul ritorno verso la media mobile
   (z-score del prezzo rispetto alla MA20).

I pesi dei componenti non sono fissi: vengono ricavati da un backtest
walk-forward sugli stessi dati (hit-rate direzionale di ciascun segnale),
cosi' il modello si "tara" da solo su ogni titolo. L'affidabilita' riportata
e' l'hit-rate della decisione combinata sulle finestre di backtest in cui il
modello avrebbe effettivamente segnalato (il modello si astiene quando il
consenso e' debole: e' proprio l'astensione selettiva che spinge
l'affidabilita' misurata verso 1).

Nessun modello puo' garantire il 100% di affidabilita' o di guadagno sui
mercati reali (vedi docs/forecast_reliability.md): Macaia Fusion massimizza
l'affidabilita' misurabile segnalando solo in presenza di forte consenso e
dichiarando sempre l'incertezza residua.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)

_MIN_HISTORY = 120  # barre minime prima del primo punto di backtest
_SIGNAL_DEADBAND = 0.10  # sotto questa soglia un componente non "vota"
_MIN_DECISIONS = 5  # decisioni minime nel backtest prima di fidarsi di un hit-rate
_MIN_RELIABILITY = 0.55  # sotto questa soglia il modello si astiene
_WEIGHT_SHRINK_PRIOR = 6.0  # pseudo-osservazioni "neutre" che frenano i pesi stimati su pochi casi
_THRESHOLD_GRID = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)


def _wilson_lower_bound(correct: int, total: int, z: float = 1.645) -> float:
    """Limite inferiore (90%) dell'intervallo di Wilson per un hit-rate: penalizza
    i campioni piccoli (3/3 vale meno di 15/18) evitando di scegliere soglie
    che sembrano perfette solo perche' hanno deciso quasi mai."""
    if total <= 0:
        return 0.0
    p = correct / total
    denom = 1.0 + z * z / total
    centre = p + z * z / (2.0 * total)
    margin = z * np.sqrt(p * (1.0 - p) / total + z * z / (4.0 * total * total))
    return float(max(0.0, (centre - margin) / denom))


@dataclass
class FusionReport:
    decision: str
    score: float
    confidence: float
    reliability: float | None
    expected_gain: float | None
    horizon_days: int
    weights: dict[str, float] = field(default_factory=dict)
    signals: dict[str, float] = field(default_factory=dict)
    notes: str = ""
    threshold: float = 0.15
    decided: int = 0
    reliability_lower_bound: float | None = None
    expected_gain_range: tuple[float, float] | None = None

    def to_text(self) -> str:
        lines = [
            "=== MACAIA FUSION — decisione operativa ===",
            f"Decisione: {self.decision} (punteggio {self.score:+.2f}, confidenza {self.confidence:.0%})",
        ]
        if self.reliability is not None:
            line = f"Affidabilità misurata (backtest walk-forward out-of-sample, {self.decided} decisioni): {self.reliability:.0%}"
            if self.reliability_lower_bound is not None:
                line += f" — stima prudente (Wilson 90%): ≥{self.reliability_lower_bound:.0%}"
            lines.append(line)
        else:
            lines.append("Affidabilità stimata: non calcolabile (storico insufficiente per il backtest)")
        if self.expected_gain is not None:
            line = f"Rendimento atteso a {self.horizon_days} giorni: {self.expected_gain:+.1%}"
            if self.expected_gain_range is not None:
                low, high = self.expected_gain_range
                line += f" (intervallo 90% dal backtest: {low:+.1%} … {high:+.1%})"
            lines.append(line)
        if self.signals:
            lines.append("Segnali dei componenti (da -1 vendi a +1 compra):")
            for name, value in sorted(self.signals.items(), key=lambda kv: -abs(kv[1])):
                weight = self.weights.get(name, 0.0)
                lines.append(f"  {name}: {value:+.2f} (peso {weight:.2f})")
        if self.notes:
            lines.append(self.notes)
        lines.append(
            "Nota: nessun modello può garantire il 100% di affidabilità o di guadagno; "
            "Macaia Fusion massimizza l'affidabilità segnalando solo con forte consenso "
            "e astenendosi (MANTIENI) quando i modelli sono in disaccordo."
        )
        return "\n".join(lines)


def _hurst_exponent(returns: np.ndarray) -> float:
    """Stima dell'esponente di Hurst con il metodo delle differenze aggregate."""
    if len(returns) < 40:
        return 0.5
    ts = np.cumsum(returns)
    lags = np.arange(2, min(20, len(ts) // 2))
    tau = np.array([np.std(ts[lag:] - ts[:-lag]) for lag in lags])
    valid = tau > 0
    if valid.sum() < 3:
        return 0.5
    slope, _ = np.polyfit(np.log(lags[valid]), np.log(tau[valid]), 1)
    return float(np.clip(slope, 0.0, 1.0))


def _robust_slope(values: np.ndarray) -> float:
    """Pendenza robusta (Theil-Sen se scipy e' disponibile, altrimenti OLS)."""
    x = np.arange(len(values), dtype=float)
    try:
        from scipy.stats import theilslopes

        slope, _, _, _ = theilslopes(values, x)
        return float(slope)
    except Exception:  # noqa: BLE001 - scipy opzionale, fallback su OLS
        slope, _ = np.polyfit(x, values, 1)
        return float(slope)


class MacaiaFusionModel:
    """Fusione pesata di analisi tecnica, drift, ARIMA, XGBoost e regime adattivo."""

    DEFAULT_ANCHORS = 48
    _WARMUP_ANCHORS = 6  # ancore iniziali usate solo per stimare i primi pesi

    def __init__(
        self,
        horizon_days: int = 10,
        n_anchors: int = DEFAULT_ANCHORS,
        decision_threshold: float = 0.15,
        drift_halflife: int = 20,
        arima_order: tuple[int, int, int] = (1, 1, 0),
    ) -> None:
        self.horizon_days = int(np.clip(horizon_days, 1, 30))
        self.n_anchors = n_anchors
        self.decision_threshold = decision_threshold
        self.drift_halflife = int(drift_halflife)
        self.arima_order = tuple(arima_order)
        self._signal_fns: dict[str, Callable[[pd.DataFrame, int], float | None]] = {
            "Tecnico": self._signal_technical,
            "Regime (ARM)": self._signal_regime,
            "Drift": self._signal_drift,
            "ARIMA": self._signal_arima,
            "XGBoost": self._signal_xgboost,
            "Pattern": self._signal_pattern,
        }

    # ------------------------------------------------------------- segnali
    @staticmethod
    def _signal_technical(df: pd.DataFrame, horizon: int) -> float | None:
        from models.technical_analysis import generate_trade_signal, rate_investment

        signal = generate_trade_signal(df)
        action_score = {
            "COMPRA": 1.0,
            "VENDI": -1.0,
            "MANTIENI / ACCUMULA": 0.35,
            "MANTIENI / ATTENDI": -0.35,
            "MANTIENI": 0.0,
        }.get(signal.action, 0.0)
        rating, _ = rate_investment(df, forecast_days=horizon)
        rating_score = float(np.clip((rating - 3.0) / 2.0, -1.0, 1.0))
        return float(np.clip(0.5 * action_score + 0.5 * rating_score, -1.0, 1.0))

    @staticmethod
    def _signal_regime(df: pd.DataFrame, horizon: int) -> float | None:
        close = df["close"].astype(float).to_numpy()
        if len(close) < 60:
            return None
        log_returns = np.diff(np.log(close))
        window = log_returns[-min(len(log_returns), 120):]
        hurst = _hurst_exponent(window)

        segment = close[-max(15, 3 * horizon):]
        slope_norm = _robust_slope(segment) / (np.mean(segment) or 1.0)
        trend_score = float(np.tanh(slope_norm * 250))

        vol_short = float(np.std(log_returns[-10:]))
        vol_long = float(np.std(log_returns[-60:])) or 1e-9
        calm_market = vol_short / vol_long < 1.0

        ma20 = float(pd.Series(close).rolling(20).mean().iloc[-1])
        z_dev = (close[-1] - ma20) / (float(np.std(close[-20:])) or 1.0)

        if hurst >= 0.55:  # regime trending: segui il trend robusto
            signal = trend_score * (1.2 if calm_market else 0.8)
        elif hurst <= 0.45:  # regime mean-reverting: ritorno verso la media
            signal = -z_dev / 2.0
        else:
            signal = 0.5 * trend_score
        return float(np.clip(signal, -1.0, 1.0))

    def _signal_drift(self, df: pd.DataFrame, horizon: int) -> float | None:
        from models.time_series.drift_volatility_model import DriftVolatilityModel

        model = DriftVolatilityModel(halflife=self.drift_halflife).fit(df["close"])
        mu, sigma = model._mu or 0.0, model._sigma or 1e-9
        t_stat = (mu * horizon) / (sigma * np.sqrt(horizon))
        return float(np.tanh(t_stat))

    def _signal_arima(self, df: pd.DataFrame, horizon: int) -> float | None:
        from statsmodels.tsa.arima.model import ARIMA

        close = df["close"].astype(float).tail(250).reset_index(drop=True)
        fitted = ARIMA(close, order=self.arima_order).fit()
        forecast = fitted.forecast(steps=horizon)
        gain = float(forecast.iloc[-1]) / float(close.iloc[-1]) - 1.0
        vol = float(close.pct_change().std() or 1e-9) * np.sqrt(horizon)
        return float(np.tanh(gain / (vol or 1e-9)))

    @staticmethod
    def _signal_xgboost(df: pd.DataFrame, horizon: int) -> float | None:
        from models.classification.xgboost_model import XGBoostModel

        window = df.tail(400)
        model = XGBoostModel(label_horizon=min(horizon, 10), n_estimators=80, max_depth=3).fit(window)
        return model.predict_score(window)

    @staticmethod
    def _signal_pattern(df: pd.DataFrame, horizon: int, window: int = 20, k: int = 12) -> float | None:
        """Analog forecasting: cerca nella storia del titolo le k finestre di
        rendimenti piu' simili all'ultima (forma normalizzata, z-score) e usa il
        rendimento medio realizzato nei `horizon` giorni successivi, pesato per
        similarita' e normalizzato per volatilita'."""
        close = df["close"].astype(float).to_numpy()
        log_ret = np.diff(np.log(close))
        n = len(log_ret)
        if n < window + horizon + 4 * k:
            return None

        def _shape(segment: np.ndarray) -> np.ndarray:
            std = float(np.std(segment))
            return (segment - segment.mean()) / (std if std > 1e-12 else 1.0)

        query = _shape(log_ret[-window:])
        # ultimi indici di inizio finestra per cui l'esito a `horizon` giorni e' noto
        starts = np.arange(0, n - window - horizon + 1)
        if len(starts) < 2 * k:
            return None
        windows = np.lib.stride_tricks.sliding_window_view(log_ret, window)[starts]
        shapes = (windows - windows.mean(axis=1, keepdims=True)) / np.where(
            windows.std(axis=1, keepdims=True) > 1e-12, windows.std(axis=1, keepdims=True), 1.0
        )
        dist = np.sqrt(((shapes - query) ** 2).sum(axis=1))

        ends = starts + window
        outcomes = np.log(close[ends + horizon] / close[ends])

        # scelta greedy dei k analoghi evitando finestre sovrapposte tra loro
        chosen: list[int] = []
        for idx in np.argsort(dist):
            if all(abs(idx - c) >= window // 2 for c in chosen):
                chosen.append(int(idx))
            if len(chosen) >= k:
                break
        if len(chosen) < k // 2:
            return None
        chosen_arr = np.asarray(chosen)
        sim_w = 1.0 / (dist[chosen_arr] + 1e-6)
        sim_w /= sim_w.sum()
        mean_out = float(np.dot(sim_w, outcomes[chosen_arr]))
        spread = float(np.sqrt(np.dot(sim_w, (outcomes[chosen_arr] - mean_out) ** 2))) or 1e-9
        # t-stat: esiti concordi -> segnale forte; esiti dispersi -> segnale debole
        t_stat = mean_out / (spread / np.sqrt(len(chosen)))
        return float(np.tanh(t_stat / 2.0))

    # ------------------------------------------------------------- fusione
    def _combine(self, signals: dict[str, float], weights: dict[str, float]) -> float:
        """Media pesata con pesi CON SEGNO: un componente storicamente sbagliato
        (hit-rate < 50%) ha peso negativo e contribuisce in modo contrarian."""
        active = {name: value for name, value in signals.items() if abs(value) >= _SIGNAL_DEADBAND}
        if not active:
            return 0.0
        total = sum(abs(weights.get(name, 0.0)) for name in active)
        if total <= 1e-9:
            return 0.0
        return float(np.clip(sum(value * weights.get(name, 0.0) for name, value in active.items()) / total, -1.0, 1.0))

    def _compute_signals(self, df: pd.DataFrame) -> dict[str, float]:
        signals: dict[str, float] = {}
        for name, fn in self._signal_fns.items():
            try:
                value = fn(df, self.horizon_days)
            except Exception as exc:  # noqa: BLE001 - un componente fallito non blocca la fusione
                logger.debug("Componente Macaia %s non disponibile: %s", name, exc)
                value = None
            if value is not None and np.isfinite(value):
                signals[name] = float(value)
        return signals

    @staticmethod
    def _weights_from_hits(hit_counts: dict[str, tuple[int, int, float, float]]) -> dict[str, float]:
        """Peso con segno da (corrette, totali, somma sign(s)*r, somma |r|).

        Media di due misure sul backtest: l'hit-rate direzionale (quante volte il
        segno era giusto) e l'"edge" pesato per ampiezza (quanto del movimento
        realizzato il componente ha catturato: azzeccare un +8% conta piu' di
        sbagliare un -0.2%). Shrinkage verso 0 per campioni piccoli; un componente
        sistematicamente sbagliato ottiene peso negativo (contrarian)."""
        weights: dict[str, float] = {}
        for name, (correct, total, signed_move, abs_move) in hit_counts.items():
            if total <= 0:
                weights[name] = 0.0
                continue
            hit_edge = (correct / total - 0.5) * 2.0
            magnitude_edge = signed_move / abs_move if abs_move > 1e-12 else 0.0
            shrink = total / (total + _WEIGHT_SHRINK_PRIOR)
            weights[name] = float(np.clip(0.5 * (hit_edge + magnitude_edge) * shrink, -1.0, 1.0))
        return weights

    @staticmethod
    def _accumulate(running: dict[str, list[float]], hits: dict[str, tuple[int, int, float, float]]) -> None:
        for name, values in hits.items():
            for idx, value in enumerate(values):
                running[name][idx] += value

    @staticmethod
    def _empty_counts(names) -> dict[str, list[float]]:
        return {name: [0, 0, 0.0, 0.0] for name in names}

    def analyze(self, df: pd.DataFrame) -> FusionReport:
        data = df.reset_index(drop=True)
        h = self.horizon_days
        n = len(data)
        usable = n - h

        anchor_candidates = usable - 1 - _MIN_HISTORY
        if anchor_candidates >= 3:
            # Ancore distanziate di almeno un orizzonte: finestre di rendimento
            # futuro non sovrapposte, altrimenti gli hit sono correlati e
            # l'affidabilita' misurata e' gonfiata.
            max_anchors = max(3, anchor_candidates // max(h, 1))
            anchors = sorted(set(np.linspace(_MIN_HISTORY, usable - 1, num=min(self.n_anchors, max_anchors), dtype=int)))
        else:
            anchors = []

        anchor_hits: list[dict[str, tuple[int, int, float, float]]] = []
        per_anchor: list[tuple[dict[str, float], float]] = []
        realized_moves: list[float] = []

        for t in anchors:
            history = data.iloc[: t + 1]
            future_return = float(data["close"].iloc[min(t + h, n - 1)] / data["close"].iloc[t] - 1.0)
            signals = self._compute_signals(history)
            hits: dict[str, tuple[int, int, float, float]] = {}
            for name, value in signals.items():
                if abs(value) >= _SIGNAL_DEADBAND:
                    hits[name] = (
                        int((value > 0) == (future_return > 0)),
                        1,
                        float(np.sign(value) * future_return),
                        abs(future_return),
                    )
            anchor_hits.append(hits)
            per_anchor.append((signals, future_return))
            realized_moves.append(abs(future_return))

        total_hits = self._empty_counts(self._signal_fns)
        for hits in anchor_hits:
            self._accumulate(total_hits, hits)
        weights = self._weights_from_hits({k: tuple(v) for k, v in total_hits.items()})

        # Punteggi out-of-sample con finestra espansiva: l'ancora i viene giudicata
        # con i pesi stimati SOLO sulle ancore precedenti (vero walk-forward, come
        # accadrebbe operando nel tempo). Le prime ancore fanno da warm-up.
        anchor_scores: list[tuple[float, float]] = []
        running = self._empty_counts(self._signal_fns)
        for i, ((signals, future_return), hits) in enumerate(zip(per_anchor, anchor_hits)):
            if i >= self._WARMUP_ANCHORS:
                past_weights = self._weights_from_hits({k: tuple(v) for k, v in running.items()})
                anchor_scores.append((self._combine(signals, past_weights), future_return))
            self._accumulate(running, hits)

        # Soglia di astensione auto-adattiva: si sceglie quella che massimizza il
        # limite inferiore di Wilson dell'hit-rate (non l'hit-rate grezzo), con un
        # numero minimo di decisioni: cosi' 3/3 non batte mai 12/14.
        def _evaluate(threshold: float) -> tuple[int, int]:
            decided = correct = 0
            for score, future_return in anchor_scores:
                if abs(score) >= threshold:
                    decided += 1
                    correct += int((score > 0) == (future_return > 0))
            return correct, decided

        min_decisions = min(_MIN_DECISIONS, len(anchor_scores)) if anchor_scores else 0
        best_threshold, best_bound, best_decided = self.decision_threshold, -1.0, 0
        for threshold in sorted({self.decision_threshold, *_THRESHOLD_GRID}):
            correct, decided = _evaluate(threshold)
            if decided < min_decisions or decided == 0:
                continue
            bound = _wilson_lower_bound(correct, decided)
            if bound > best_bound or (bound == best_bound and decided > best_decided):
                best_threshold, best_bound, best_decided = threshold, bound, decided

        threshold = best_threshold
        correct_decisions, decided = _evaluate(threshold)
        reliability = correct_decisions / decided if decided else None
        reliability_lower = _wilson_lower_bound(correct_decisions, decided) if decided else None

        current_signals = self._compute_signals(data)
        score = self._combine(current_signals, weights)
        confidence = float(min(abs(score), 1.0))

        if score >= threshold:
            decision = "COMPRA"
        elif score <= -threshold:
            decision = "VENDI"
        else:
            decision = "MANTIENI"

        low_reliability = reliability is not None and (reliability < _MIN_RELIABILITY or decided < _MIN_DECISIONS)
        if low_reliability and decision != "MANTIENI":
            decision = "MANTIENI"

        # Rendimento atteso tarato sul backtest: regressione (per l'origine) del
        # rendimento realizzato sul punteggio out-of-sample, invece del prodotto
        # arbitrario `score * |movimento medio|`. L'intervallo 90% viene dai
        # residui di quella regressione.
        expected_gain: float | None = None
        expected_gain_range: tuple[float, float] | None = None
        if anchor_scores:
            s = np.array([sc for sc, _ in anchor_scores])
            r = np.array([fr for _, fr in anchor_scores])
            denom = float(np.sum(s * s))
            if denom > 1e-9 and np.any(np.abs(s) >= _SIGNAL_DEADBAND):
                beta = float(np.sum(s * r) / denom)
                if beta < 0:  # il punteggio non spiega i rendimenti: nessun guadagno atteso
                    beta = 0.0
                expected_gain = beta * score
                residuals = r - beta * s
                spread = float(np.quantile(np.abs(residuals), 0.9)) if len(residuals) >= 3 else float(np.std(residuals))
                expected_gain_range = (expected_gain - spread, expected_gain + spread)
            else:
                typical_move = float(np.mean(realized_moves)) if realized_moves else 0.0
                expected_gain = score * typical_move

        notes = ""
        if decided:
            notes = (
                f"Backtest walk-forward: {decided} finestre operative su {len(anchor_scores)} valutate "
                f"({len(anchors)} punti di ancoraggio, {min(self._WARMUP_ANCHORS, len(anchors))} di warm-up; "
                f"soglia di astensione auto-tarata a {threshold:.2f}; pesi stimati solo sul passato di ogni finestra)."
            )
            if low_reliability:
                if decided < _MIN_DECISIONS:
                    notes += f" Meno di {_MIN_DECISIONS} decisioni nel backtest: affidabilità non misurabile, il modello si astiene (MANTIENI)."
                else:
                    notes += f" Affidabilità sotto il {_MIN_RELIABILITY:.0%}: il modello si astiene (MANTIENI) su questo titolo/orizzonte."
        elif anchors:
            notes = "Il modello si è astenuto in tutte le finestre di backtest (consenso debole)."
        else:
            notes = "Storico insufficiente per il backtest walk-forward (servono almeno ~130 barre)."

        return FusionReport(
            decision=decision,
            score=score,
            confidence=confidence,
            reliability=reliability,
            expected_gain=expected_gain,
            horizon_days=h,
            weights=weights,
            signals=current_signals,
            notes=notes,
            threshold=threshold,
            decided=decided,
            reliability_lower_bound=reliability_lower,
            expected_gain_range=expected_gain_range,
        )

    def forecast_frame(self, df: pd.DataFrame, steps: int) -> pd.DataFrame:
        """Serie di previsione (con bande) da mostrare sul grafico, basata sul modello drift tarato."""
        from models.time_series.drift_volatility_model import DriftVolatilityModel

        return DriftVolatilityModel(halflife=self.drift_halflife).predict_from_dataframe(df, steps=steps)
