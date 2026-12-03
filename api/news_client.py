# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Company-news source selection with a no-key Yahoo Finance fallback."""

from __future__ import annotations

from typing import Any

from api.finnhub_client import FinnhubAPIError, FinnhubClient
from api.market_data_client import MarketDataClient
from utils.logger import get_logger

logger = get_logger(__name__)


class NewsClient:
    """Fetch company news from Finnhub, falling back to Yahoo Finance."""

    def get_company_news(self, symbol: str, limit: int = 10) -> tuple[list[dict[str, Any]], str]:
        try:
            articles = FinnhubClient().get_news(symbol=symbol)
            if articles:
                return articles[:limit], "Finnhub"
        except FinnhubAPIError as exc:
            logger.info("Finnhub non disponibile per %s, provo Yahoo Finance: %s", symbol, exc)

        return MarketDataClient().get_news(symbol, limit=limit), "Yahoo Finance"
