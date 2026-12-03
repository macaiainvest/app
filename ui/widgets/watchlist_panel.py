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
"""Watchlist panel: a searchable, sortable, resizable table listing every
available asset (from ``data/symbols.csv``) with live price/change and an
on-demand 1-5 investment rating, used as the top half of the main window.
Selecting a row picks that asset for analysis."""

from __future__ import annotations

import time

import pandas as pd
from PyQt6.QtCore import QThread, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config.translations.i18n import tr
from utils.logger import get_logger
from utils.paths import get_resource_dir

logger = get_logger(__name__)

SYMBOLS_CSV_PATH = get_resource_dir() / "data" / "symbols.csv"

DEFAULT_FORECAST_DAYS = 5  # 7-10gg mostra l'accuratezza piu' alta nel backtest (vedi docs/forecast_reliability.md)

# Minimum delay between consecutive per-symbol historical-data requests, to stay within the
# market data provider's rate limit (1 request/second).
MIN_REQUEST_INTERVAL_SECONDS = 1.0

COL_SYMBOL, COL_NAME, COL_CATEGORY, COL_PRICE, COL_CHANGE, COL_RATING, COL_SUGGESTION = range(7)


class _QuoteFetchWorker(QThread):
    """Fetches live quotes for a batch of symbols in the background."""

    quotes_ready = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, symbols: list[str], parent=None) -> None:
        super().__init__(parent)
        self.symbols = symbols

    def run(self) -> None:
        try:
            from api.market_data_client import MarketDataClient

            quotes = MarketDataClient().get_quotes_batch(self.symbols)
            self.quotes_ready.emit(quotes)
        except Exception as exc:  # noqa: BLE001 - surfaced via signal, never crashes the app
            logger.exception("Quote refresh failed")
            self.failed.emit(str(exc))


class _HistoricalFetchWorker(QThread):
    """Fetches historical data for every watchlist symbol, one request at a time, sleeping
    between requests to respect the market data provider's rate limit (1 request/second).
    Emits a result per symbol as soon as it's ready, so the table can update progressively
    instead of waiting for the whole watchlist to finish."""

    symbol_ready = pyqtSignal(str, object)
    progress = pyqtSignal(int, int)

    def __init__(self, symbols: list[str], parent=None) -> None:
        super().__init__(parent)
        self.symbols = symbols

    def run(self) -> None:
        from api.market_data_client import MarketDataClient

        client = MarketDataClient()
        total = len(self.symbols)
        last_request_time: float | None = None
        for index, symbol in enumerate(self.symbols, start=1):
            if last_request_time is not None:
                elapsed = time.monotonic() - last_request_time
                remaining = MIN_REQUEST_INTERVAL_SECONDS - elapsed
                if remaining > 0:
                    time.sleep(remaining)
            last_request_time = time.monotonic()
            try:
                df = client.get_historical_data(symbol)
                self.symbol_ready.emit(symbol, df)
            except Exception:  # noqa: BLE001 - one symbol failing must not stop the batch
                logger.warning("Historical data unavailable for %s during watchlist refresh", symbol)
            self.progress.emit(index, total)


