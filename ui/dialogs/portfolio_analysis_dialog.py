# MacaiaInvest - A financial analysis tool
# Copyright (C) 2026 MacaiaInvest
"""Comparison of equal-weight portfolio risk from already-loaded price history."""

from __future__ import annotations

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config.translations.i18n import tr
from models.portfolio_analysis import analyze_portfolio
from utils.error_handler import safe_slot


class PortfolioAnalysisDialog(QDialog):
    def __init__(self, price_history: dict[str, pd.DataFrame], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("portfolio.title"))
        self.resize(760, 500)
        self._price_history = price_history
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(tr("portfolio.select_assets")))
        self.asset_list = QListWidget()
        for symbol in sorted(price_history):
            item = QListWidgetItem(symbol)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.asset_list.addItem(item)
        layout.addWidget(self.asset_list)
        self.run_button = QPushButton(tr("portfolio.run"))
        self.run_button.clicked.connect(self._calculate)
        layout.addWidget(self.run_button)
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)
        self.correlation_table = QTableWidget()
        self.correlation_table.setAlternatingRowColors(True)
        layout.addWidget(self.correlation_table)

    @safe_slot
    def _calculate(self) -> None:
        selected = {
            self.asset_list.item(row).text(): self._price_history[self.asset_list.item(row).text()]
            for row in range(self.asset_list.count())
            if self.asset_list.item(row).checkState() == Qt.CheckState.Checked
        }
        if len(selected) < 2:
            self.correlation_table.setRowCount(0)
            self.correlation_table.setColumnCount(0)
            self.summary_label.setText(tr("portfolio.insufficient_assets"))
            return
        try:
            result = analyze_portfolio(selected)
        except ValueError as exc:
            self.correlation_table.setRowCount(0)
            self.correlation_table.setColumnCount(0)
            self.summary_label.setText(str(exc))
            return
        weights = "\n".join(f"{symbol}: {weight:.1%}" for symbol, weight in result.weights.items())
        self.summary_label.setText(
            tr(
                "portfolio.summary",
                count=len(result.weights),
                weights=weights,
                volatility=result.annualized_volatility,
                confidence=95,
                var=abs(result.value_at_risk),
                expected_shortfall=abs(result.expected_shortfall),
                drawdown=result.max_drawdown,
            )
        )
        correlation = result.correlation
        self.correlation_table.setRowCount(len(correlation.index))
        self.correlation_table.setColumnCount(len(correlation.columns))
        self.correlation_table.setHorizontalHeaderLabels([str(item) for item in correlation.columns])
        self.correlation_table.setVerticalHeaderLabels([str(item) for item in correlation.index])
        for row, symbol in enumerate(correlation.index):
            for column, other_symbol in enumerate(correlation.columns):
                value = correlation.loc[symbol, other_symbol]
                text = "—" if pd.isna(value) else f"{float(value):.2f}"
                self.correlation_table.setItem(row, column, QTableWidgetItem(text))
        self.correlation_table.resizeColumnsToContents()
