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
"""SQLite persistence layer for historical data and analysis results."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from utils.logger import get_logger
from utils.paths import get_app_dir

logger = get_logger(__name__)

DB_PATH = get_app_dir() / "data" / "macaiainvest.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS stock_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume REAL,
    UNIQUE(symbol, date)
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    analysis_type TEXT NOT NULL,
    result TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS price_alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('above', 'below')),
    threshold REAL NOT NULL CHECK (threshold > 0),
    last_price REAL,
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


class Database:
    """Manages the local SQLite database used to cache historical data and results."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def save_stock_data(self, symbol: str, df: pd.DataFrame) -> None:
        """Persist historical OHLCV rows for a symbol, ignoring duplicates."""
        records = df.copy()
        records["symbol"] = symbol
        records["date"] = pd.to_datetime(records["date"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            records[["symbol", "date", "open", "high", "low", "close", "volume"]].to_sql(
                "stock_data_tmp", conn, if_exists="replace", index=False
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO stock_data (symbol, date, open, high, low, close, volume)
                SELECT symbol, date, open, high, low, close, volume FROM stock_data_tmp
                """
            )
            conn.execute("DROP TABLE stock_data_tmp")

    def load_stock_data(self, symbol: str) -> pd.DataFrame:
        """Retrieve previously cached historical data for a symbol."""
        with self._connect() as conn:
            df = pd.read_sql_query(
                "SELECT date, open, high, low, close, volume FROM stock_data WHERE symbol = ? ORDER BY date",
                conn,
                params=(symbol,),
            )
        if not df.empty:
            df["date"] = pd.to_datetime(df["date"])
        return df

    def save_analysis_result(self, symbol: str, analysis_type: str, result: Any) -> None:
        """Persist an analysis result (sentiment, forecast summary, etc.) for later retrieval."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO analysis_results (symbol, analysis_type, result) VALUES (?, ?, ?)",
                (symbol, analysis_type, str(result)),
            )

    def load_analysis_results(self, symbol: str, analysis_type: Optional[str] = None) -> pd.DataFrame:
        """Retrieve stored analysis results, optionally filtered by type."""
        query = "SELECT symbol, analysis_type, result, created_at FROM analysis_results WHERE symbol = ?"
        params: tuple = (symbol,)
        if analysis_type:
            query += " AND analysis_type = ?"
            params = (symbol, analysis_type)
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def load_latest_analysis_results(self, analysis_type: str) -> pd.DataFrame:
        """Return persisted analysis records newest first, across all symbols."""
        with self._connect() as conn:
            return pd.read_sql_query(
                """
                SELECT symbol, analysis_type, result, created_at
                FROM analysis_results
                WHERE analysis_type = ?
                ORDER BY created_at DESC, id DESC
                """,
                conn,
                params=(analysis_type,),
            )

    def create_price_alert(self, symbol: str, direction: str, threshold: float) -> int:
        """Persist a market-price alert and return its database ID."""
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO price_alerts (symbol, direction, threshold) VALUES (?, ?, ?)",
                (symbol, direction, threshold),
            )
            return int(cursor.lastrowid)

    def load_price_alerts(self, enabled_only: bool = True) -> pd.DataFrame:
        query = "SELECT id, symbol, direction, threshold, last_price, enabled FROM price_alerts"
        if enabled_only:
            query += " WHERE enabled = 1"
        query += " ORDER BY symbol, id"
        with self._connect() as conn:
            return pd.read_sql_query(query, conn)

    def update_price_alert_last_price(self, alert_id: int, price: float) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE price_alerts SET last_price = ? WHERE id = ?", (price, alert_id))

    def delete_price_alert(self, alert_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM price_alerts WHERE id = ?", (alert_id,))
            return cursor.rowcount > 0
