# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Dialog for configuring local price-threshold alerts."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config.translations.i18n import tr
from data.database import Database
from utils.error_handler import safe_slot


class AlertsDialog(QDialog):
    def __init__(self, database: Database, symbol: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.database = database
        self.setWindowTitle(tr("alerts.title"))
        self.resize(620, 380)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.symbol_edit = QLineEdit(symbol or "")
        self.symbol_edit.setPlaceholderText(tr("alerts.symbol_placeholder"))
        form.addRow(tr("alerts.symbol"), self.symbol_edit)
        self.direction_combo = QComboBox()
        self.direction_combo.addItem(tr("alerts.above"), "above")
        self.direction_combo.addItem(tr("alerts.below"), "below")
        form.addRow(tr("alerts.direction"), self.direction_combo)
        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.01, 1_000_000_000.0)
        self.threshold_spin.setDecimals(4)
        self.threshold_spin.setValue(100.0)
        form.addRow(tr("alerts.threshold"), self.threshold_spin)
        layout.addLayout(form)

        actions = QHBoxLayout()
        add_button = QPushButton(tr("alerts.add"))
        add_button.clicked.connect(self._add_alert)
        actions.addWidget(add_button)
        self.remove_button = QPushButton(tr("alerts.remove"))
        self.remove_button.clicked.connect(self._remove_selected)
        actions.addWidget(self.remove_button)
        actions.addStretch()
        layout.addLayout(actions)
        self.status_label = QLabel(tr("alerts.refresh_hint"))
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            [
                tr("alerts.symbol"),
                tr("alerts.direction"),
                tr("alerts.threshold"),
                tr("alerts.last_price"),
            ]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        self._refresh()

    @safe_slot
    def _add_alert(self) -> None:
        symbol = self.symbol_edit.text().strip().upper()
        if not symbol:
            QMessageBox.warning(self, tr("alerts.title"), tr("alerts.symbol_required"))
            return
        self.database.create_price_alert(
            symbol,
            self.direction_combo.currentData(),
            self.threshold_spin.value(),
        )
        self._refresh()

    @safe_slot
    def _remove_selected(self) -> None:
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return
        item = self.table.item(selected[0].row(), 0)
        alert_id = int(item.data(Qt.ItemDataRole.UserRole))
        self.database.delete_price_alert(alert_id)
        self._refresh()

    def _refresh(self) -> None:
        alerts = self.database.load_price_alerts(enabled_only=False)
        self.table.setRowCount(len(alerts))
        for row, alert in enumerate(alerts.itertuples(index=False)):
            values = (
                str(alert.symbol),
                tr("alerts.above" if alert.direction == "above" else "alerts.below"),
                f"{float(alert.threshold):.4f}",
                "—" if alert.last_price is None else f"{float(alert.last_price):.4f}",
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, int(alert.id))
                self.table.setItem(row, column, item)
