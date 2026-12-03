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
"""Dialog for configuring advanced predictive model analysis parameters."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from config.translations.i18n import tr

MODELS = ["Macaia Fusion", "ARIMA", "Prophet", "LSTM", "Ensemble", "XGBoost", "Monte Carlo", "GARCH"]


class AnalysisDialog(QDialog):
    """Lets the user pick a predictive model and its forecast period."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("analysis.title"))
        self.setMinimumWidth(350)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.model_combo = QComboBox()
        self.model_combo.addItems(MODELS)
        form.addRow(tr("analysis.model"), self.model_combo)

        self.period_spin = QSpinBox()
        self.period_spin.setRange(1, 365)
        self.period_spin.setValue(10)
        form.addRow(tr("analysis.period"), self.period_spin)

        layout.addLayout(form)

        buttons = QHBoxLayout()
        run_button = QPushButton(tr("analysis.run"))
        run_button.clicked.connect(self.accept)
        buttons.addWidget(run_button)
        layout.addLayout(buttons)

    def selected_model(self) -> str:
        return self.model_combo.currentText()

    def selected_period(self) -> int:
        return self.period_spin.value()
