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
"""Main application window: menus, asset selection, charts and analysis actions."""

from __future__ import annotations

import webbrowser

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from api.market_data_client import MarketDataClient, MarketDataError
from api.mistral_client import MistralAPIError, MistralClient
from api.news_client import NewsClient
from config.settings import APP_AUTHOR, APP_NAME, APP_VERSION, settings
from config.translations.i18n import set_current_language, tr
from data.database import Database
from models.investment_duration import estimate_investment_duration
from ui.charts import ChartCanvas
from ui.dialogs.analysis_dialog import AnalysisDialog
from ui.dialogs.alerts_dialog import AlertsDialog
from ui.dialogs.backtest_dialog import BacktestDialog
from ui.dialogs.calendar_dialog import CalendarDialog
from ui.dialogs.export_dialog import ExportDialog
from ui.dialogs.investment_duration_dialog import InvestmentDurationDialog
from ui.dialogs.language_dialog import LanguageDialog
from ui.dialogs.markdown_viewer_dialog import MarkdownViewerDialog
from ui.dialogs.portfolio_analysis_dialog import PortfolioAnalysisDialog
from ui.dialogs.settings_dialog import SettingsDialog
from ui.dialogs.sentiment_dashboard_dialog import SentimentDashboardDialog
from ui.dialogs.simulation_dialog import SimulationDialog
from ui.styles import stylesheet_for_theme
from ui.widgets.watchlist_panel import WatchlistPanel
from utils.error_handler import safe_slot
from utils.helpers import dataframe_to_csv, dataframe_to_json
from utils.logger import get_logger
from utils.paths import get_resource_dir

logger = get_logger(__name__)

LOGO_PATH = get_resource_dir() / "logo.svg"
LICENSE_PATH = get_resource_dir() / "LICENSE"


