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
"""Client for historical/real-time market data via Yahoo Finance (yfinance).

Finnhub's free tier no longer grants access to the ``stock/candle`` endpoint,
so historical OHLCV data (used by every chart, forecast and simulation) is
retrieved here instead. No API key is required.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

import pandas as pd

from utils.logger import get_logger

logger = get_logger(__name__)


class MarketDataError(Exception):
    """Raised when market data cannot be retrieved for a symbol."""


def _get_yfinance():
    """Lazily import yfinance so a missing/broken install never crashes app startup."""
    try:
        import yfinance as yf

        return yf
    except ImportError as exc:
        raise MarketDataError(
            "Il modulo 'yfinance' non è installato. Installalo con: pip install yfinance"
        ) from exc


class MarketDataClient:
    """Thin wrapper around yfinance for OHLCV and quote data."""

    def __init__(self) -> None:
        self.last_historical_metadata: dict[str, Any] | None = None

    def get_news(self, symbol: str, limit: int = 10) -> list[Dict[str, Any]]:
        """Retrieve company headlines from Yahoo Finance without requiring an API key."""
        if not symbol.strip():
            raise ValueError("Il simbolo non può essere vuoto.")
        if limit < 1:
            raise ValueError("Il limite delle notizie deve essere positivo.")

        yf = _get_yfinance()
        try:
            search = yf.Search(
                symbol,
                max_results=1,
                news_count=limit,
                lists_count=0,
                include_cb=False,
                recommended=0,
            )
            articles = search.news
        except Exception as exc:  # noqa: BLE001 - converted to the client error type
            logger.error("yfinance news request failed for %s: %s", symbol, exc)
            raise MarketDataError(f"Impossibile recuperare le notizie per {symbol}: {exc}") from exc

        normalized: list[Dict[str, Any]] = []
        for article in articles or []:
            if not isinstance(article, dict):
                continue
            content = article.get("content")
            if not isinstance(content, dict):
                content = {}
            canonical_url = content.get("canonicalUrl")
            if not isinstance(canonical_url, dict):
                canonical_url = {}
            headline = article.get("headline") or article.get("title") or content.get("title")
            if headline:
                normalized.append(
                    {
                        "headline": str(headline),
                        "url": article.get("link") or canonical_url.get("url"),
                    }
                )
        return normalized[:limit]

    def get_historical_data(self, symbol: str, period: str = "5y", interval: str = "1d") -> pd.DataFrame:
        """Retrieve OHLCV data as a DataFrame with columns: date, open, high, low, close, volume."""
        self.last_historical_metadata = None
        yf = _get_yfinance()
        try:
            raw = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=False)
        except Exception as exc:  # noqa: BLE001
            logger.error("yfinance request failed for %s: %s", symbol, exc)
            raise MarketDataError(f"Impossibile recuperare i dati storici per {symbol}: {exc}") from exc

        if raw is None or raw.empty:
            raise MarketDataError(f"Nessun dato storico disponibile per {symbol}.")

        df = raw.reset_index().rename(
            columns={
                "Date": "date",
                "Datetime": "date",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            }
        )
        if "date" not in df.columns and "index" in df.columns:
            df = df.rename(columns={"index": "date"})
        df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
        df = df[["date", "open", "high", "low", "close", "volume"]].dropna().reset_index(drop=True)
        if df.empty:
            raise MarketDataError(f"Nessun dato storico valido disponibile per {symbol}.")
        self.last_historical_metadata = {
            "source": "Yahoo Finance",
            "retrieved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "observed_through": df["date"].iloc[-1].isoformat(),
            "rows": len(df),
        }
        return df

    def get_realtime_data(self, symbol: str) -> Dict[str, Any]:
        """Retrieve current quote (current price, change, high, low, open, previous close)."""
        yf = _get_yfinance()
        try:
            ticker = yf.Ticker(symbol)
            fast_info = ticker.fast_info
            previous_close = fast_info.get("previousClose") or fast_info.get("previous_close")
            current_price = fast_info.get("lastPrice") or fast_info.get("last_price")
            if current_price is None:
                history = ticker.history(period="5d", interval="1d")
                if history.empty:
                    raise MarketDataError(f"Nessuna quotazione disponibile per {symbol}.")
                current_price = float(history["Close"].iloc[-1])
                previous_close = float(history["Close"].iloc[-2]) if len(history) > 1 else current_price
            change = None
            percent_change = None
            if previous_close:
                change = current_price - previous_close
                percent_change = (change / previous_close) * 100
            return {
                "current_price": current_price,
                "change": change,
                "percent_change": percent_change,
                "high": fast_info.get("dayHigh") or fast_info.get("day_high"),
                "low": fast_info.get("dayLow") or fast_info.get("day_low"),
                "open": fast_info.get("open"),
                "previous_close": previous_close,
                "source": "Yahoo Finance",
                "retrieved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
        except MarketDataError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.error("yfinance quote request failed for %s: %s", symbol, exc)
            raise MarketDataError(f"Impossibile recuperare la quotazione per {symbol}: {exc}") from exc

    def get_quotes_batch(self, symbols: list[str]) -> Dict[str, Dict[str, Any]]:
        """Retrieve last price and daily percent change for many symbols in one request.

        Used to populate the main window's watchlist table without issuing one
        network request per row. Symbols that fail to resolve are simply
        omitted from the result instead of raising.
        """
        yf = _get_yfinance()
        if not symbols:
            return {}
        try:
            data = yf.download(
                tickers=symbols,
                period="5d",
                interval="1d",
                group_by="ticker",
                threads=True,
                progress=False,
                auto_adjust=False,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Batch quote request failed: %s", exc)
            return {}

        quotes: Dict[str, Dict[str, Any]] = {}
        retrieved_at = datetime.now().astimezone().isoformat(timespec="seconds")
        for symbol in symbols:
            try:
                closes = data[symbol]["Close"].dropna() if len(symbols) > 1 else data["Close"].dropna()
                if closes.empty:
                    continue
                current_price = float(closes.iloc[-1])
                previous_close = float(closes.iloc[-2]) if len(closes) > 1 else current_price
                change = current_price - previous_close
                percent_change = (change / previous_close) * 100 if previous_close else 0.0
                quotes[symbol] = {
                    "current_price": current_price,
                    "change": change,
                    "percent_change": percent_change,
                    "source": "Yahoo Finance",
                    "retrieved_at": retrieved_at,
                }
            except (KeyError, IndexError):
                continue
        return quotes
