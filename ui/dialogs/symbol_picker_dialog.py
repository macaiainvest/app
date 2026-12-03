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
"""Dialog for selecting an asset (stock, index, commodity or crypto) from a
searchable, complete table loaded from ``data/symbols.csv``."""

from __future__ import annotations

from typing import Optional

import pandas as pd
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config.translations.i18n import tr
from utils.paths import get_resource_dir

SYMBOLS_CSV_PATH = get_resource_dir() / "data" / "symbols.csv"


class SymbolPickerDialog(QDialog):
    """Modal dialog listing every available asset with a live search filter."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("dialog.symbol_picker.title"))
        self.resize(560, 480)
        self.selected_symbol: Optional[str] = None
        self.selected_name: Optional[str] = None

        self._symbols_df = self._load_symbols()

        layout = QVBoxLayout(self)

        search_row = QHBoxLayout()
        search_row.addWidget(QLabel(tr("dialog.symbol_picker.search")))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("dialog.symbol_picker.search_placeholder"))
        self.search_edit.textChanged.connect(self._apply_filter)
        search_row.addWidget(self.search_edit)
        layout.addLayout(search_row)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            [
                tr("dialog.symbol_picker.col_symbol"),
                tr("dialog.symbol_picker.col_name"),
                tr("dialog.symbol_picker.col_category"),
            ]
        )
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(self._accept_selection)
        layout.addWidget(self.table)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept_selection)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._populate_table(self._symbols_df)

    @staticmethod
    def _load_symbols() -> pd.DataFrame:
        if not SYMBOLS_CSV_PATH.exists():
            return pd.DataFrame(columns=["symbol", "name", "category"])
        return pd.read_csv(SYMBOLS_CSV_PATH)

    def _populate_table(self, df: pd.DataFrame) -> None:
        self.table.setRowCount(len(df))
        for row, (_, record) in enumerate(df.iterrows()):
            self.table.setItem(row, 0, QTableWidgetItem(str(record["symbol"])))
            self.table.setItem(row, 1, QTableWidgetItem(str(record["name"])))
            self.table.setItem(row, 2, QTableWidgetItem(str(record["category"])))
        if len(df) > 0:
            self.table.selectRow(0)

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
        self._populate_table(filtered)

    def _accept_selection(self) -> None:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return
        row = selected_rows[0].row()
        self.selected_symbol = self.table.item(row, 0).text()
        self.selected_name = self.table.item(row, 1).text()
        self.accept()
