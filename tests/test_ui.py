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
"""Unit tests for UI components (requires a Qt platform, uses offscreen mode)."""

from __future__ import annotations

import calendar
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication

from ui.dialogs.language_dialog import LanguageDialog
from ui.dialogs.settings_dialog import SettingsDialog
from ui.dialogs.simulation_dialog import SimulationDialog
from ui.dialogs.backtest_dialog import BacktestDialog
from ui.dialogs.calendar_dialog import CalendarDialog
from ui.dialogs.alerts_dialog import AlertsDialog
from ui.dialogs.sentiment_dashboard_dialog import SentimentDashboardDialog


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance() or QApplication([])
    return app


def test_settings_dialog_creation(qapp: QApplication) -> None:
    dialog = SettingsDialog()
    assert dialog.windowTitle()
    assert dialog.finnhub_edit is not None
    assert dialog.mistral_edit is not None


def test_language_dialog_default_selection(qapp: QApplication) -> None:
    dialog = LanguageDialog()
    assert dialog.selected_language() in ("it", "en", "fr")


def test_language_selection_persists_and_updates_current_language(qapp: QApplication) -> None:
    from config.settings import settings
    from config.translations.i18n import get_current_language, set_current_language, tr

    previous = settings.language
    try:
        settings.set_language("fr")
        set_current_language(settings.language)
        assert get_current_language() == "fr"
        assert tr("menu.tools.language") == "Changer de langue"
        assert settings.language == "fr"
    finally:
        settings.set_language(previous)
        set_current_language(previous)


def test_settings_dialog_save_updates_fields(qapp: QApplication, monkeypatch: pytest.MonkeyPatch) -> None:
    from config.settings import settings

    dialog = SettingsDialog()
    dialog.finnhub_edit.setText("dummy-finnhub-key")
    dialog.mistral_edit.setText("dummy-mistral-key")
    saved = {}
    monkeypatch.setattr(settings, "set_finnhub_api_key", lambda value: saved.update(finnhub=value))
    monkeypatch.setattr(settings, "set_mistral_api_key", lambda value: saved.update(mistral=value))

    dialog._save()
    assert dialog.result() == 1
    assert saved == {"finnhub": "dummy-finnhub-key", "mistral": "dummy-mistral-key"}


def test_settings_dialog_shows_provider_fallbacks_and_can_reveal_tokens(qapp: QApplication) -> None:
    from config.translations.i18n import tr

    dialog = SettingsDialog()
    dialog.finnhub_edit.clear()
    dialog.mistral_edit.clear()
    assert tr("settings.finnhub.fallback") in dialog.provider_status.text()
    assert tr("settings.mistral.fallback") in dialog.provider_status.text()

    dialog.finnhub_edit.setText("finnhub-token")
    dialog.mistral_edit.setText("mistral-token")
    assert tr("settings.finnhub.configured") in dialog.provider_status.text()
    assert tr("settings.mistral.configured") in dialog.provider_status.text()

    dialog.finnhub_toggle.click()
    dialog.mistral_toggle.click()
    from PyQt6.QtWidgets import QLineEdit

    assert dialog.finnhub_edit.echoMode() == QLineEdit.EchoMode.Normal
    assert dialog.mistral_edit.echoMode() == QLineEdit.EchoMode.Normal


def test_simulation_dialog_creation(qapp: QApplication) -> None:
    dialog = SimulationDialog()
    assert dialog.selected_scenario() in {
        "Mercato normale",
        "Mercato rialzista",
        "Mercato ribassista",
        "Shock di mercato",
    }
    assert dialog.selected_horizon() > 0
    assert dialog.selected_simulations() >= 100


def test_backtest_dialog_creation(qapp: QApplication) -> None:
    dialog = BacktestDialog()
    assert dialog.selected_horizon() == 10
    assert dialog.selected_step() == 10
    assert dialog.selected_transaction_cost_bps() == 0.0
    dialog.horizon_spin.setValue(30)
    assert dialog.selected_step() >= dialog.selected_horizon()