class WatchlistPanel(QWidget):
    """Searchable, sortable table of every available asset, with on-demand live quotes and ratings."""

    symbol_selected = pyqtSignal(str, str)
    forecast_days_changed = pyqtSignal(int)
    historical_data_ready = pyqtSignal(str, object)
    quotes_updated = pyqtSignal(dict)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._symbols_df = self._load_symbols()
        self._current_df = self._symbols_df
        self._quotes: dict[str, dict] = {}
        self._ratings: dict[str, float] = {}
        self._suggestions: dict[str, str] = {}
        self._sort_column: int | None = None
        self._sort_ascending = True
        self._worker: _QuoteFetchWorker | None = None
        self._ratings_worker: _HistoricalFetchWorker | None = None
        self._build_ui()
        self._populate_table(self._current_df)
        QTimer.singleShot(0, self.refresh_all_ratings)

    def forecast_days(self) -> int:
        return self.forecast_days_spin.value()

    def retranslate(self) -> None:
        """Update translatable text on an existing watchlist panel."""
        self.search_edit.setPlaceholderText(tr("watchlist.search_placeholder"))
        self.sort_alpha_button.setText(tr("watchlist.sort_alpha"))
        self.sort_perf_button.setText(tr("watchlist.sort_perf"))
        self.refresh_button.setText(tr("watchlist.refresh"))
        self.forecast_days_label.setText(tr("watchlist.forecast_days"))
        self.table.setHorizontalHeaderLabels(
            [
                tr("dialog.symbol_picker.col_symbol"),
                tr("dialog.symbol_picker.col_name"),
                tr("dialog.symbol_picker.col_category"),
                tr("watchlist.col_price"),
                tr("watchlist.col_change"),
                tr("watchlist.col_rating"),
                tr("watchlist.col_suggestion"),
            ]
        )

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        top_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setMinimumWidth(220)
        self.search_edit.setPlaceholderText(tr("watchlist.search_placeholder"))
        self.search_edit.textChanged.connect(self._apply_filter)
        top_row.addWidget(self.search_edit)

        self.sort_alpha_button = QPushButton(tr("watchlist.sort_alpha"))
        self.sort_alpha_button.clicked.connect(lambda: self._toggle_sort(COL_SYMBOL))
        top_row.addWidget(self.sort_alpha_button)

        self.sort_perf_button = QPushButton(tr("watchlist.sort_perf"))
        self.sort_perf_button.clicked.connect(lambda: self._toggle_sort(COL_CHANGE))
        top_row.addWidget(self.sort_perf_button)

        self.refresh_button = QPushButton(tr("watchlist.refresh"))
        self.refresh_button.setProperty("role", "primary")
        self.refresh_button.clicked.connect(self.refresh_quotes)
        top_row.addWidget(self.refresh_button)

        self.refresh_progress = QProgressBar()
        self.refresh_progress.setFixedWidth(90)
        self.refresh_progress.setFixedHeight(14)
        self.refresh_progress.setTextVisible(False)
        self.refresh_progress.setRange(0, 1)
        self.refresh_progress.setValue(0)
        self.refresh_progress.setVisible(False)
        self.refresh_progress.setStyleSheet("QProgressBar::chunk { background-color: #2ecc71; }")
        top_row.addWidget(self.refresh_progress)
        layout.addLayout(top_row)

        forecast_row = QHBoxLayout()
        forecast_row.addStretch()
        self.forecast_days_label = QLabel(tr("watchlist.forecast_days"))
        forecast_row.addWidget(self.forecast_days_label)
        self.forecast_days_spin = QSpinBox()
        self.forecast_days_spin.setRange(1, 365)
        self.forecast_days_spin.setValue(DEFAULT_FORECAST_DAYS)
        self.forecast_days_spin.setSuffix(" gg")
        self.forecast_days_spin.valueChanged.connect(self.forecast_days_changed.emit)
        forecast_row.addWidget(self.forecast_days_spin)
        layout.addLayout(forecast_row)

        self.table = QTableWidget(0, 7)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.setHorizontalHeaderLabels(
            [
                tr("dialog.symbol_picker.col_symbol"),
                tr("dialog.symbol_picker.col_name"),
                tr("dialog.symbol_picker.col_category"),
                tr("watchlist.col_price"),
                tr("watchlist.col_change"),
                tr("watchlist.col_rating"),
                tr("watchlist.col_suggestion"),
            ]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(COL_NAME, QHeaderView.ResizeMode.Interactive)
        self.table.setColumnWidth(COL_NAME, 120)
        self.table.horizontalHeader().setSectionResizeMode(COL_SUGGESTION, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionsClickable(True)
        self.table.horizontalHeader().sectionClicked.connect(self._on_header_clicked)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.doubleClicked.connect(self._on_selection_changed)
        layout.addWidget(self.table)

        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

    @staticmethod
    def _load_symbols() -> pd.DataFrame:
        if not SYMBOLS_CSV_PATH.exists():
            return pd.DataFrame(columns=["symbol", "name", "category"])
        return pd.read_csv(SYMBOLS_CSV_PATH)

    def _populate_table(self, df: pd.DataFrame) -> None:
        self.table.setRowCount(len(df))
        for row, (_, record) in enumerate(df.iterrows()):
            symbol = str(record["symbol"])
            quote = self._quotes.get(symbol)
            rating = self._ratings.get(symbol)
            self.table.setItem(row, COL_SYMBOL, QTableWidgetItem(symbol))
            self.table.setItem(row, COL_NAME, QTableWidgetItem(str(record["name"])))
            self.table.setItem(row, COL_CATEGORY, QTableWidgetItem(str(record["category"])))
            price_text = f"{quote['current_price']:.2f}" if quote and quote.get("current_price") is not None else "-"
            change_text = (
                f"{quote['percent_change']:+.2f}%" if quote and quote.get("percent_change") is not None else "-"
            )
            price_item = QTableWidgetItem(price_text)
            if quote:
                price_item.setToolTip(
                    tr(
                        "watchlist.quote_provenance",
                        source=quote.get("source", "—"),
                        retrieved_at=quote.get("retrieved_at", "—"),
                    )
                )
            self.table.setItem(row, COL_PRICE, price_item)
            self.table.setItem(row, COL_CHANGE, QTableWidgetItem(change_text))
            self.table.setItem(row, COL_RATING, QTableWidgetItem(f"{rating:.1f}/5" if rating is not None else "-"))
            suggestion = self._suggestions.get(symbol, "-")
            self.table.setItem(row, COL_SUGGESTION, QTableWidgetItem(suggestion))

    def _apply_filter(self, text: str) -> None:
        text = text.strip().lower()
        if not text:
            filtered = self._symbols_df
        else:
            mask = (
                self._symbols_df["symbol"].str.lower().str.contains(text, na=False)
                | self._symbols_df["name"].str.lower().str.contains(text, na=False)
                | self._symbols_df["category"].str.lower().str.contains(text, na=False)
            )
            filtered = self._symbols_df[mask]
        self._current_df = filtered
        self._resort_and_populate()

    # -------------------------------------------------------------- sort
    def _on_header_clicked(self, logical_index: int) -> None:
        self._toggle_sort(logical_index)
        self.table.horizontalHeader().setSortIndicatorShown(True)
        order = Qt.SortOrder.AscendingOrder if self._sort_ascending else Qt.SortOrder.DescendingOrder
        self.table.horizontalHeader().setSortIndicator(logical_index, order)

    def _toggle_sort(self, column: int) -> None:
        if self._sort_column == column:
            self._sort_ascending = not self._sort_ascending
        else:
            self._sort_column = column
            self._sort_ascending = True
        self._resort_and_populate()

    def _resort_and_populate(self) -> None:
        df = self._current_df
        column = self._sort_column
        ascending = self._sort_ascending
        if column == COL_SYMBOL:
            df = df.sort_values("symbol", ascending=ascending, key=lambda s: s.str.lower())
        elif column == COL_NAME:
            df = df.sort_values("name", ascending=ascending, key=lambda s: s.str.lower())
        elif column == COL_CATEGORY:
            df = df.sort_values("category", ascending=ascending, key=lambda s: s.str.lower())
        elif column == COL_PRICE:
            worst = float("-inf") if ascending else float("inf")
            df = df.assign(
                _price=df["symbol"].map(lambda s: self._quotes.get(s, {}).get("current_price", worst))
            ).sort_values("_price", ascending=ascending)
        elif column == COL_CHANGE:
            worst = float("-inf") if ascending else float("inf")
            df = df.assign(
                _performance=df["symbol"].map(lambda s: self._quotes.get(s, {}).get("percent_change", worst))
            ).sort_values("_performance", ascending=ascending)
        elif column == COL_RATING:
            worst = -1 if ascending else 6
            df = df.assign(
                _rating=df["symbol"].map(lambda s: self._ratings.get(s, worst))
            ).sort_values("_rating", ascending=ascending)
        elif column == COL_SUGGESTION:
            worst = -1 if ascending else 6
            df = df.assign(
                _rating=df["symbol"].map(lambda s: self._ratings.get(s, worst))
            ).sort_values("_rating", ascending=ascending)
        self._populate_table(df)

    # --------------------------------------------------------- selection
    def _on_selection_changed(self) -> None:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        symbol = self.table.item(row, COL_SYMBOL).text()
        name = self.table.item(row, COL_NAME).text()
        self.symbol_selected.emit(symbol, name)

    # ---------------------------------------------------------- quotes
    def refresh_quotes(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        symbols = self._symbols_df["symbol"].astype(str).tolist()
        if not symbols:
            return
        self.status_label.setText(tr("watchlist.refreshing"))
        self.refresh_button.setEnabled(False)
        self._worker = _QuoteFetchWorker(symbols, self)
        self._worker.quotes_ready.connect(self._on_quotes_ready)
        self._worker.failed.connect(self._on_quotes_failed)
        self._worker.finished.connect(lambda: self.refresh_button.setEnabled(True))
        self._worker.start()
        self.refresh_all_ratings()

    def _on_quotes_ready(self, quotes: dict) -> None:
        self._quotes.update(quotes)
        self._resort_and_populate()
        self.status_label.setText(tr("watchlist.refreshed", count=len(quotes)))
        self.quotes_updated.emit(quotes)

    def _on_quotes_failed(self, message: str) -> None:
        self.status_label.setText(tr("watchlist.refresh_failed", error=message))

    # ---------------------------------------------------------- rating
    def set_rating(self, symbol: str, rating: float, suggestion: str) -> None:
        """Record a 1.0-5.0 investment rating and its operational suggestion (computed by the analysis models) for a symbol."""
        self._ratings[symbol] = rating
        self._suggestions[symbol] = suggestion
        self._resort_and_populate()

    def refresh_all_ratings(self) -> None:
        """Recompute rating/suggestion for every watchlist symbol, one request per second
        (provider rate limit), used at startup and when the user clicks \"Aggiorna quotazioni\"."""
        if self._ratings_worker is not None and self._ratings_worker.isRunning():
            return
        symbols = self._symbols_df["symbol"].astype(str).tolist()
        if not symbols:
            return
        self.status_label.setText(tr("watchlist.ratings_refreshing", done=0, total=len(symbols)))
        self.refresh_progress.setRange(0, len(symbols))
        self.refresh_progress.setValue(0)
        self.refresh_progress.setVisible(True)
        self._ratings_worker = _HistoricalFetchWorker(symbols, self)
        self._ratings_worker.symbol_ready.connect(self._on_symbol_historical_ready)
        self._ratings_worker.progress.connect(self._on_ratings_progress)
        self._ratings_worker.start()

    def _on_symbol_historical_ready(self, symbol: str, df: object) -> None:
        self.historical_data_ready.emit(symbol, df)

    def _on_ratings_progress(self, done: int, total: int) -> None:
        self.status_label.setText(tr("watchlist.ratings_refreshing", done=done, total=total))
        self.refresh_progress.setValue(done)
        if done >= total:
            self.status_label.setText(tr("watchlist.ratings_refreshed", count=total))
            self.refresh_progress.setVisible(False)
