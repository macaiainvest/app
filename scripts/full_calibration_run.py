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
"""Scarica lo storico completo di tutti i simboli e valuta la taratura dei modelli.

Per ogni simbolo in ``data/symbols.csv`` scarica 5 anni di quotazioni (yfinance),
le salva nel database locale e poi esegue la taratura (`models.calibration`) dei
modelli ARIMA / GARCH / LSTM / XGBoost su tre orizzonti (breve/medio/lungo).

Ogni modello viene tarato con un backtest interno; se lo scostamento
(RMSE normalizzato o accuratezza) supera la soglia accettabile, i calibratori
allargano automaticamente la griglia di parametri (vedi `models/calibration.py`).
Questo script riassume, per ogni simbolo/orizzonte/modello, se la previsione
risultante è affidabile o resta fuori soglia anche dopo la taratura estesa.

Uso:
    python -m scripts.full_calibration_run [--limit N] [--periods 30,90,180,365]
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd

from api.market_data_client import MarketDataClient, MarketDataError
from data.database import Database
from models.calibration import (
    _MAX_ACCEPTABLE_NORM_RMSE,
    _MIN_ACCEPTABLE_ACCURACY,
    _normalized_rmse,
    calibrate_for_period,
)
from utils.logger import get_logger

logger = get_logger(__name__)

SYMBOLS_CSV = Path(__file__).resolve().parent.parent / "data" / "symbols.csv"
REPORT_PATH = Path(__file__).resolve().parent.parent / "logs" / "calibration_report.csv"

# Models scored with RMSE-based accuracy; XGBoost/Macaia are scored with hit-rate accuracy.
RMSE_MODELS = ["ARIMA", "LSTM", "Drift", "Ensemble"]
ACCURACY_MODELS = ["XGBoost", "Macaia"]
UNSCORED_MODELS = ["GARCH"]  # scored via AIC, not directly comparable to a % threshold
# 7-10gg mostrano l'errore cumulato piu' basso (drift esponenziale ancora contenuto);
# 30gg+ restano inclusi per confronto ma sono strutturalmente meno affidabili.
DEFAULT_PERIODS = [7, 10, 30, 90, 180]


def load_symbols(limit: int | None = None) -> list[str]:
    df = pd.read_csv(SYMBOLS_CSV)
    symbols = df["symbol"].dropna().astype(str).tolist()
    return symbols[:limit] if limit else symbols


def download_all(symbols: list[str], db: Database) -> dict[str, pd.DataFrame]:
    client = MarketDataClient()
    data: dict[str, pd.DataFrame] = {}
    for symbol in symbols:
        try:
            df = client.get_historical_data(symbol, period="max", interval="1d")
        except MarketDataError as exc:
            logger.warning("Scarico storico fallito per %s: %s", symbol, exc)
            continue
        if df is None or df.empty:
            logger.warning("Nessun dato storico per %s", symbol)
            continue
        db.save_stock_data(symbol, df)
        data[symbol] = df
        logger.info("Scaricate %d righe per %s", len(df), symbol)
    return data


def is_within_threshold(model_name: str, score: float | None) -> bool | None:
    """Return True/False if `score` is comparable to a known threshold, else None."""
    if score is None:
        return None
    if model_name in ACCURACY_MODELS:
        return score >= _MIN_ACCEPTABLE_ACCURACY
    return None  # RMSE-based models need the price series to normalize; handled by caller


def run_calibration(data: dict[str, pd.DataFrame], periods: list[int]) -> list[dict]:
    rows: list[dict] = []
    for symbol, df in data.items():
        # Use the current price (not the full multi-year mean) as the reference
        # level: it's what an accuracy % actually means to a user deciding today.
        current_price = float(df["close"].iloc[-1]) if len(df) else 0.0
        for period_days in periods:
            for model_name in RMSE_MODELS + ACCURACY_MODELS + UNSCORED_MODELS:
                result = calibrate_for_period(df, period_days, model_name)
                within_threshold = None
                accuracy_pct = None
                if model_name in RMSE_MODELS and result.score is not None and current_price > 0:
                    relative_error = result.score / current_price
                    within_threshold = relative_error <= _MAX_ACCEPTABLE_NORM_RMSE
                    accuracy_pct = round((1 - relative_error) * 100, 1)
                elif model_name in ACCURACY_MODELS:
                    within_threshold = is_within_threshold(model_name, result.score)
                    if result.score is not None:
                        accuracy_pct = round(result.score * 100, 1)
                rows.append(
                    {
                        "symbol": symbol,
                        "model": model_name,
                        "period_days": period_days,
                        "horizon": result.horizon,
                        "params": result.params,
                        "score": result.score,
                        "accuracy_pct": accuracy_pct,
                        "within_threshold": within_threshold,
                        "notes": result.notes,
                    }
                )
    return rows


def write_report(rows: list[dict]) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with REPORT_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["symbol", "model", "period_days", "horizon", "params", "score", "accuracy_pct", "within_threshold", "notes"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=None, help="Limita il numero di simboli da elaborare")
    parser.add_argument("--periods", type=str, default=",".join(map(str, DEFAULT_PERIODS)), help="Elenco di orizzonti in giorni, separati da virgola")
    args = parser.parse_args()

    periods = [int(p) for p in args.periods.split(",") if p.strip()]
    symbols = load_symbols(args.limit)
    logger.info("Avvio scarico completo per %d simboli", len(symbols))

    db = Database()
    started = datetime.now(timezone.utc)
    data = download_all(symbols, db)
    logger.info("Scarico completato: %d/%d simboli con dati validi", len(data), len(symbols))

    rows = run_calibration(data, periods)
    write_report(rows)

    still_off = [r for r in rows if r["within_threshold"] is False]
    duration = (datetime.now(timezone.utc) - started).total_seconds()
    print(f"\nCompletato in {duration:.1f}s. Report: {REPORT_PATH}")
    print(f"Righe totali: {len(rows)} | fuori soglia dopo taratura estesa: {len(still_off)}")
    for row in still_off:
        print(f"  - {row['symbol']} / {row['model']} / {row['period_days']}gg: accuratezza={row['accuracy_pct']}% score={row['score']} note={row['notes']}")

    short_term = [r for r in rows if r["period_days"] <= 10 and r["accuracy_pct"] is not None]
    if short_term:
        avg_short = sum(r["accuracy_pct"] for r in short_term) / len(short_term)
        print(f"Accuratezza media sul breve periodo (<=10gg): {avg_short:.1f}%")


if __name__ == "__main__":
    main()
