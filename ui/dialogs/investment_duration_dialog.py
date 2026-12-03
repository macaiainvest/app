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
"""Dialog to estimate the optimal holding period for an investment."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from config.translations.i18n import tr


class InvestmentDurationDialog(QDialog):
    """Collects symbol, horizon and risk tolerance and shows the estimated duration."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("duration.title"))
        self.setMinimumWidth(450)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.symbol_edit = QLineEdit()
        form.addRow(tr("duration.symbol"), self.symbol_edit)

        self.horizon_combo = QComboBox()
        self.horizon_combo.addItems(["breve termine", "medio termine", "lungo termine"])
        form.addRow(tr("duration.horizon"), self.horizon_combo)

        self.risk_combo = QComboBox()
        self.risk_combo.addItems(["bassa", "media", "alta"])
        form.addRow(tr("duration.risk"), self.risk_combo)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.run_button = QPushButton(tr("duration.run"))
        buttons.addWidget(self.run_button)
        layout.addLayout(buttons)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        layout.addWidget(self.result_text)

    def symbol(self) -> str:
        return self.symbol_edit.text().strip().upper()

    def horizon(self) -> str:
        return self.horizon_combo.currentText()

    def risk_tolerance(self) -> str:
        return self.risk_combo.currentText()

    def show_result(self, period: str, explanation: str) -> None:
        self.result_text.setPlainText(f"{period}\n\n{explanation}")