def test_calendar_dialog_fetches_month_and_filters_results(
    qapp: QApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    from api.finnhub_client import FinnhubClient

    requested = {}

    def economic_calendar(_client, from_date, to_date):
        requested["range"] = (from_date, to_date)
        return {
            "economicCalendar": [
                {"date": "2026-11-02", "event": "Inflation report", "country": "US"},
                {"date": "2026-11-05", "event": "Employment report", "country": "US"},
            ]
        }

    monkeypatch.setattr(FinnhubClient, "get_economic_calendar", economic_calendar)
    dialog = CalendarDialog()
    start, end = requested["range"]
    assert start.day == 1
    assert end.day == calendar.monthrange(start.year, start.month)[1]
    assert dialog.table.rowCount() == 2

    dialog.symbol_filter.setText("inflation")
    assert dialog.table.rowCount() == 1
    assert dialog.table.item(0, 3).text() == "Inflation report"


def test_sentiment_dashboard_shows_saved_history_and_sources(
    qapp: QApplication, tmp_path
) -> None:
    from config.translations.i18n import tr
    from data.database import Database

    database = Database(tmp_path / "sentiment.db")
    database.save_analysis_result("AAPL", "sentiment", "Fonte notizie: Yahoo Finance — analisi locale\nSentiment positivo")
    database.save_analysis_result("AAPL", "sentiment", "Fonte notizie: Finnhub — Mistral AI\nSentiment neutro")
    database.save_analysis_result("MSFT", "sentiment", "Sentiment negativo")

    dialog = SentimentDashboardDialog(database)

    assert dialog.table.rowCount() == 3
    sources = {
        dialog.table.item(row, 1).text()
        for row in range(dialog.table.rowCount())
    }
    assert sources == {"Finnhub", "Yahoo Finance", tr("sentiment.dashboard.unspecified")}


def test_alerts_dialog_persists_configured_price_threshold(qapp: QApplication, tmp_path) -> None:
    from data.database import Database

    database = Database(tmp_path / "alerts-ui.db")
    dialog = AlertsDialog(database, "AAPL")
    dialog.threshold_spin.setValue(205.5)
    dialog.direction_combo.setCurrentIndex(0)
    dialog._add_alert()

    alerts = database.load_price_alerts()
    assert len(alerts) == 1
    assert alerts.iloc[0]["symbol"] == "AAPL"
    assert alerts.iloc[0]["direction"] == "above"
    assert alerts.iloc[0]["threshold"] == 205.5


def test_theme_stylesheets_include_keyboard_focus_state() -> None:
    from ui.styles import stylesheet_for_theme

    assert "QPushButton:focus" in stylesheet_for_theme("dark")
    assert stylesheet_for_theme("light")
    with pytest.raises(ValueError, match="Unsupported theme"):
        stylesheet_for_theme("system")


def test_chart_canvas_changes_figure_and_axes_theme(qapp: QApplication) -> None:
    from ui.charts import ChartCanvas

    chart = ChartCanvas()
    chart.set_theme("dark")
    assert chart.figure.get_facecolor()[:3] == (23 / 255, 27 / 255, 34 / 255)
    assert chart.axes.get_facecolor()[:3] == (23 / 255, 27 / 255, 34 / 255)
    chart.set_theme("light")
    assert chart.figure.get_facecolor()[:3] == (1.0, 1.0, 1.0)


def test_new_features_have_all_supported_translations() -> None:
    from config.translations.i18n import TRANSLATIONS

    for key in (
        "theme.dark",
        "calendar.dividends",
        "sentiment.dashboard.title",
        "alerts.refresh_hint",
        "portfolio.summary",
        "forecast.reliability_notice",
    ):
        assert set(TRANSLATIONS[key]) == {"it", "en", "fr"}


def test_about_text_shows_version_author_and_license() -> None:
    from config.settings import APP_AUTHOR, APP_VERSION
    from config.translations.i18n import tr

    text = tr("about.text", language="it", author=APP_AUTHOR, version=APP_VERSION)
    assert APP_VERSION == "2.1.0"
    assert APP_AUTHOR in text
    assert "GPL-3.0-or-later" in text
