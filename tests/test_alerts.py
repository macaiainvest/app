"""Tests for deterministic market-price alert rules."""

import math

import pytest

from models.alerts import PriceAlertRule, crossed_threshold


def test_above_rule_triggers_only_on_upward_threshold_crossing() -> None:
    rule = PriceAlertRule("ACME", "above", 100)

    assert rule.is_triggered(99, 101)
    assert rule.is_triggered(100, 101)
    assert not rule.is_triggered(99, 100)
    assert crossed_threshold(rule, 99, 101)
    assert not crossed_threshold(rule, 101, 105)


def test_alert_does_not_repeat_while_price_remains_on_triggered_side() -> None:
    rule = PriceAlertRule("ACME", "above", 100)

    assert rule.is_triggered(99, 101)
    assert not rule.is_triggered(101, 105)


def test_above_rule_ignores_reverse_crossing_and_can_trigger_after_recrossing() -> None:
    rule = PriceAlertRule("ACME", "above", 100)

    assert not rule.is_triggered(101, 99)
    assert rule.is_triggered(99, 102)


def test_below_rule_triggers_only_on_downward_threshold_crossing() -> None:
    rule = PriceAlertRule("ACME", "below", 100)

    assert rule.is_triggered(101, 99)
    assert rule.is_triggered(100, 99)
    assert not rule.is_triggered(101, 100)
    assert not rule.is_triggered(99, 95)


@pytest.mark.parametrize(
    ("symbol", "direction", "threshold"),
    [
        (" ", "above", 100),
        ("ACME", "sideways", 100),
        ("ACME", "above", 0),
        ("ACME", "above", -1),
        ("ACME", "above", math.inf),
        ("ACME", "above", math.nan),
        ("ACME", "above", True),
    ],
)
def test_rule_rejects_invalid_configuration(
    symbol: str, direction: str, threshold: float
) -> None:
    with pytest.raises(ValueError):
        PriceAlertRule(symbol, direction, threshold)


@pytest.mark.parametrize("price", [0, -1, math.inf, math.nan, True])
def test_rule_rejects_invalid_quote_values(price: float) -> None:
    rule = PriceAlertRule("ACME", "above", 100)

    with pytest.raises(ValueError):
        rule.is_triggered(99, price)


@pytest.mark.parametrize(
    ("previous_price", "current_price"),
    [(None, 101), (99, None), (None, None)],
)
def test_missing_quote_data_does_not_trigger(
    previous_price: float | None, current_price: float | None
) -> None:
    rule = PriceAlertRule("ACME", "above", 100)

    assert not rule.is_triggered(previous_price, current_price)
