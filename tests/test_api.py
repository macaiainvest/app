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
"""Unit tests for the Finnhub and Mistral API clients (external calls mocked)."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from api.finnhub_client import FinnhubAPIError, FinnhubClient
from api.market_data_client import MarketDataClient
from api.mistral_client import MistralAPIError, MistralClient
from api.news_client import NewsClient


@pytest.fixture
def finnhub_client() -> FinnhubClient:
    return FinnhubClient(api_key="test-key")


@pytest.fixture
def mistral_client() -> MistralClient:
    return MistralClient(api_key="test-key")


def test_finnhub_requires_api_key() -> None:
    client = FinnhubClient(api_key=None)
    with pytest.raises(FinnhubAPIError):
        client.get_realtime_data("AAPL")


@patch("api.finnhub_client.requests.Session.get")
def test_get_historical_data(mock_get: MagicMock, finnhub_client: FinnhubClient) -> None:
    mock_get.return_value.json.return_value = {
        "s": "ok",
        "t": [1700000000, 1700086400],
        "o": [100.0, 101.0],
        "h": [105.0, 106.0],
        "l": [99.0, 100.0],
        "c": [104.0, 105.0],
        "v": [1000, 1100],
    }
    mock_get.return_value.raise_for_status.return_value = None

    df = finnhub_client.get_historical_data("AAPL", "D", datetime(2023, 1, 1), datetime(2023, 1, 2))
    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == ["date", "open", "high", "low", "close", "volume"]
    assert len(df) == 2


@patch("api.finnhub_client.requests.Session.get")
def test_get_historical_data_error(mock_get: MagicMock, finnhub_client: FinnhubClient) -> None:
    mock_get.return_value.json.return_value = {"s": "no_data"}
    mock_get.return_value.raise_for_status.return_value = None
    with pytest.raises(FinnhubAPIError):
        finnhub_client.get_historical_data("INVALID", "D", datetime(2023, 1, 1), datetime(2023, 1, 2))


@patch("api.finnhub_client.requests.Session.get")
def test_get_earnings_calendar(mock_get: MagicMock, finnhub_client: FinnhubClient) -> None:
    mock_get.return_value.json.return_value = {
        "earningsCalendar": [{"symbol": "AAPL", "date": "2026-11-30", "epsEstimate": 2.1}]
    }
    mock_get.return_value.raise_for_status.return_value = None

    result = finnhub_client.get_earnings_calendar(datetime(2026, 11, 26), datetime(2026, 12, 10), "AAPL")
    assert result["earningsCalendar"][0]["symbol"] == "AAPL"


def test_get_dividend_calendar_requires_symbol_and_uses_company_endpoint(
    finnhub_client: FinnhubClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    requested = {}

    def request(endpoint, params):
        requested.update(endpoint=endpoint, params=params)
        return [{"date": "2026-11-30", "symbol": "AAPL", "amount": 0.2}]

    monkeypatch.setattr(finnhub_client, "_request", request)
    result = finnhub_client.get_dividend_calendar(
        " aapl ", datetime(2026, 11, 1), datetime(2026, 11, 30)
    )

    assert result[0]["amount"] == 0.2
    assert requested["endpoint"] == "stock/dividend"
    assert requested["params"]["symbol"] == "AAPL"
    with pytest.raises(ValueError, match="obbligatorio"):
        finnhub_client.get_dividend_calendar("", datetime(2026, 11, 1), datetime(2026, 11, 30))


@patch("api.market_data_client._get_yfinance")
def test_market_data_get_news_normalizes_headlines(mock_get_yfinance: MagicMock) -> None:
    yfinance = MagicMock()
    yfinance.Search.return_value.news = [
        {"title": "Shares rise after earnings beat"},
        {"content": {"title": "Company raises guidance"}},
    ]
    mock_get_yfinance.return_value = yfinance

    articles = MarketDataClient().get_news("AAPL", limit=1)

    assert articles == [{"headline": "Shares rise after earnings beat", "url": None}]
    yfinance.Search.assert_called_once_with(
        "AAPL",
        max_results=1,
        news_count=1,
        lists_count=0,
        include_cb=False,
        recommended=0,
    )


@patch("api.market_data_client._get_yfinance")
def test_market_data_historical_metadata_identifies_source_and_freshness(
    mock_get_yfinance: MagicMock,
) -> None:
    yfinance = MagicMock()
    dates = pd.date_range("2026-11-25", periods=2, freq="D")
    yfinance.Ticker.return_value.history.return_value = pd.DataFrame(
        {
            "Open": [10.0, 11.0],
            "High": [12.0, 13.0],
            "Low": [9.0, 10.0],
            "Close": [11.0, 12.0],
            "Volume": [100.0, 120.0],
        },
        index=dates,
    )
    mock_get_yfinance.return_value = yfinance

    client = MarketDataClient()
    data = client.get_historical_data("TEST")

    assert len(data) == 2
    assert client.last_historical_metadata["source"] == "Yahoo Finance"
    assert client.last_historical_metadata["rows"] == 2
    assert client.last_historical_metadata["observed_through"].startswith("2026-11-26")
    assert client.last_historical_metadata["retrieved_at"]


@patch("api.news_client.MarketDataClient")
@patch("api.news_client.FinnhubClient")
def test_news_client_falls_back_to_yahoo_without_finnhub_key(
    mock_finnhub: MagicMock, mock_market_data: MagicMock
) -> None:
    mock_finnhub.return_value.get_news.side_effect = FinnhubAPIError("Finnhub API key non configurata.")
    mock_market_data.return_value.get_news.return_value = [{"headline": "Shares rise"}]

    articles, source = NewsClient().get_company_news("AAPL")

    assert articles == [{"headline": "Shares rise"}]
    assert source == "Yahoo Finance"
    mock_market_data.return_value.get_news.assert_called_once_with("AAPL", limit=10)


def test_mistral_requires_api_key() -> None:
    client = MistralClient(api_key=None)
    with pytest.raises(MistralAPIError):
        client.analyze_sentiment("test")


@patch("api.mistral_client.requests.Session.post")
def test_analyze_sentiment(mock_post: MagicMock, mistral_client: MistralClient) -> None:
    mock_post.return_value.json.return_value = {"choices": [{"message": {"content": "Positivo"}}]}
    mock_post.return_value.raise_for_status.return_value = None

    result = mistral_client.analyze_sentiment("Le azioni salgono")
    assert result == "Positivo"


@patch("api.mistral_client.requests.Session.post")
def test_estimate_investment_duration(mock_post: MagicMock, mistral_client: MistralClient) -> None:
    mock_post.return_value.json.return_value = {"choices": [{"message": {"content": "3-6 mesi"}}]}
    mock_post.return_value.raise_for_status.return_value = None

    result = mistral_client.estimate_investment_duration("AAPL", "medio termine", "media")
    assert "mesi" in result
