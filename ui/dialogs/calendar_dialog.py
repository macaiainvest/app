# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Monthly economic and earnings calendar with local symbol/event filtering."""

from __future__ import annotations

import calendar
from datetime import datetime

from PyQt6.QtCore import QDate, QLocale
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from api.finnhub_client import FinnhubAPIError, FinnhubClient
from config.translations.i18n import get_current_language, tr


class CalendarDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("calendar.title"))
        self.resize(900, 520)
        self._rows: list[tuple[str, ...]] = []

        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.kind_combo = QComboBox()
        self.kind_combo.addItem(tr("calendar.economic"), "economic")
        self.kind_combo.addItem(tr("calendar.earnings"), "earnings")
        self.kind_combo.addItem(tr("calendar.dividends"), "dividends")
        controls.addWidget(self.kind_combo)

        language_locale = {"it": "it_IT", "en": "en_US", "fr": "fr_FR"}[get_current_language()]
        self.calendar_locale = QLocale(language_locale)
        self.month_edit = QDateEdit(QDate.currentDate())
        self.month_edit.setLocale(self.calendar_locale)
        self.month_edit.setCalendarPopup(True)
        self.month_edit.setDisplayFormat("MMMM yyyy")
        today = QDate.currentDate()
        self.month_edit.setDate(today.addDays(1 - today.day()))
        controls.addWidget(self.month_edit)

        previous_button = QPushButton(tr("calendar.previous_month"))
        previous_button.clicked.connect(lambda: self.month_edit.setDate(self.month_edit.date().addMonths(-1)))
        controls.addWidget(previous_button)
        next_button = QPushButton(tr("calendar.next_month"))
        next_button.clicked.connect(lambda: self.month_edit.setDate(self.month_edit.date().addMonths(1)))
        controls.addWidget(next_button)

        self.symbol_filter = QLineEdit()
        self.symbol_filter.setPlaceholderText(tr("calendar.filter_placeholder"))
        self.symbol_filter.setClearButtonEnabled(True)
        self.symbol_filter.textChanged.connect(self._apply_filter)
        self.symbol_filter.returnPressed.connect(self.load_events)
        controls.addWidget(self.symbol_filter, 1)

        reload_button = QPushButton(tr("calendar.refresh"))
        reload_button.clicked.connect(self.load_events)
        controls.addWidget(reload_button)
        layout.addLayout(controls)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(True)
        layout.addWidget(self.table)

        self.kind_combo.currentIndexChanged.connect(self.load_events)
        self.month_edit.dateChanged.connect(self.load_events)
        self.load_events()

    def load_events(self) -> None:
        selected = self.month_edit.date().toPyDate()
        start = selected.replace(day=1)
        end = selected.replace(day=calendar.monthrange(selected.year, selected.month)[1])
        from_date = datetime.combine(start, datetime.min.time())
        to_date = datetime.combine(end, datetime.max.time())
        client = FinnhubClient()

        try:
            if self.kind_combo.currentData() == "earnings":
                data = client.get_earnings_calendar(from_date, to_date)
                source_rows = data.get("earningsCalendar") or []
                headers = [
                    tr("calendar.date"),
                    tr("calendar.symbol"),
                    tr("calendar.eps_estimate"),
                    tr("calendar.eps_actual"),
                    tr("calendar.time"),
                    tr("calendar.source"),
                ]
                self._rows = [
                    (
                        str(row.get("date") or ""),
                        str(row.get("symbol") or ""),
                        self._value(row.get("epsEstimate")),
                        self._value(row.get("epsActual")),
                        str(row.get("hour") or ""),
                        "Finnhub",
                    )
                    for row in source_rows
                ]
            elif self.kind_combo.currentData() == "dividends":
                symbol = self.symbol_filter.text().strip().upper()
                if not symbol:
                    self._rows = []
                    self.table.setRowCount(0)
                    self.status_label.setText(tr("calendar.dividend_symbol_required"))
                    return
                source_rows = client.get_dividend_calendar(symbol, from_date, to_date)
                headers = [
                    tr("calendar.date"),
                    tr("calendar.symbol"),
                    tr("calendar.amount"),
                    tr("calendar.pay_date"),
                    tr("calendar.record_date"),
                    tr("calendar.declaration_date"),
                    tr("calendar.source"),
                ]
                self._rows = [
                    (
                        str(row.get("date") or ""),
                        str(row.get("symbol") or symbol),
                        self._value(row.get("amount")),
                        str(row.get("payDate") or ""),
                        str(row.get("recordDate") or ""),
                        str(row.get("declarationDate") or ""),
                        "Finnhub",
                    )
                    for row in source_rows
                ]
            else:
                data = client.get_economic_calendar(from_date, to_date)
                source_rows = data.get("economicCalendar") or data.get("data") or []
                headers = [
                    tr("calendar.date"),
                    tr("calendar.time"),
                    tr("calendar.country"),
                    tr("calendar.event"),
                    tr("calendar.estimate"),
                    tr("calendar.actual"),
                    tr("calendar.previous"),
                    tr("calendar.source"),
                ]
                self._rows = [
                    (
                        str(row.get("date") or ""),
                        str(row.get("time") or ""),
                        str(row.get("country") or ""),
                        str(row.get("event") or ""),
                        self._value(row.get("estimate")),
                        self._value(row.get("actual")),
                        self._value(row.get("prev")),
                        "Finnhub",
                    )
                    for row in source_rows
                ]
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            self._apply_filter()
        except FinnhubAPIError as exc:
            self._rows = []
            self.table.clear()
            self.table.setRowCount(0)
            self.status_label.setText(tr("calendar.unavailable", error=str(exc)))

    @staticmethod
    def _value(value: object) -> str:
        return "" if value is None else str(value)

    def _apply_filter(self) -> None:
        needle = self.symbol_filter.text().strip().casefold()
        rows = [row for row in self._rows if not needle or any(needle in cell.casefold() for cell in row)]
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                self.table.setItem(row_index, column_index, QTableWidgetItem(value))
        month = self.calendar_locale.toString(self.month_edit.date(), "MMMM yyyy")
        self.status_label.setText(tr("calendar.month_results", month=month, count=len(rows), source="Finnhub"))
