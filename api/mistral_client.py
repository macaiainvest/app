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
"""Client for the Mistral AI API (sentiment analysis, reports, Q&A, duration estimate)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import requests

from config.settings import MISTRAL_MODEL, settings
from utils.logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://api.mistral.ai/v1"

# Obvious placeholder values that must never be sent to the API (they only
# produce noisy 401 errors in the logs before the local fallback kicks in).
_PLACEHOLDER_TOKENS = ("dummy", "your-", "changeme", "placeholder", "xxx")


def _is_placeholder_key(key: str | None) -> bool:
    return not key or any(token in key.lower() for token in _PLACEHOLDER_TOKENS)


class MistralAPIError(Exception):
    """Raised when the Mistral API returns an error or invalid response."""


class MistralClient:
    """Thin wrapper around the Mistral AI chat completion API."""

    def __init__(self, api_key: Optional[str] = None, model: str = MISTRAL_MODEL, timeout: int = 30) -> None:
        self.api_key = api_key or settings.mistral_api_key
        self.model = model
        self.timeout = timeout
        self.session = requests.Session()

    def _chat(self, messages: List[Dict[str, str]], temperature: float = 0.3) -> str:
        if _is_placeholder_key(self.api_key):
            raise MistralAPIError("Mistral API key non configurata.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {"model": self.model, "messages": messages, "temperature": temperature}
        try:
            response = self.session.post(
                f"{BASE_URL}/chat/completions", json=payload, headers=headers, timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except requests.exceptions.RequestException as exc:
            logger.error("Mistral request failed: %s", exc)
            raise MistralAPIError(str(exc)) from exc
        except (KeyError, IndexError) as exc:
            logger.error("Unexpected Mistral response format: %s", exc)
            raise MistralAPIError("Risposta inattesa da Mistral AI.") from exc

    def analyze_sentiment(self, text: str) -> str:
        """Return a sentiment classification (positive/negative/neutral) with a brief motivation."""
        messages = [
            {
                "role": "system",
                "content": (
                    "Sei un analista finanziario. Analizza il sentiment del testo fornito "
                    "rispondendo con una classificazione (positivo/negativo/neutro) e una breve motivazione."
                ),
            },
            {"role": "user", "content": text},
        ]
        return self._chat(messages)

    def generate_report(self, data: Dict[str, Any]) -> str:
        """Generate a financial report summary from structured data."""
        messages = [
            {
                "role": "system",
                "content": "Sei un analista finanziario. Genera un report sintetico e professionale basato sui dati forniti.",
            },
            {"role": "user", "content": str(data)},
        ]
        return self._chat(messages)

    def answer_question(self, question: str, context: str = "") -> str:
        """Answer a specific market/stock related question, optionally using extra context."""
        messages = [
            {"role": "system", "content": "Sei un assistente esperto di mercati finanziari."},
            {"role": "user", "content": f"Contesto:\n{context}\n\nDomanda: {question}"},
        ]
        return self._chat(messages)

    def estimate_investment_duration(self, symbol: str, horizon: str, risk_tolerance: str) -> str:
        """Ask Mistral to suggest an optimal holding period given horizon and risk tolerance."""
        messages = [
            {
                "role": "system",
                "content": (
                    "Sei un consulente finanziario. Basandoti su simbolo, orizzonte temporale desiderato "
                    "e tolleranza al rischio, suggerisci un periodo di detenzione ottimale "
                    "(es. '3-6 mesi') con una breve spiegazione."
                ),
            },
            {
                "role": "user",
                "content": f"Simbolo: {symbol}\nOrizzonte temporale: {horizon}\nTolleranza al rischio: {risk_tolerance}",
            },
        ]
        return self._chat(messages)
