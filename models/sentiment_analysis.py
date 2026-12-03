# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Credential-free, multilingual keyword sentiment for financial headlines."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

POSITIVE_TERMS = frozenset(
    {
        "beat", "beats", "growth", "gain", "gains", "profit", "profits", "rise", "rises", "surge",
        "strong", "upgrade", "upgraded", "record", "outperform", "bullish", "positive", "dividend",
        "crescita", "utile", "utili", "guadagno", "guadagni", "rialzo", "crescere", "supera",
        "superano", "positivo", "positiva", "positivi", "positive", "forte", "record", "migliora", "miglioramento",
        "dividendo", "hausse", "benefice", "benefices", "croissance", "gain", "gains", "hausse",
        "solide", "surpasse", "positif", "positive", "progression", "rendement", "dividende",
    }
)
NEGATIVE_TERMS = frozenset(
    {
        "miss", "misses", "loss", "losses", "fall", "falls", "drop", "drops", "crash", "weak",
        "downgrade", "downgraded", "decline", "declines", "bankruptcy", "fraud", "bearish",
        "negative", "risk", "debt", "cut", "cuts", "perdita", "perdite", "calo", "crollo",
        "ribasso", "debole", "debolezza", "negativo", "negativa", "negativi", "rischio", "debito", "crisi",
        "taglio", "tagli", "fallimento", "bancarotta", "baisse", "perte", "pertes", "chute",
        "faible", "faiblesse", "negatif", "negative", "risque", "dette", "crise", "faillite",
        "deficit", "recul",
    }
)
NEGATORS = frozenset({"not", "no", "never", "without", "non", "pas", "sans", "ne"})


def _tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    ascii_text = "".join(char for char in normalized if not unicodedata.combining(char))
    return re.findall(r"[a-z0-9]+", ascii_text)


def analyze_headline_sentiment(headlines: Iterable[str]) -> str:
    """Classify headlines with a transparent lexicon when an AI API is unavailable."""
    titles = [headline.strip() for headline in headlines if headline and headline.strip()]
    if not titles:
        return "Nessun titolo disponibile per l'analisi del sentiment."

    positive = 0
    negative = 0
    for title in titles:
        words = _tokens(title)
        for index, word in enumerate(words):
            direction = 1 if word in POSITIVE_TERMS else -1 if word in NEGATIVE_TERMS else 0
            if direction == 0:
                continue
            if any(previous in NEGATORS for previous in words[max(0, index - 3) : index]):
                direction *= -1
            if direction > 0:
                positive += 1
            else:
                negative += 1

    evidence = positive + negative
    score = (positive - negative) / evidence if evidence else 0.0
    label = "positivo" if score > 0.1 else "negativo" if score < -0.1 else "neutro"
    return (
        f"Sentiment delle notizie: {label} ({score:+.0%}).\n"
        f"Titoli analizzati: {len(titles)}; termini favorevoli: {positive}; sfavorevoli: {negative}.\n"
        "Metodo: analisi locale a parole chiave finanziarie, non basata su AI."
    )
