"""Deterministic market-price alert rules."""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real


def _positive_finite_value(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite positive number")

    try:
        numeric_value = float(value)
    except (OverflowError, ValueError):
        raise ValueError(f"{name} must be a finite positive number") from None

    if not math.isfinite(numeric_value) or numeric_value <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return numeric_value


@dataclass(frozen=True)
class PriceAlertRule:
    """A price threshold rule that triggers only when the threshold is crossed."""

    symbol: str
    direction: str
    threshold: float

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise ValueError("symbol must be a non-empty string")
        if self.direction not in {"above", "below"}:
            raise ValueError("direction must be 'above' or 'below'")

        object.__setattr__(self, "symbol", self.symbol.strip())
        object.__setattr__(
            self, "threshold", _positive_finite_value(self.threshold, "threshold")
        )

    def is_triggered(
        self,
        previous_price: float | None,
        current_price: float | None,
    ) -> bool:
        """Return whether these quotes cross the rule's threshold in its direction.

        Missing quotes do not trigger. For an ``above`` rule, price must move
        from at-or-below the threshold to above it; ``below`` is the inverse.
        """
        return crossed_threshold(self, previous_price, current_price)


def crossed_threshold(
    rule: PriceAlertRule,
    previous_price: float | None,
    current_price: float | None,
) -> bool:
    """Return whether two quotes cross an alert rule's threshold.

    Missing quotes do not trigger. For an ``above`` rule, price must move
    from at-or-below the threshold to above it; ``below`` is the inverse.
    """
    if not isinstance(rule, PriceAlertRule):
        raise TypeError("rule must be a PriceAlertRule")
    if previous_price is None or current_price is None:
        return False

    previous = _positive_finite_value(previous_price, "previous_price")
    current = _positive_finite_value(current_price, "current_price")
    if rule.direction == "above":
        return previous <= rule.threshold < current
    return previous >= rule.threshold > current
