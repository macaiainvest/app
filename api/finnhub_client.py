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
"""Client for the Finnhub REST API (historical data, news, macro, calendar)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://finnhub.io/api/v1"

# Obvious placeholder values that must never be sent to the API (they only
# produce noisy 401 errors in the logs before the local fallback kicks in).
_PLACEHOLDER_TOKENS = ("dummy", "your-", "changeme", "placeholder", "xxx")


def _is_placeholder_key(key: str | None) -> bool:
    return not key or any(token in key.lower() for token in _PLACEHOLDER_TOKENS)


class FinnhubAPIError(Exception):
    """Raised when the Finnhub API returns an error or invalid response."""


class FinnhubClient:
    """Thin wrapper around the Finnhub REST API."""

    def __init__(self, api_key: Optional[str] = None, timeout: int = 15) -> None:
        self.api_key = api_key or settings.finnhub_api_key
        self.timeout = timeout
        self.session = requests.Session()

    def _request(self, endpoint: str, params: Dict[str, Any]) -> Any:
        if _is_placeholder_key(self.api_key):
            raise FinnhubAPIError("Finnhub API key non configurata.")
        params = dict(params)
        params["token"] = self.api_key
        url = f"{BASE_URL}/{endpoint}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as exc:
            logger.error("Finnhub request failed: %s", exc)
            raise FinnhubAPIError(str(exc)) from exc

    def get_historical_data(
        self, symbol: str, resolution: str, from_date: datetime, to_date: datetime
    ) -> pd.DataFrame:
        """Retrieve OHLCV candle data as a DataFrame with columns: date, open, high, low, close, volume."""
        params = {
            "symbol": symbol,
            "resolution": resolution,
            "from": int(from_date.timestamp()),
            "to": int(to_date.timestamp()),
        }
        data = self._request("stock/candle", params)
        if data.get("s") != "ok":
            raise FinnhubAPIError(f"Nessun dato storico disponibile per {symbol}.")

        df = pd.DataFrame(
            {
                "date": pd.to_datetime(data["t"], unit="s"),
                "open": data["o"],
                "high": data["h"],
                "low": data["l"],
                "close": data["c"],
                "volume": data["v"],
            }
        )
        return df

    def get_realtime_data(self, symbol: str) -> Dict[str, Any]:
        """Retrieve current quote (current price, change, high, low, open, previous close)."""
        data = self._request("quote", {"symbol": symbol})
        return {
            "current_price": data.get("c"),
            "change": data.get("d"),
            "percent_change": data.get("dp"),
            "high": data.get("h"),
            "low": data.get("l"),
            "open": data.get("o"),
            "previous_close": data.get("pc"),
        }

    def get_news(self, symbol: Optional[str] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve company news (if symbol given) or general market news (by category)."""
        if symbol:
            to_date, from_date = datetime.now(), datetime.now()
            from_date = from_date.replace(day=1)
            params = {
                "symbol": symbol,
                "from": from_date.strftime("%Y-%m-%d"),
                "to": to_date.strftime("%Y-%m-%d"),
            }
            return self._request("company-news", params)
        return self._request("news", {"category": category or "general"})

    def get_macro_data(self, indicator: str, from_date: datetime, to_date: datetime) -> Dict[str, Any]:
        """Retrieve macroeconomic indicator data (Finnhub economic data endpoint)."""
        params = {
            "code": indicator,
            "from": from_date.strftime("%Y-%m-%d"),
            "to": to_date.strftime("%Y-%m-%d"),
        }
        return self._request("economic", params)

    def get_economic_calendar(self, from_date: datetime, to_date: datetime) -> Dict[str, Any]:
        """Retrieve upcoming economic events."""
        params = {
            "from": from_date.strftime("%Y-%m-%d"),
            "to": to_date.strftime("%Y-%m-%d"),
        }
        return self._request("calendar/economic", params)

    def get_earnings_calendar(self, from_date: datetime, to_date: datetime, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve company earnings dates, optionally restricted to one symbol."""
        params = {
            "from": from_date.strftime("%Y-%m-%d"),
            "to": to_date.strftime("%Y-%m-%d"),
        }
        if symbol:
            params["symbol"] = symbol
        return self._request("calendar/earnings", params)

    def get_dividend_calendar(self, symbol: str, from_date: datetime, to_date: datetime) -> List[Dict[str, Any]]:
        """Retrieve dividend events for one company from Finnhub."""
        if not symbol.strip():
            raise ValueError("Il simbolo è obbligatorio per il calendario dei dividendi.")
        data = self._request(
            "stock/dividend",
            {
                "symbol": symbol.strip().upper(),
                "from": from_date.strftime("%Y-%m-%d"),
                "to": to_date.strftime("%Y-%m-%d"),
            },
        )
        if not isinstance(data, list):
            raise FinnhubAPIError("Risposta non valida per il calendario dei dividendi.")
        return data
