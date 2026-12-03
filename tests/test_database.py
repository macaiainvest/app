from __future__ import annotations

from data.database import Database


def test_load_latest_analysis_results_returns_all_symbols_newest_first(tmp_path) -> None:
    database = Database(tmp_path / "test.db")
    database.save_analysis_result("AAPL", "sentiment", "positive from Yahoo Finance")
    database.save_analysis_result("MSFT", "sentiment", "negative from Finnhub")
    database.save_analysis_result("AAPL", "forecast", "unrelated")

    results = database.load_latest_analysis_results("sentiment")

    assert set(results["symbol"]) == {"AAPL", "MSFT"}
    assert list(results["analysis_type"].unique()) == ["sentiment"]
    assert results["created_at"].is_monotonic_decreasing


def test_price_alerts_persist_last_price_and_can_be_removed(tmp_path) -> None:
    database = Database(tmp_path / "alerts.db")
    alert_id = database.create_price_alert("AAPL", "above", 200.0)

    database.update_price_alert_last_price(alert_id, 199.5)
    alerts = database.load_price_alerts()

    assert len(alerts) == 1
    assert alerts.iloc[0]["symbol"] == "AAPL"
    assert alerts.iloc[0]["last_price"] == 199.5
    assert database.delete_price_alert(alert_id)
    assert database.load_price_alerts().empty