class MainWindow(QMainWindow):
    """MacaiaInvest's main application window."""

    def __init__(self) -> None:
        super().__init__()
        set_current_language(settings.language)
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.resize(1280, 820)
        self.setStyleSheet(stylesheet_for_theme(settings.theme))

        self.db = Database()
        self.current_symbol: str | None = None
        self.current_data = None
        self.current_data_provenance: dict = {}
        self._historical_cache: dict[str, pd.DataFrame] = {}

        self._build_ui()
        self._build_menu()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 10, 12, 10)
        main_layout.setSpacing(10)

        header = QWidget()
        header.setObjectName("appHeader")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(14, 10, 14, 10)
        header_layout.setSpacing(8)

        title_row = QHBoxLayout()
        title = QLabel("MacaiaInvest")
        title.setObjectName("appTitle")
        title_row.addWidget(title)
        title_row.addStretch()
        self.selected_symbol_label = QLabel(tr("label.no_symbol_selected"))
        self.selected_symbol_label.setObjectName("selectedAsset")
        title_row.addWidget(self.selected_symbol_label)
        header_layout.addLayout(title_row)

        button_row = QHBoxLayout()
        button_row.setSpacing(7)
        self.load_button = QPushButton(tr("button.load_data"))
        self.load_button.setProperty("role", "primary")
        self.load_button.clicked.connect(self._load_data)
        button_row.addWidget(self.load_button)

        self.sentiment_button = QPushButton(tr("button.sentiment"))
        self.sentiment_button.clicked.connect(self._analyze_sentiment)
        button_row.addWidget(self.sentiment_button)

        self.forecast_button = QPushButton(tr("button.forecast"))
        self.forecast_button.clicked.connect(self._run_forecast)
        button_row.addWidget(self.forecast_button)

        self.duration_button = QPushButton(tr("button.duration"))
        self.duration_button.clicked.connect(self._estimate_duration)
        button_row.addWidget(self.duration_button)

        self.export_button = QPushButton(tr("button.export"))
        self.export_button.clicked.connect(self._export_data)
        button_row.addWidget(self.export_button)
        button_row.addStretch()
        header_layout.addLayout(button_row)
        main_layout.addWidget(header)

        main_splitter = QSplitter(Qt.Orientation.Vertical)

        self.watchlist = WatchlistPanel(self)
        watchlist_card = QWidget()
        watchlist_card.setObjectName("watchlistCard")
        watchlist_layout = QVBoxLayout(watchlist_card)
        watchlist_layout.setContentsMargins(0, 0, 0, 0)
        watchlist_layout.addWidget(self.watchlist)
        main_splitter.addWidget(watchlist_card)
        self.watchlist.symbol_selected.connect(self._on_watchlist_symbol_selected)
        self.watchlist.forecast_days_changed.connect(self._on_forecast_days_changed)
        self.watchlist.historical_data_ready.connect(self._on_watchlist_historical_data)
        self.watchlist.quotes_updated.connect(self._check_price_alerts)

        chart_container = QWidget()
        chart_container.setObjectName("chartCard")
        chart_layout = QVBoxLayout(chart_container)
        chart_layout.setContentsMargins(10, 8, 10, 8)

        self.chart_canvas = ChartCanvas(self)
        self.chart_canvas.set_theme(settings.theme)
        chart_layout.addWidget(self.chart_canvas.create_toolbar(chart_container))
        chart_layout.addWidget(self.chart_canvas)

        chart_splitter = QSplitter(Qt.Orientation.Vertical)
        chart_splitter.addWidget(chart_container)

        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        chart_splitter.addWidget(self.text_area)
        chart_splitter.setSizes([500, 150])

        main_splitter.addWidget(chart_splitter)
        main_splitter.setSizes([400, 400])

        main_layout.addWidget(main_splitter)

        self.status_label = QLabel(tr("status.ready"))
        self.status_label.setObjectName("statusLabel")
        main_layout.addWidget(self.status_label)

    def _build_menu(self) -> None:
        menubar = self.menuBar()
        menubar.clear()

        file_menu = menubar.addMenu(tr("menu.file"))
        file_menu.addAction(tr("menu.file.open"))
        file_menu.addAction(tr("menu.file.save"))
        file_menu.addSeparator()
        exit_action = file_menu.addAction(tr("menu.file.exit"))
        exit_action.triggered.connect(self.close)

        analysis_menu = menubar.addMenu(tr("menu.analysis"))
        analysis_menu.addAction(tr("menu.analysis.historical")).triggered.connect(self._load_data)
        analysis_menu.addAction(tr("menu.analysis.forecast")).triggered.connect(self._run_forecast)
        analysis_menu.addAction(tr("menu.analysis.sentiment")).triggered.connect(self._analyze_sentiment)
        analysis_menu.addAction(tr("menu.analysis.sentiment_dashboard")).triggered.connect(self._open_sentiment_dashboard)
        analysis_menu.addAction(tr("menu.analysis.duration")).triggered.connect(self._estimate_duration)
        analysis_menu.addAction(tr("menu.analysis.portfolio")).triggered.connect(self._run_portfolio_analysis)
        analysis_menu.addAction(tr("menu.analysis.scenario")).triggered.connect(self._simulate_scenario)
        analysis_menu.addAction(tr("menu.analysis.backtest")).triggered.connect(self._run_backtest)
        analysis_menu.addAction(tr("menu.analysis.calendar")).triggered.connect(self._open_calendar)
        analysis_menu.addAction(tr("menu.analysis.nash")).triggered.connect(self._run_nash_analysis)

        tools_menu = menubar.addMenu(tr("menu.tools"))
        tools_menu.addAction(tr("menu.tools.settings")).triggered.connect(self._open_settings)
        tools_menu.addAction(tr("menu.tools.alerts")).triggered.connect(self._open_alerts)
        theme_menu = tools_menu.addMenu(tr("menu.tools.theme"))
        self._theme_actions = {}
        for theme in ("light", "dark"):
            action = theme_menu.addAction(tr(f"theme.{theme}"))
            action.setCheckable(True)
            action.setChecked(theme == settings.theme)
            action.triggered.connect(lambda checked=False, selected=theme: self._apply_theme(selected))
            self._theme_actions[theme] = action
        language_menu = tools_menu.addMenu(tr("menu.tools.language"))
        language_names = {"it": "Italiano", "en": "English", "fr": "Français"}
        self._language_actions = {}
        for code in ("it", "en", "fr"):
            action = language_menu.addAction(language_names[code])
            action.setCheckable(True)
            action.setChecked(code == settings.language)
            action.triggered.connect(lambda checked=False, selected=code: self._apply_language(selected))
            self._language_actions[code] = action
        tools_menu.addSeparator()
        tools_menu.addAction(tr("language.title")).triggered.connect(self._open_language_dialog)

        help_menu = menubar.addMenu(tr("menu.help"))
        help_menu.addAction(tr("menu.help.guide")).triggered.connect(self._show_guide)
        help_menu.addAction(tr("menu.help.about")).triggered.connect(self._show_about)
        help_menu.addAction(tr("menu.help.license")).triggered.connect(self._show_license)

    def _apply_language(self, language: str) -> None:
        """Persist and apply a language immediately without restarting."""
        settings.set_language(language)
        set_current_language(language)
        self._retranslate_ui()

    def _apply_theme(self, theme: str) -> None:
        settings.set_theme(theme)
        self.setStyleSheet(stylesheet_for_theme(theme))
        self.chart_canvas.set_theme(theme)
        for name, action in self._theme_actions.items():
            action.setChecked(name == theme)

    @safe_slot
    def _open_alerts(self) -> None:
        AlertsDialog(self.db, self.current_symbol, self).exec()

    def _check_price_alerts(self, quotes: dict) -> None:
        messages = []
        try:
            from models.alerts import PriceAlertRule, crossed_threshold

            for alert in self.db.load_price_alerts().itertuples(index=False):
                quote = quotes.get(str(alert.symbol).upper())
                if not quote or quote.get("current_price") is None:
                    continue
                current_price = float(quote["current_price"])
                previous_price = alert.last_price
                if previous_price is not None and pd.notna(previous_price):
                    rule = PriceAlertRule(str(alert.symbol), str(alert.direction), float(alert.threshold))
                    if crossed_threshold(rule, float(previous_price), current_price):
                        messages.append(
                            tr(
                                "alerts.triggered",
                                symbol=rule.symbol,
                                price=current_price,
                                threshold=rule.threshold,
                            )
                        )
                self.db.update_price_alert_last_price(int(alert.id), current_price)
        except Exception as exc:
            logger.exception("Price alerts could not be checked")
            self.status_label.setText(tr("status.error", error=str(exc)))
            return
        if messages:
            QMessageBox.information(self, tr("alerts.title"), "\n".join(messages))

    def _retranslate_ui(self) -> None:
        self.load_button.setText(tr("button.load_data"))
        self.sentiment_button.setText(tr("button.sentiment"))
        self.forecast_button.setText(tr("button.forecast"))
        self.duration_button.setText(tr("button.duration"))
        self.export_button.setText(tr("button.export"))
        self.watchlist.retranslate()
        self._build_menu()

    # ---------------------------------------------------------- selection
    def _on_watchlist_symbol_selected(self, symbol: str, name: str) -> None:
        self._set_selected_symbol(symbol, name)
        self._load_data()

    def _set_selected_symbol(self, symbol: str, name: str) -> None:
        self._picked_symbol = symbol
        self.selected_symbol_label.setText(f"{symbol} — {name}" if name else symbol)

    def _selected_symbol(self) -> str | None:
        return getattr(self, "_picked_symbol", None)

    def _update_watchlist_rating(self, symbol: str, df: pd.DataFrame) -> None:
        """Recompute the 1-5 rating and operational suggestion for a symbol using the current forecast horizon."""
        try:
            from models.technical_analysis import rate_investment, suggestion_for_rating

            rating, _ = rate_investment(df, forecast_days=self.watchlist.forecast_days())
            self.watchlist.set_rating(symbol, rating, suggestion_for_rating(rating))
        except Exception:  # noqa: BLE001 - rating is a bonus, never block data loading
            logger.exception("Rating computation failed for %s", symbol)

    def _on_forecast_days_changed(self, _days: int) -> None:
        """Refresh ratings/suggestions for every symbol already loaded, using the new forecast horizon."""
        for symbol, df in self._historical_cache.items():
            self._update_watchlist_rating(symbol, df)

    def _on_watchlist_historical_data(self, symbol: str, df: pd.DataFrame) -> None:
        """Cache historical data fetched by the watchlist's rate-limited background refresh
        and recompute its rating/suggestion, same as when the row is loaded individually."""
        self._historical_cache[symbol] = df
        self._update_watchlist_rating(symbol, df)

    # ------------------------------------------------------------ actions
    @safe_slot
    def _load_data(self) -> None:
        symbol = self._selected_symbol()
        if not symbol:
            QMessageBox.warning(self, tr("app.title"), "Seleziona prima un simbolo.")
            return

        self.status_label.setText(tr("status.loading", symbol=symbol))
        try:
            client = MarketDataClient()
            df = client.get_historical_data(symbol)
            self.current_symbol = symbol
            self.current_data = df
            self.current_data_provenance = client.last_historical_metadata or {}
            self._historical_cache[symbol] = df
            self.db.save_stock_data(symbol, df)
            self.chart_canvas.plot_historical(df, symbol)
            self._update_watchlist_rating(symbol, df)
            metadata = self.current_data_provenance
            if metadata:
                self.status_label.setText(
                    tr(
                        "status.loaded_provenance",
                        symbol=symbol,
                        source=metadata["source"],
                        observed=metadata["observed_through"],
                        retrieved=metadata["retrieved_at"],
                        rows=metadata["rows"],
                    )
                )
            else:
                self.status_label.setText(tr("status.loaded", symbol=symbol))
        except MarketDataError as exc:
            self.status_label.setText(tr("status.error", error=str(exc)))
            QMessageBox.critical(self, tr("app.title"), str(exc))
        except Exception as exc:  # noqa: BLE001 - e.g. database or chart rendering failures
            logger.exception("Load data failed")
            self.status_label.setText(tr("status.error", error=str(exc)))
            QMessageBox.critical(self, tr("app.title"), str(exc))

    @safe_slot
    def _analyze_sentiment(self) -> None:
        symbol = self.current_symbol or self._selected_symbol()
        if not symbol:
            QMessageBox.warning(self, tr("app.title"), "Seleziona prima un simbolo.")
            return

        try:
            news, news_source = NewsClient().get_company_news(symbol)
        except MarketDataError as exc:
            logger.warning("Notizie non disponibili per %s: %s", symbol, exc)
            result = (
                f"Notizie non disponibili ({exc}).\n"
                "Analisi tecnica di ripiego basata sui prezzi:\n\n"
                f"{self._fallback_sentiment(symbol)}"
            )
        else:
            headlines = [item.get("headline", "") for item in news[:10] if item.get("headline")]
            if not headlines:
                result = (
                    f"Nessuna notizia recente trovata per {symbol} tramite {news_source}.\n"
                    "Analisi tecnica di ripiego basata sui prezzi:\n\n"
                    f"{self._fallback_sentiment(symbol)}"
                )
            else:
                try:
                    analysis = MistralClient().analyze_sentiment("\n".join(headlines))
                    method = "Mistral AI"
                except MistralAPIError as exc:
                    logger.info("Mistral non disponibile, uso il classificatore locale: %s", exc)
                    from models.sentiment_analysis import analyze_headline_sentiment

                    analysis = analyze_headline_sentiment(headlines)
                    method = "analisi locale"
                result = f"Fonte notizie: {news_source} — {method}\n\n{analysis}"

        self.text_area.setPlainText(result)
        self.db.save_analysis_result(symbol, "sentiment", result)

    def _fallback_sentiment(self, symbol: str) -> str:
        """Rule-based sentiment derived from recent price action, used when the news/AI APIs are unavailable."""
        df = self.current_data
        if df is None or df.empty:
            return "Nessun dato disponibile per stimare il sentiment."
        from models.technical_analysis import generate_trade_signal, rate_investment

        trade_signal = generate_trade_signal(df)
        rating, explanation = rate_investment(df, forecast_days=self.watchlist.forecast_days())
        sentiment = "positivo" if rating >= 4 else "negativo" if rating <= 2 else "neutro"
        return (
            f"Sentiment stimato: {sentiment} (valutazione {rating:.1f}/5).\n"
            f"{explanation}\nSegnale operativo: {trade_signal.action} — {trade_signal.reason}"
        )

    @safe_slot
    def _open_sentiment_dashboard(self) -> None:
        SentimentDashboardDialog(self.db, self).exec()

    @safe_slot
    def _run_forecast(self) -> None:
        if self.current_data is None:
            QMessageBox.warning(self, tr("app.title"), "Carica prima i dati storici.")
            return

        dialog = AnalysisDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        model_name = dialog.selected_model()
        period = dialog.selected_period()

        from models.calibration import calibrate_for_period

        calibration = calibrate_for_period(self.current_data, period, "Macaia" if model_name == "Macaia Fusion" else model_name)
        score_note = (
            f"; punteggio di calibrazione: {calibration.score:.4g} "
            "(metrica specifica del modello)"
            if calibration.score is not None
            else ""
        )
        calib_note = (
            f"[Taratura {calibration.horizon} termine, {calibration.window_rows} osservazioni, "
            f"parametri: {calibration.params}{score_note}]"
        )
        if calibration.notes:
            calib_note += f" ({calibration.notes})"

        try:
            if model_name == "Macaia Fusion":
                from models.meta_model import FusionReport, MacaiaFusionModel

                fusion = MacaiaFusionModel(
                    horizon_days=min(period, 30),
                    decision_threshold=float(calibration.params.get("decision_threshold", 0.15)),
                    drift_halflife=calibration.params.get("drift_halflife", 20),
                    arima_order=tuple(calibration.params.get("arima_order", (1, 1, 0))),
                )
                # La taratura ha gia' eseguito il backtest walk-forward sulla finestra
                # tarata: riusarlo evita di ripetere un calcolo lungo con parametri identici.
                report = calibration.artifact if isinstance(calibration.artifact, FusionReport) else fusion.analyze(self.current_data)
                forecast_df = fusion.forecast_frame(self.current_data, steps=period)
                self.chart_canvas.plot_forecast(self.current_data, forecast_df, self.current_symbol or "")
                self.text_area.setPlainText(f"{report.to_text()}\n\n{calib_note}")
                self.db.save_analysis_result(self.current_symbol or "", "macaia_fusion", report.to_text())
            elif model_name == "ARIMA":
                from models.technical_analysis import evaluate_forecast_recommendation
                from models.time_series.arima_model import ArimaModel

                order = calibration.params.get("order", (5, 1, 0))
                forecast_df = ArimaModel(order=order).predict_from_dataframe(self.current_data, steps=period)
                self.chart_canvas.plot_forecast(self.current_data, forecast_df, self.current_symbol or "")
                current_price = float(self.current_data["close"].iloc[-1])
                recommendation = evaluate_forecast_recommendation(
                    current_price, forecast_df["date"], forecast_df["forecast"]
                )
                self.text_area.setPlainText(f"{calib_note}\n\n{recommendation}")
            elif model_name == "Prophet":
                from models.technical_analysis import evaluate_forecast_recommendation
                from models.time_series.prophet_model import ProphetModel

                model = ProphetModel().fit(self.current_data)
                forecast_df = model.forecast(periods=period)
                self.chart_canvas.plot_forecast(self.current_data, forecast_df, self.current_symbol or "")
                current_price = float(self.current_data["close"].iloc[-1])
                recommendation = evaluate_forecast_recommendation(
                    current_price, forecast_df["date"], forecast_df["forecast"]
                )
                self.text_area.setPlainText(f"{calib_note}\n\n{recommendation}")
            elif model_name == "XGBoost":
                from models.classification.xgboost_model import XGBoostModel

                params = dict(calibration.params)
                label_horizon = params.pop("label_horizon", 5)
                signal = (
                    XGBoostModel(label_horizon=label_horizon, **params)
                    .fit(self.current_data)
                    .predict_signal(self.current_data)
                )
                self.text_area.setPlainText(f"Segnale XGBoost: {signal}\n{calib_note}")
            elif model_name == "Ensemble":
                from models.technical_analysis import evaluate_forecast_recommendation
                from models.time_series.ensemble_model import EnsembleForecastModel

                params = calibration.params if calibration.params else {}
                lstm_params = params.get("lstm_params")
                ensemble = EnsembleForecastModel(
                    arima_order=tuple(params.get("arima_order", (2, 1, 0))),
                    lstm_params=lstm_params,
                ).fit(self.current_data)
                result = ensemble.forecast(steps=period)
                self.chart_canvas.plot_forecast(self.current_data, result.forecast, self.current_symbol or "")
                current_price = float(self.current_data["close"].iloc[-1])
                recommendation = evaluate_forecast_recommendation(
                    current_price, result.forecast["date"], result.forecast["forecast"]
                )
                self.text_area.setPlainText(
                    f"Previsione ensemble\n{result.notes}\n\n{recommendation}\n\n{calib_note}"
                )
            elif model_name == "Monte Carlo":
                from models.simulation.monte_carlo import MonteCarloSimulator

                num_simulations = calibration.params.get("num_simulations", 1000)
                simulator = MonteCarloSimulator(num_simulations=num_simulations, num_days=period)
                analysis = simulator.analysis(self.current_data)
                last_date = pd.Timestamp(self.current_data["date"].iloc[-1])
                future_dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=period)
                frame = pd.DataFrame(
                    {
                        "date": future_dates,
                        "forecast": analysis["median_path"],
                        "lower": analysis["lower_path"],
                        "upper": analysis["upper_path"],
                    }
                )
                self.chart_canvas.plot_forecast(self.current_data, frame, self.current_symbol or "")
                summary = (
                    f"Monte Carlo: {num_simulations} simulazioni\n"
                    f"Prezzo finale mediano: {analysis['median_final_price']:.2f}\n"
                    f"Intervallo 95% finale: {analysis['lower_final_price']:.2f} - {analysis['upper_final_price']:.2f}\n"
                    f"Probabilità di guadagno: {analysis['probability_gain']:.1%}\n"
                    f"Probabilità di perdita: {analysis['probability_loss']:.1%}\n"
                    f"VaR (return percentile 5%): {analysis['value_at_risk']:+.1%}"
                )
                self.text_area.setPlainText(f"{summary}\n{calib_note}")
            elif model_name == "GARCH":
                from models.simulation.garch_model import GarchModel

                p, q = calibration.params.get("p", 1), calibration.params.get("q", 1)
                dist = calibration.params.get("dist", "normal")
                vol = GarchModel(p=p, q=q, dist=dist).fit(self.current_data).forecast_volatility(horizon=min(period, 30))
                self.text_area.setPlainText(f"Volatilità prevista:\n{vol.to_string()}\n{calib_note}")
            else:
                from models.technical_analysis import evaluate_forecast_recommendation
                from models.time_series.lstm_model import LSTMModel, tensorflow_available

                if not tensorflow_available():
                    # tensorflow non installabile su questa versione di Python:
                    # ripiega sull'ensemble invece di mostrare un errore criptico.
                    from models.time_series.ensemble_model import EnsembleForecastModel

                    result = EnsembleForecastModel().fit(self.current_data).forecast(steps=period)
                    forecast_df = result.forecast
                    self.chart_canvas.plot_forecast(self.current_data, forecast_df, self.current_symbol or "")
                    current_price = float(self.current_data["close"].iloc[-1])
                    recommendation = evaluate_forecast_recommendation(
                        current_price, forecast_df["date"], forecast_df["forecast"]
                    )
                    self.text_area.setPlainText(
                        "LSTM non disponibile (tensorflow non supportato da questa versione di Python): "
                        f"uso l'ensemble {result.notes}.\n\n{recommendation}"
                    )
                else:
                    lstm_params = {k: v for k, v in calibration.params.items() if k in ("lookback", "units", "epochs", "batch_size")}
                    predictions = LSTMModel(**lstm_params).fit(self.current_data["close"]).forecast(steps=period)
                    last_date = pd.Timestamp(self.current_data["date"].iloc[-1])
                    future_dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=len(predictions))
                    current_price = float(self.current_data["close"].iloc[-1])
                    recommendation = evaluate_forecast_recommendation(current_price, future_dates, predictions)
                    self.text_area.setPlainText(f"Previsioni LSTM: {predictions.tolist()}\n{calib_note}\n\n{recommendation}")

            from models.technical_analysis import generate_trade_signal, rate_investment

            trade_signal = generate_trade_signal(self.current_data)
            rating, rating_explanation = rate_investment(self.current_data, forecast_days=period)
            self.text_area.append(
                f"\nSegnale operativo: {trade_signal.action} — {trade_signal.reason}\n"
                f"Valutazione investimento: {rating:.1f}/5 — {rating_explanation}\n\n"
                f"{tr('forecast.reliability_notice')}"
            )
        except Exception as exc:  # noqa: BLE001 - surfaced to the user via dialog
            logger.exception("Forecast failed")
            QMessageBox.critical(self, tr("app.title"), str(exc))

    @safe_slot
    def _estimate_duration(self) -> None:
        dialog = InvestmentDurationDialog(self)

        def run_estimate() -> None:
            symbol = dialog.symbol() or self.current_symbol
            if not symbol:
                QMessageBox.warning(self, tr("app.title"), "Inserisci un simbolo.")
                return
            try:
                df = self.current_data
                if df is None or (self.current_symbol != symbol):
                    client = MarketDataClient()
                    df = client.get_historical_data(symbol)
                estimate = estimate_investment_duration(symbol, dialog.horizon(), dialog.risk_tolerance(), df)
                dialog.show_result(estimate.period, estimate.explanation)
                self.db.save_analysis_result(symbol, "duration", estimate.explanation)
            except Exception as exc:  # noqa: BLE001 - surfaced to the user via dialog
                logger.exception("Duration estimate failed")
                QMessageBox.critical(self, tr("app.title"), str(exc))

        dialog.run_button.clicked.connect(run_estimate)
        dialog.exec()

    @safe_slot
    def _simulate_scenario(self) -> None:
        if self.current_data is None:
            QMessageBox.warning(self, tr("app.title"), "Carica prima i dati storici.")
            return
        dialog = SimulationDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        from models.simulation.scenario_analysis import stress_scenario

        try:
            result = stress_scenario(
                self.current_data,
                name=dialog.selected_scenario(),
                num_days=dialog.selected_horizon(),
                num_simulations=dialog.selected_simulations(),
                drift_shift=dialog.selected_drift_shift(),
                volatility_multiplier=dialog.selected_volatility_multiplier(),
            )
            last_date = pd.Timestamp(self.current_data["date"].iloc[-1])
            dates = pd.bdate_range(start=last_date + pd.Timedelta(days=1), periods=dialog.selected_horizon())
            self.chart_canvas.plot_scenarios(dates, result, self.current_symbol or "")
            text = (
                f"Scenario: {result.name}\n"
                f"Rendimento finale medio: {result.mean_final_return:+.1%}\n"
                f"Intervallo 90% finale: {result.lower_final_return:+.1%} - {result.upper_final_return:+.1%}\n"
                f"Probabilità di guadagno: {result.probability_gain:.1%}\n"
                f"Probabilità di perdita: {result.probability_loss:.1%}\n"
                f"Drawdown massimo simulato: {result.max_drawdown:.1%}"
            )
            self.text_area.setPlainText(text)
            self.db.save_analysis_result(self.current_symbol or "", "scenario", text)
        except Exception as exc:  # noqa: BLE001 - surfaced to the user via dialog
            logger.exception("Scenario simulation failed")
            QMessageBox.critical(self, tr("app.title"), str(exc))

    @safe_slot
    def _run_portfolio_analysis(self) -> None:
        available = {
            symbol: frame
            for symbol, frame in self._historical_cache.items()
            if frame is not None and not frame.empty
        }
        if len(available) < 2:
            QMessageBox.warning(self, tr("app.title"), tr("portfolio.insufficient_assets"))
            return
        try:
            PortfolioAnalysisDialog(available, self).exec()
        except ValueError as exc:
            logger.info("Portfolio analysis unavailable: %s", exc)
            QMessageBox.warning(self, tr("app.title"), str(exc))
        except Exception as exc:
            logger.exception("Portfolio analysis failed")
            QMessageBox.critical(self, tr("app.title"), str(exc))

    @safe_slot
    def _run_backtest(self) -> None:
        if self.current_data is None:
            QMessageBox.warning(self, tr("app.title"), "Carica prima i dati storici.")
            return

        dialog = BacktestDialog(self)

        def run_backtest() -> None:
            from models.backtesting import walk_forward_backtest

            try:
                result = walk_forward_backtest(
                    self.current_data,
                    horizon=dialog.selected_horizon(),
                    step=dialog.selected_step(),
                    transaction_cost_bps=dialog.selected_transaction_cost_bps(),
                )
                text = (
                    "=== Backtest walk-forward del segnale tecnico ===\n"
                    f"Decisioni: {result.decisions}\n"
                    f"Win rate: {result.win_rate:.1%} ({result.wins}/{result.decisions})\n"
                    f"Rendimento medio per orizzonte: {result.mean_horizon_return:+.1%}\n"
                    f"Decisioni compra/vendi: {result.buy_decisions}/{result.sell_decisions}\n"
                    f"Rendimento totale netto: {result.total_return:+.1%}\n"
                    f"Benchmark compra e mantieni: {result.benchmark_return:+.1%}\n"
                    f"Rendimento annualizzato: {result.annualized_return:+.1%}\n"
                    f"Volatilità annualizzata: {result.annualized_volatility:.1%}\n"
                    f"Sharpe (tasso privo di rischio 0%): {result.sharpe_ratio:.2f}\n"
                    f"Drawdown massimo simulato: {result.max_drawdown:.1%}\n"
                    f"Costo di transazione: {result.transaction_cost_bps:.1f} bps per lato"
                )
                dialog.show_result(text)
                self.db.save_analysis_result(self.current_symbol or "", "backtest", text)
            except Exception as exc:  # noqa: BLE001 - surfaced inside the dialog
                logger.exception("Backtest failed")
                dialog.show_result(f"Backtest non disponibile: {exc}")

        dialog.run_button.clicked.connect(run_backtest)
        dialog.exec()

    @safe_slot
    def _open_calendar(self) -> None:
        CalendarDialog(self).exec()

    @safe_slot
    def _run_nash_analysis(self) -> None:
        if self.current_data is None:
            QMessageBox.warning(self, tr("app.title"), "Carica prima i dati storici.")
            return
        from models.calibration import calibrate_for_period
        from models.game_theory.nash_equilibrium import NashEquilibriumAnalyzer

        dialog = AnalysisDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        period = dialog.selected_period()

        calibration = calibrate_for_period(self.current_data, period, "Nash")
        expected_gain = calibration.params.get("expected_gain", 0.05)
        expected_loss = calibration.params.get("expected_loss", 0.05)

        analyzer = NashEquilibriumAnalyzer.buy_sell_scenario(expected_gain, expected_loss)
        equilibria = analyzer.equilibria()
        lines = [
            f"Payoff calibrati sui dati storici: guadagno atteso {expected_gain:.2%}, perdita attesa {expected_loss:.2%}",
            f"[Taratura {calibration.horizon} termine, {calibration.window_rows} osservazioni] ({calibration.notes})",
            "",
            "Equilibri di Nash (strategia 1 = compra/mantieni, strategia 2 = vendi):",
        ]
        for strategy_a, strategy_b in equilibria:
            lines.append(f"  Investitore A: {strategy_a}  |  Investitore B: {strategy_b}")
        self.text_area.setPlainText("\n".join(lines))
        self.db.save_analysis_result(self.current_symbol or "", "nash", "\n".join(lines))

    @safe_slot
    def _export_data(self) -> None:
        if self.current_data is None:
            QMessageBox.warning(self, tr("app.title"), "Carica prima i dati storici.")
            return

        dialog = ExportDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        path = dialog.selected_path()
        if not path:
            return

        if dialog.selected_format() == "CSV":
            dataframe_to_csv(self.current_data, path)
        else:
            dataframe_to_json(self.current_data, path)
        QMessageBox.information(self, tr("app.title"), f"Dati esportati in {path}")

    # ------------------------------------------------------------- dialogs
    @safe_slot
    def _open_settings(self) -> None:
        SettingsDialog(self).exec()

    @safe_slot
    def _open_language_dialog(self) -> None:
        dialog = LanguageDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            language = dialog.selected_language()
            self._apply_language(language)

    @safe_slot
    def _show_guide(self) -> None:
        MarkdownViewerDialog("guide", tr("menu.help.guide"), self).exec()

    @safe_slot
    def _show_about(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(tr("menu.help.about"))
        box.setText(tr("about.text", author=APP_AUTHOR, version=APP_VERSION))
        if LOGO_PATH.exists():
            svg_widget = QSvgWidget(str(LOGO_PATH))
            svg_widget.setFixedSize(96, 96)
            box.setIconPixmap(svg_widget.grab())
        box.exec()

    @safe_slot
    def _show_license(self) -> None:
        if LICENSE_PATH.exists():
            webbrowser.open(LICENSE_PATH.as_uri())
        else:
            webbrowser.open("https://www.gnu.org/licenses/gpl-3.0.txt")
